// Writes the voice script: every spoken line of the game, taken from its sources, grouped into recordings of one voice.
// node tools/sound/script.mjs  ->  /var/tmp/snd/script.json
import fs from 'fs'; import { execSync } from 'child_process';
const load = async (f) => { const o = `/tmp/_${f}.mjs`; execSync(`npx -y esbuild src/${f}.ts --bundle --format=esm --outfile=${o} --log-level=error --loader:.css=empty`); return import(o + '?' + Date.now()); };
const { PARTIES } = await load('guests'), src = Object.fromEntries(['day', 'jobs', 'jobkinds', 'main', 'office', 'photo'].map(f => [f, fs.readFileSync(`src/${f}.ts`, 'utf8')]));
const { SPECIES } = await load('photo');
const un = s => s.replace(/\\'/g, "'"), L = {}; const add = (who, text, key = text) => { (L[who] ??= []); if (!L[who].some(l => l.key === key)) L[who].push({ key, text }); };
for (const p of PARTIES) for (const [w, t] of [...Object.values(p.says).flat(), ...p.joyful]) add(w, t);
const Q = "'((?:\\\\'|[^'])*)'";
for (const f of ['day', 'jobs', 'jobkinds', 'main']) for (const m of src[f].matchAll(/say\('(guard|host)', /g)) { const s = src[f].slice(m.index, m.index + 420); let d = 1, i = 4; for (; i < s.length && d; i++) { if (s[i] === "'") { i++; while (s[i] !== "'") { if (s[i] === '\\') i++; i++; } } else if (s[i] === '`') { i++; while (s[i] !== '`') i++; } else if (s[i] === '(') d++; else if (s[i] === ')') d--; } for (const q of s.slice(m[0].length, i).matchAll(new RegExp(Q, 'g'))) if (/[.!?]$/.test(q[1])) add(m[1], un(q[1])); }
const T = src.office.slice(src.office.indexOf('TALES')); for (const q of T.slice(0, T.indexOf('};')).matchAll(new RegExp(`\\w+: ${Q}`, 'g'))) add('guard', un(q[1]));
for (const [k, S] of Object.entries(SPECIES)) add('guard', `${S.name}. ${S.fact}`);
add('guard', 'Not that one. Put it down.'); ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight'].forEach(n => add('guard', n + '.', '#' + n)); add('guard', 'Got them.', '#got');
// the forest office on the radio: whole messages where they are fixed, pieces where places and animals change
for (const q of src.jobkinds.matchAll(new RegExp(`brief: (?:n \\? )?${Q}(?: : ${Q})?`, 'g'))) for (const t of [q[1], q[2]]) if (t) add('radio', un(t));
const A = [...src.jobkinds.slice(src.jobkinds.indexOf('AREAS')).split('];')[0].matchAll(/\['([^']*)'/g)].map(m => m[1]);
add('radio', 'Wire snares have been set.', '#snares'); add('radio', 'Drive slowly, look between the trees, and take out every one.', '#snares2'); add('radio', 'A deer is caught in a wire.', '#deer'); add('radio', 'Come up slowly, or it will tear itself to pieces.', '#deer2'); add('radio', 'Rifle shots.', '#shots'); add('radio', 'Nobody has a permit there. Go, and stop them.', '#shots2'); add('radio', 'Leopard tracks cross the road.', '#tracks'); add('radio', 'We need to know if he is healthy. Follow them and bring back a picture.', '#tracks2'); add('radio', 'A magazine wants a good photograph.', '#mag'); add('radio', 'Trackers saw one.', '#seen'); add('radio', 'It has moved. Look again.', '#moved');
for (const a of A) add('radio', a[0].toUpperCase() + a.slice(1) + '.', '@' + a);
for (const S of Object.values(SPECIES)) add('radio', S.one[0].toUpperCase() + S.one.slice(1) + '.', '%' + S.one);
for (const d of ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west']) add('radio', `To the ${d} of you.`, '>' + d);
const places = [...src.office.matchAll(/P\('(\w+)', (?:'[^']*'|"[^"]*"), (?:'([^']*)'|"([^"]*)")/g)].map(m => m[2] ?? m[3]); for (const p of places) add('radio', `Near ${p}.`, '~' + p);
const n = Object.fromEntries(Object.entries(L).map(([k, v]) => [k, [v.length, v.reduce((a, b) => a + b.text.length + 2, 0)]])); console.log(JSON.stringify(n)); fs.writeFileSync('/var/tmp/snd/script.json', JSON.stringify(L, null, 1)); console.log(places.join(' | ')); console.log(L.guard.map(l => l.text).join('\n')); console.log('---'); console.log(L.radio.map(l => l.text).join(' / ')); console.log(L.host.map(l => l.text));
