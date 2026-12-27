# Ranbagh — how we ship builds

Private repo: `ayushhdas/ranbagh`. The **source** lives in git; the **playable bundle**
(`ranbagh-drop.zip`, ~106 MB) does **not** — it is over GitHub's 100 MB per-file limit, so it
ships as a **release asset** attached to a tagged release. Never commit the zip.

## Build

Prereqs: Node 20.

```sh
npm ci            # or: npm install
npm run build     # tsc --noEmit + vite → dist/
npm run zip       # packs assets, builds .cache/site, writes /home/user/ranbagh-drop.zip
```

`tools/drop.py` hardcodes the zip path to `/home/user/ranbagh-drop.zip` (this workspace's
layout: repo at `~/ranbagh`, zip lands in `~/`). Note the zip build's bundle hash can differ
from the plain `dist/` build — always verify the **zip's** contents, not `dist/`.

Verify the zip before anything else:

```sh
md5sum /home/user/ranbagh-drop.zip        # record this; it goes in the release notes/report
stat -c%s /home/user/ranbagh-drop.zip      # expected 106214786 for v2-adreno-fix
python3 -c "import zipfile;print(len(zipfile.ZipFile('/home/user/ranbagh-drop.zip').namelist()))"   # 219 files
# and confirm the expected fixes/build tag are inside the asset JS, e.g.:
python3 - <<'PY'
import zipfile,re
z=zipfile.ZipFile('/home/user/ranbagh-drop.zip')
js=z.read([n for n in z.namelist() if n.startswith('assets/index-') and n.endswith('.js')][0]).decode('utf8','replace')
print('uBone' in js, 'Adreno skin fix' in js)
PY
```

## Tests before shipping

Run probes serially (they share ports/browsers). Headless probes need `playwright-core` plus a
Chromium build discoverable by `tools/browser.mjs` (`PLAYWRIGHT_BROWSERS_PATH` or
`/opt/playwright/browsers`). All rendering probes use SwiftShader — that catches compile/logic
breakage, **not** real-GPU shader bugs (see Lessons).

```sh
node tools/t12self.mjs                      # in-game Device check: expect SUMMARY 11 PASS, 0 FAIL, ratio ~1.0
node tools/daysim.mjs                       # full-day simulation balance
node tools/paths.mjs                        # pathing checks
node tools/flow.mjs 1024x768x1 <tag>        # UI flow walkthrough + screenshots to ~/scratch/<tag>_*.jpg
node tools/workflow.mjs 1024x768x1 <tag>    # pages/screens through the real interface
# visual spot-checks for changed visuals, e.g.:
node tools/shot.mjs 640x400 1 24 '<name>:<js with g = game>'
```

CI (`.github/workflows/ci.yml`) runs `npm run build` + `node tools/cismoke.mjs` (boot-only smoke)
on every push to `main`. The full suites above still run locally before a release.

## GitHub release (per shipped build)

1. Commit **source only**. Check nothing tracked exceeds the limit:
   `git ls-files | xargs ls -la | sort -k5 -n -r | head` (largest file should be ≪ 100 MB).
   No secrets/.env/keys in the tree (scan filenames + credential patterns before first push).
2. Tag and push: `git tag vX.Y.Z && git push origin main vX.Y.Z` (branch name per repo default).
3. Create the release with the zip attached (run inside the repo or pass `--repo ayushhdas/ranbagh`):

   ```sh
   gh release create vX.Y.Z /home/user/ranbagh-drop.zip --repo ayushhdas/ranbagh \
     --title "vX.Y.Z" --notes "…what changed… Asset: <size> bytes, md5 <md5sum>."
   ```

4. **Download the asset back from GitHub and hash that copy** — the report must cite the
   GitHub-downloaded md5, not just the local one:

   ```sh
   gh release download vX.Y.Z --repo ayushhdas/ranbagh --pattern ranbagh-drop.zip --dir /tmp/ghverify
   md5sum /tmp/ghverify/ranbagh-drop.zip   # must equal the local zip md5
   ```

5. Upload `ranbagh-drop.zip` to the existing host (workers.dev) and confirm the game's start
   screen shows the new build tag. (Auto-deploy via Actions + a Cloudflare secret is a future
   step — not set up yet; see TODO below.)

### Auth notes (agent sandbox)

- `gh` is not preinstalled everywhere: grab the linux tarball from `cli/cli` releases
  (e.g. `v2.65.0` `gh_2.65.0_linux_amd64.tar.gz`) if `gh` is missing. The GitHub API "latest"
  endpoint may rate-limit (403) on shared IPs — direct release URLs work.
- If `~/.config/gh` errors with "not a directory", point `GH_CONFIG_DIR` at a writable dir.
- Browser device-code login (`gh auth login --web`) proved flaky from the agent sandbox: the
  token-exchange POST to `github.com/login/oauth/access_token` got connection-reset twice,
  right at exchange. Preferred: a pasted classic PAT used as `GH_TOKEN`
  (`GH_TOKEN` env bypasses `gh auth login --with-token`'s extra `read:org` demand).
  Scopes: `repo` covers repo create/push/release; pushing `.github/workflows/*` additionally
  needs the `workflow` scope. Use a short expiry and revoke after the session.
- Pushing over HTTPS: `git -c credential.helper='!/path/to/gh auth git-credential' push …`
  (with `GH_TOKEN` exported) works and keeps the token out of git config and remote URLs.

## Player bug loop

1. Player reports a problem (Reddit/Discord/chat) → ask them for **Settings → Device check →
   Download report** (it includes GPU string, measured fps, car ratio, captured errors).
2. Paste the report into a GitHub Issue using the bug-report template. (Repo is private:
   only the owner can see issues — player reports arriving elsewhere get pasted in by the owner.)
3. Fix, run the test list above, ship a new tagged release, verify the asset md5 from GitHub.
4. Reply to the player with the new version tag + md5 so they can confirm they're testing the
   fixed build.

## Lessons (do not relearn these)

- **Adreno (Qualcomm) rejects dynamically indexed uniform arrays in vertex shaders.**
  The old skinning (`uniform vec4 uB3[n*3]`, indexed by bone id) failed to compile the `tiger`
  program on Adreno 642L and bricked boot. Skinning now uses a float bone texture read with
  `texelFetch` in the vertex shader (`SKINN` in `src/shaders.ts`; uploaded by
  `Renderer.bones()` in `src/renderer.ts`). The grass fallback shader (`grassVS2`) already
  used `texelFetch` successfully on that device family.
- **Cosmetic shaders must never brick boot.** If a cosmetic program fails (grass, leaf,
  impostor, tiger/beast/person + their depth variants, soil stamp/dry), the renderer logs a
  warning and continues without that feature (see the `COSMETIC` list in `Renderer.load()` and
  the `.ok` guards on the draw methods). Only core-pipeline failures are fatal.
- **Car feel:** the "too fast" bug was `car.update` running **twice per frame** (real-loop vs
  fixed-step t25 ratio ≈ 0.5 in the Device check). Acceleration *rate* was the complaint —
  top speed was fine; don't retune the limiter for a rate complaint. Tablet touch is the
  acceptance test.
- Probes: run them serially; `flow`/`workflow` take `<w>x<h>x<dpr> <tag>` arguments; expect
  SwiftShader wall-clock to be far slower than game time (that's the harness, not the game).

## Release log

| Tag | Asset md5 | Bundle | Notes |
| --- | --- | --- | --- |
| `v2-adreno-fix` | `ae65797b70baeb2b3ffc803543cb53df` (106214786 bytes) | `index-CjRuhVkz.js` | Bone-texture skinning + boot safety net; commit `f6c3ea9`. MD5 verified on the copy downloaded from GitHub. |

## TODO (not set up yet)

- Auto-deploy: GitHub Actions job on release → deploy the bundle to workers.dev
  (needs a Cloudflare API token stored as a repo secret, and the pack step in CI).
