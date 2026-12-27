<p align="center">
  <img src="docs/icon.jpg" alt="Ranbagh — the tigress" width="144">
</p>

<h1 align="center">Ranbagh</h1>

<p align="center">
  <strong>A little safari company in a 1,024-metre Indian forest — right in your browser.</strong><br>
  One camp. One jeep. One tigress. Four guest parties who trust your driving.
</p>

<p align="center">
  <a href="https://github.com/ayushhdas/ranbagh/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/ayushhdas/ranbagh/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/ayushhdas/ranbagh/actions/workflows/pages.yml"><img alt="Deploy to GitHub Pages" src="https://github.com/ayushhdas/ranbagh/actions/workflows/pages.yml/badge.svg"></a>
  <a href="https://github.com/ayushhdas/ranbagh/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/ayushhdas/ranbagh?color=2ea44f"></a>
  <a href="LICENSE"><img alt="License: MIT (code)" src="https://img.shields.io/badge/license-MIT%20(code)-blue"></a>
</p>

<p align="center">
  <a href="https://ranbagh.ranbaghstudio.workers.dev/"><strong>▶ Play now on workers.dev</strong></a> (packed build, ~110 MB first load)
  &nbsp;·&nbsp;
  <a href="https://ayushhdas.github.io/ranbagh/">GitHub Pages mirror</a> (uncompressed, ~170 MB)
  &nbsp;·&nbsp;
  <a href="https://github.com/ayushhdas/ranbagh/releases/latest">Download the latest build (.zip, 106 MB)</a>
</p>

<p align="center">
  <img src="docs/tiger.jpg" alt="The tigress of Ranbagh walking through sunlit forest" width="100%">
</p>

## About the game

Ranbagh is a safari-driving game about running a small wildlife-tour company. Pick up your guests
at camp, drive them through sal forest and grassland, find the tigress without spooking her,
take the photographs they dreamed of — and still get everyone back by dark.

Between safaris there is forest work to do: tracks to check, jobs on the board, the company
books to balance. Over five days you earn money and reputation, upgrade the jeep, and learn
the forest's moods: dawn patrols, monsoon rain, nights lit by headlamp.

There is no engine under this forest. The renderer, the shaders, the animals, the soil under
your tyres — all hand-built in TypeScript and WebGL2, running at full speed on phones.

## Screenshots

<table>
  <tr>
    <td><img src="docs/camp-wide.jpg" alt="Guests and staff gathered at camp beside the jeep" width="100%"></td>
    <td><img src="docs/elephant.jpg" alt="An elephant at the waterhole" width="100%"></td>
  </tr>
</table>

## Play

No installs. Needs WebGL2 and internet for the first load
(the GitHub Pages mirror serves the uncompressed build, ~170 MB; workers.dev serves the packed
build, ~107 MB — use whichever is faster for you).

| | |
| --- | --- |
| **Drive** | Touch pedals + steering wheel, or `W` `A` `S` `D` on a keyboard |
| **Look around** | Drag with touch or mouse |
| **Camera** | The camera button cycles Driver → Chase → Photo |
| **Safari moments** | Long-lens photo mode and binoculars — get close, hold steady |
| **Sound** | Headphones recommended (recorded forest audio and spoken lines) |

The game adapts its quality to your device automatically — including weaker phone GPUs.
If anything looks wrong, use **Settings → Device check** in game (see [Reporting bugs](#bugs--device-reports)).

## Features

- **A living tigress** — she patrols, stalks, rests, and reacts to how you drive. Fifteen
  species in all, with family groups, fear, and alarm calls.
- **Guests with personalities** — four parties across the season, with spoken lines,
  professional photography reviews, tips, and a reputation that follows your driving.
- **A forest that remembers** — wind gusts roll through grass, canopy and smoke; your tyres
  press ruts and damp into the soil; rain rings spread across puddles; animals leave prints.
- **Days and weather** — dawn-to-dusk safaris, monsoon rain, lightning nights, headlights
  and a roof spotlight, log fires and fireflies at camp.
- **Ten kinds of forest work** between safaris, five days of campaign, and jeep upgrades
  (radio, tyres, springs, spotlight, quieter engine).
- **Built-in Device check** — Settings → Device check measures fps, GPU, controls and car
  physics on the player's own device and produces a shareable report.
- **No game engine** — a custom WebGL2 renderer with every shader written for this forest,
  temporal reconstruction, GPU soil memory, light shafts, and graceful fallbacks for picky
  mobile GPUs.

## Run from source

```sh
npm ci
npm run build
npm run preview   # serves the game on http://localhost:4180
npm run dev       # development server with hot reload
```

The packed, drag-and-drop hosting bundle is `npm run zip` — the full shipping procedure
(build → test → zip → md5 → GitHub release → host upload) is documented in
[SHIPPING.md](SHIPPING.md).

## How it's built

Custom WebGL2 engine in TypeScript + Vite. No game-engine library at runtime.

- `src/main.ts` — game loop and interface · `src/day.ts` — the working day, money, reviews, save
- `src/guests.ts` — parties, staff, upgrades, spoken lines · `src/people.ts` — people, skeletons, movement
- `src/renderer.ts` + `src/shaders.ts` — the renderer; every shader hand-written for this forest
- `src/world.ts` — the forest · `src/car.ts` — jeep physics · `src/tiger.ts` — the tigress
- `src/wild.ts` + `src/beast.ts` — the other animals · `src/feel.ts` — shared wind and the GPU soil map
- `src/audio.ts` — recorded sound and voices · `src/photo.ts` — cameras and binoculars
- `src/governor.ts` — adaptive quality so weaker devices hold their frame rate
- `public/` — finished assets: models (`m/`), ASTC textures (`t/`), world data (`w/`),
  sound (`s/`), decoders (`c/`), licence texts (`licenses/`)

Tests live in `tools/` (headless probes: Device check, whole-day simulation, pathing, UI
walkthroughs, screenshot rendering). CI builds the game and runs a headless boot smoke test
on every push to `main` — see the badge at the top.

## Credits & licence

- **Code** (`src/`, `tools/` original work): MIT — see [LICENSE](LICENSE).
- **Models, textures and recordings**: third-party works under CC-BY, CC0 and similar terms.
  Every source is listed in [ATTRIBUTION.md](ATTRIBUTION.md), as their licences require —
  please keep that attribution when reusing assets.
- Built by **Ranbagh Studio**.

## Bugs & device reports

Something looks wrong on your device? Open **Settings → Device check** in the game, download
the report, and [open an issue](https://github.com/ayushhdas/ranbagh/issues/new/choose) with
it pasted in. The GPU name and measurements in that report tell us exactly what your device
can (and can't) do — it's how the Adreno fix in the latest release was found.
