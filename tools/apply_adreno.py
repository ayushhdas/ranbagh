import pathlib, sys
R = pathlib.Path('/home/user/ranbagh/src')
def patch(fn, pairs):
    p = R / fn
    t = p.read_text()
    for old, new in pairs:
        n = t.count(old)
        if n != 1:
            print(f'FAIL {fn}: expected 1 occurrence, found {n} for: {old[:120]!r}')
            sys.exit(1)
        t = t.replace(old, new)
    p.write_text(t)
    print(f'OK {fn}: {len(pairs)} edits')

# ---- shaders.ts: bones move from a dynamically indexed uniform array to a float texture read with texelFetch in the vertex shader
patch('shaders.ts', [
    ("uniform vec4 uB3[${n * 3}];uniform mat4 uW;",
     "uniform sampler2D uBone;uniform mat4 uW;\n/* bones live in a float texture, 3 texels per bone (${n} bones at most in this program, texels 0..${3 * n - 1}); some mobile GPU compilers reject dynamically indexed uniform arrays in the vertex shader */"),
    ("a+=uB3[j]*w;b+=uB3[j+1]*w;c+=uB3[j+2]*w;",
     "a+=texelFetch(uBone,ivec2(j,0),0)*w;b+=texelFetch(uBone,ivec2(j+1,0),0)*w;c+=texelFetch(uBone,ivec2(j+2,0),0)*w;"),
])

# ---- gl.ts: bone texture unit (17 normally, the control map's slot on GPUs with fewer units) + record it in caps
patch('gl.ts', [
    (", uSoil: 16 };", ", uSoil: 16, uBone: 17 };"),
    ("float: false };", "float: false, boneU: 17 };"),
    ("g.getExtension('KHR_parallel_shader_compile');",
     "const vtU = g.getParameter(g.MAX_VERTEX_TEXTURE_IMAGE_UNITS) as number, ftU = g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS) as number; if (!(vtU >= 18 && ftU >= 18)) UNIT.uBone = 2; caps.boneU = UNIT.uBone; g.getExtension('KHR_parallel_shader_compile');"),
])

# ---- feel.ts: soil stamping is cosmetic; never let its shaders stop the game
patch('feel.ts', [
    ("this.T += dt; this.dryT += dt; if (!this.on) return;",
     "this.T += dt; this.dryT += dt; if (!this.on) return; if (!this.stamp.ok || !this.dry.ok) return;"),
])

# ---- renderer.ts
patch('renderer.ts', [
    # field for the shared bone texture
    ("cellT!: Tex;", "cellT!: Tex; boneT!: Tex;"),
    # create it in build(): 192 texels = 64 bones x 3 rows, the most any figure uses
    ("this.shadow = target(1024, 512, null, true, gl.NEAREST, gl.DEPTH_COMPONENT16);",
     "this.shadow = target(1024, 512, null, true, gl.NEAREST, gl.DEPTH_COMPONENT16); this.boneT = rawTex(192, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, null, gl.NEAREST);"),
    # boot safety net: cosmetic programs may fail without bricking startup
    ("for (const k of badP) if (k !== 'grass' && k !== 'leaf' && k !== 'impostor') throw new Error('Shader \"' + k + '\" failed:\\n' + this.P[k].log);",
     "const COSMETIC = ['grass', 'leaf', 'impostor', 'tiger', 'depthTiger', 'person', 'depthPerson', 'beast', 'depthBeast', 'stamp', 'dry']; const skipped = badP.filter(k => COSMETIC.includes(k) && !this.P[k].ok); for (const k of badP) if (!COSMETIC.includes(k)) throw new Error('Shader \"' + k + '\" failed:\\n' + this.P[k].log); if (skipped.length) console.warn('Continuing without these graphics features (their shaders failed on this GPU):', skipped.join(', '));"),
    # shadow-map draws: guard + bone texture upload
    ("if (herd) { gl.viewport(512, 0, 512, 512); const u = P.depthBeast.use();",
     "if (herd && P.depthBeast.ok) { gl.viewport(512, 0, 512, 512); const u = P.depthBeast.use();"),
    ("gl.uniformMatrix4fv(u.uW, false, b.W); gl.uniform4fv(u.uB3, b.bones); drawMesh(b.pk.m[b.d < 14 ? 'l1' : 'l2']);",
     "gl.uniformMatrix4fv(u.uW, false, b.W); this.bones(b.bones); drawMesh(b.pk.m[b.d < 14 ? 'l1' : 'l2']);"),
    ("if (catNear) { gl.viewport(512, 0, 512, 512); const u = P.depthTiger.use();",
     "if (catNear && P.depthTiger.ok) { gl.viewport(512, 0, 512, 512); const u = P.depthTiger.use();"),
    ("gl.uniformMatrix4fv(u.uW, false, cat.W); gl.uniform4fv(u.uB3, cat.bones); drawMesh(this.M.tiger.m.m);",
     "gl.uniformMatrix4fv(u.uW, false, cat.W); this.bones(cat.bones); drawMesh(this.M.tiger.m.m);"),
    # the upload helper, next to jeepParts
    ("  private jeepParts(",
     "  /** upload one figure's bones to the shared bone texture and bind it for the next skinned draw */\n  private bones(b: Float32Array) { bind('uBone', this.boneT); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, b.length / 4, 1, gl.RGBA, gl.FLOAT, b); }\n  private jeepParts("),
    # tiger draw: guard + upload
    ("private cat(c: CatDraw) { const u = this.P.tiger.use(),",
     "private cat(c: CatDraw) { if (!this.P.tiger.ok) return; const u = this.P.tiger.use(),"),
    ("gl.uniformMatrix4fv(u.uW, false, c.W); gl.uniform4fv(u.uB3, c.bones);",
     "gl.uniformMatrix4fv(u.uW, false, c.W); this.bones(c.bones);"),
    # people shadow draw: guard + upload
    ("private folk(M: M4, seat: boolean, at: V3) { const u = this.P.depthPerson.use();",
     "private folk(M: M4, seat: boolean, at: V3) { if (!this.P.depthPerson.ok) return; const u = this.P.depthPerson.use();"),
    ("gl.uniformMatrix4fv(u.uW, false, p.W); gl.uniform4fv(u.uB3, p.bones); drawMesh(p.pk.m.l2);",
     "gl.uniformMatrix4fv(u.uW, false, p.W); this.bones(p.bones); drawMesh(p.pk.m.l2);"),
    # people draw: guard + upload
    ("private people() { const L = this.crowd.p; if (!L.length) return;",
     "private people() { const L = this.crowd.p; if (!L.length || !this.P.person.ok) return;"),
    ("gl.uniformMatrix4fv(u.uW, false, p.W); gl.uniform4fv(u.uB3, p.bones); gl.uniform4f(u.uK, p.hair,",
     "gl.uniformMatrix4fv(u.uW, false, p.W); this.bones(p.bones); gl.uniform4f(u.uK, p.hair,"),
    # beasts draw: guard + upload
    ("private herd(flat: number) { if (!this.beasts.length) return;",
     "private herd(flat: number) { if (!this.beasts.length || !this.P.beast.ok) return;"),
    ("gl.uniformMatrix4fv(u.uW, false, b.W); gl.uniform4fv(u.uB3, b.bones); drawMesh(b.pk.m[flat ? 'l2' : 'l' + b.lod]);",
     "gl.uniformMatrix4fv(u.uW, false, b.W); this.bones(b.bones); drawMesh(b.pk.m[flat ? 'l2' : 'l' + b.lod]);"),
    # few-unit GPUs: bones borrow the control map's unit, so terrain and grass rebind it before drawing
    ("bind('uC', T.jeep_ao); { const u = this.P.terrain.use();",
     "bind('uC', T.jeep_ao); bind('uCtl', T.ctl); { const u = this.P.terrain.use();"),
    ("bind('uA', this.T.grass); bind('uC', this.cellT);",
     "bind('uA', this.T.grass); bind('uC', this.cellT); bind('uCtl', this.T.ctl);"),
])

# ---- main.ts: start tag so players can confirm they have the fixed build
patch('main.ts', [
    ("gentle-drive car v2", "gentle-drive car v2 + Adreno skin fix"),
])
print('ALL PATCHES APPLIED')
