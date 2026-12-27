// Five Days in Ranbagh: five short scripted mornings over the ordinary drive —
// the waterhole elephants, the temple tigress, a monsoon snare rescue with an
// elephant on the track, a night patrol, and the dusk cover shot. No new models:
// it drives the existing jobs, beasts, binoculars, weather and radio.
import type { Game } from './main';
import { PARTIES } from './guests';
import { SPECIES, speciesOf } from './photo';
import { make } from './jobkinds';
import type { Family } from './wild';

interface CampSave { d: number; earn: number; stars: number[]; studied: string[]; done: boolean }
const CH = [
  { title: 'Day 1 · Golden Morning', pay: 3000, brief: 'The families want elephants at the water. Glass them first, then take their picture — quietly.' },
  { title: 'Day 2 · Temple Alarm', pay: 3500, brief: 'Chital are barking at the temple ruins. Study the tigress through the glasses and photograph her at ease.' },
  { title: 'Day 3 · Monsoon Snare', pay: 3000, brief: 'Heavy rain, a deer in wire, and an elephant standing on the track. Cut the engine and wait — or honk and take your chances.' },
  { title: 'Day 4 · Night Patrol', pay: 4500, brief: 'Spot eye-shine in your headlights, kill the lights, and creep in on the poachers.' },
  { title: 'Day 5 · The Cover Shot', pay: 5000, brief: 'The magazine wants one frame of the tigress at dusk. Glass her, stay close, and take it as the light goes.' },
];

export class Campaign {
  active = false;
  private dayN = 0;
  private stage = 0;
  private save: CampSave;
  private eleF: Family | null = null;
  private jobTitle = '';
  private flags = { photo: false, nat: false, clean: true, waited: false, bluff: false, crept: false, spottedEarly: false };
  private stopT = 0;
  private chargeT = 0;
  private bestQ = -1;
  private bestKind = '';
  private closest = 1e9;
  private wasScanned = new Set<string>();

  constructor(private g: Game) {
    try { this.save = JSON.parse(localStorage.getItem('rb.campaign') ?? 'null') ?? { d: 1, earn: 0, stars: [], studied: [], done: false }; }
    catch { this.save = { d: 1, earn: 0, stars: [], studied: [], done: false }; }
  }
  private store() { try { localStorage.setItem('rb.campaign', JSON.stringify(this.save)); } catch { /* private mode */ } }
  resume() { return this.save.done ? 1 : Math.min(5, Math.max(1, this.save.d || 1)); }
  isDone() { return this.save.done; }
  private setLights(on: boolean) { if (this.g.lights !== on) this.g.toggleLights(); }
  private dist(x: number, z: number) { const p = this.g.car.p; return Math.hypot(p[0] - x, p[2] - z); }
  private campD() { const c = this.g.r.w.j.camp.park; return this.dist(c[0], c[1]); }
  private atCamp() { return this.campD() < 16 && Math.abs(this.g.car.speed) < 1.2; }
  private templeSpot(): [number, number] { const t = this.g.chart.places.find(q => /temple|ruin/i.test(q.id + ' ' + q.name)); return t ? [t.x, t.z] : this.shoreSpot(); }
  private shoreSpot() { const W = this.g.r.w, wt = W.j.water; let ax = wt.x + 30, az = wt.z + 14; for (let i = 0; i < 30 && W.height(ax, az) < wt.y + .35; i++) { ax += 4; az += 2; } return [ax, az] as [number, number]; }
  private say(t: string) { this.g.day.say('guard', t); }

  async start(d: number) {
    const g = this.g, D = g.day;
    if (this.active || D.busy) return;
    this.dayN = d; this.stage = 0; this.stopT = 0; this.chargeT = 0; this.closest = 1e9; this.bestQ = -1; this.bestKind = '';
    this.flags = { photo: false, nat: false, clean: true, waited: false, bluff: false, crept: false, spottedEarly: false };
    this.wasScanned.clear();
    if (d === 1 && this.save.done) { this.save = { d: 1, earn: 0, stars: [], studied: [], done: false }; this.store(); }
    await D.alone(null);
    D.jobs.clear();
    g.night = d === 4; g.monsoon = d === 3 || d === 4; this.setLights(d === 3 || d === 4);
    g.cat.holdP = null; g.cat.scanned = false;
    const W = g.r.w;
    if (d === 1) {
      const fam = PARTIES.find(p => p.who.length >= 3) ?? PARTIES[0];
      D.party = fam; try { D.seats(fam); } catch { /* seats are cosmetic here */ }
      g.cam.full = 1;
      const [ax, az] = this.shoreSpot();
      this.eleF = g.wild.add(['elephant', 'elephant', 'elephant', 'calf'], ax, az, 16);
      D.jobs.guests.push(this.eleF);
    } else if (d === 2) {
      const t = this.templeSpot();
      g.cat.p = [t[0], W.height(t[0], t[1]), t[1]]; g.cat.holdP = [...g.cat.p]; g.cat.mood = 'lie'; g.cat.speed = 0;
      g.wild.add(['stag', 'hind', 'hind', 'hind'], t[0] + 22, t[1] + 16, 14);
    } else if (d === 3) {
      const Dd = D.jobs;
      let j: ReturnType<typeof make> = null; for (let i = 0; i < 60 && !j; i++) j = make('trapped', Dd);
      const n = g.roads.near(W.j.water.x + 90, W.j.water.z + 46), rp = g.roads.n[n];
      if (j) { j.at = [rp[0] + 7, rp[1] + 5]; j.pay = 0; j.rep = 0; this.jobTitle = j.title; Dd.take(j); }
      const n2 = g.roads.near((rp[0] + g.car.p[0]) / 2, (rp[1] + g.car.p[2]) / 2), bp = g.roads.n[n2];
      this.eleF = g.wild.add(['elephant', 'elephant'], bp[0] + 2, bp[1], 8);
      this.eleF.mode = 'held'; this.eleF.home = [bp[0] + 2, bp[1], 8];
      for (const b of this.eleF.m) { b.act = 'stand'; b.to = null; }
    } else if (d === 4) {
      const Dd = D.jobs; let j: ReturnType<typeof make> = null;
      for (let i = 0; i < 400 && !j; i++) j = make('poachers', Dd);
      if (j) {
        const cp = W.j.camp.park; let node = 0, bd = 1e9;
        g.roads.n.forEach((q, i) => { const dd = Math.abs(Math.hypot(q[0] - cp[0], q[1] - cp[1]) - 430); if (dd < bd) { bd = dd; node = i; } });
        j.data = node; j.at = [...g.roads.n[node]]; j.pay = 0; j.rep = 0; this.jobTitle = j.title; Dd.take(j);
      }
    } else {
      const [ax, az] = this.shoreSpot();
      g.cat.p = [ax, W.height(ax, az), az]; g.cat.holdP = [...g.cat.p]; g.cat.mood = 'lie'; g.cat.speed = 0;
    }
    this.active = true;
    if ((d === 3 || d === 4) && !this.jobTitle) { this.fail('The forest office could not raise anyone on the radio. Try the day again tomorrow.'); return; }
    D.flash(CH[d - 1].title, CH[d - 1].brief, 8);
    this.say(CH[d - 1].brief);
  }

  goal(): [string, string] {
    const g = this.g, D = g.day, t = CH[this.dayN - 1].title, J = D.jobs;
    const wp = this.eleF ? [this.eleF.at[0], this.eleF.at[1]] : [0, 0];
    switch (this.dayN) {
      case 1: return this.stage === 0 ? [t, `Drive to the waterhole elephants, ${J.way(wp[0], wp[1])}`]
        : this.stage === 1 ? [t, 'Glass an elephant through the binoculars (B)']
        : this.stage === 2 ? [t, 'Photograph the elephants, undisturbed (F)']
        : [t, 'Back to camp and log the morning'];
      case 2: { const tp = this.templeSpot(); return this.stage === 0 ? [t, `Follow the alarms to the temple, ${J.way(tp[0], tp[1])}`]
        : this.stage === 1 ? [t, 'Study the tigress through the binoculars (B)']
        : this.stage === 2 ? [t, 'A clean natural-behaviour shot (F)'] : [t, 'Back to camp and log the morning']; }
      case 3: return this.stage === 0 ? [t, this.eleF && this.dist(wp[0], wp[1]) < 55 ? 'Hold still — engine off, wait her out (or honk, H)' : `The track to the snare is blocked. ${J.way(wp[0], wp[1])}`]
        : this.stage === 1 ? (J.live ? [t, J.live.goal()[1]] : [t, 'Reach the trapped deer'])
        : [t, 'Back to camp through the rain'];
      case 4: return this.stage === 0 ? [t, 'Headlights on — spot eye-shine in the dark']
        : this.stage === 1 ? [t, 'Lights OFF (L). Creep within 25 m unseen']
        : [t, 'Close in and make the arrest'];
      default: return this.stage === 0 ? [t, `Track her to the northern waterhole, ${J.way(g.cat.p[0], g.cat.p[2])}`]
        : this.stage === 1 ? [t, 'Glass her through the binoculars (B)']
        : this.stage === 2 ? [t, 'As night falls — the cover shot, at ease (F)']
        : [t, 'Back to camp with the feature'];
    }
  }

  onHorn() {
    if (!this.active || this.dayN !== 3 || !this.eleF || this.flags.bluff || this.flags.waited) return;
    const f = this.eleF, d = this.dist(f.at[0], f.at[1]);
    if (d > 48) return;
    this.flags.bluff = true; this.flags.clean = false; this.chargeT = 1.6;
    f.mode = 'move';
    for (const b of f.m) { b.act = 'run'; b.hurry = 2.1; b.to = [this.g.car.p[0] + (Math.random() - .5) * 6, this.g.car.p[2] + (Math.random() - .5) * 6]; }
    this.say('That was honking at an elephant. Hold on—');
  }

  onPhoto(s: { kind: string | null; q: number }) {
    if (!this.active || !s.kind) return;
    if (s.q > this.bestQ) { this.bestQ = s.q; this.bestKind = s.kind; }
    const cat = this.g.cat;
    if (this.dayN === 1 && s.kind === 'elephant') this.flags.photo = true;
    if ((this.dayN === 2 || this.dayN === 5) && s.kind === 'tigress') {
      this.flags.photo = true;
      this.flags.nat = cat.scanned && (cat.mood === 'lie' || cat.mood === 'resting');
    }
  }

  private markStudied() {
    const g = this.g;
    if (g.cat.scanned && !this.wasScanned.has('tigress')) { this.wasScanned.add('tigress'); if (!this.save.studied.includes('tigress')) this.save.studied.push('tigress'); }
    for (const f of g.wild.fam) for (const b of f.m) {
      const k = speciesOf(b.kind);
      if (b.scanned && !this.wasScanned.has(b.kind)) { this.wasScanned.add(b.kind); if (!this.save.studied.includes(k)) this.save.studied.push(k); }
    }
    this.store();
  }

  private cleanup() {
    const g = this.g;
    this.active = false;
    g.cat.holdP = null;
    if (this.eleF) { g.wild.remove(this.eleF); this.eleF = null; }
    g.day.jobs.clear();
    g.night = false; g.monsoon = false;
  }

  private fail(why: string) {
    const d = this.dayN, t = CH[d - 1].title;
    this.cleanup();
    this.g.card(t + ' — not this time', `<p>${why}</p>`, [['Try the day again', () => { this.g.close(); void this.start(d); }], ['Back to the camp board', () => { this.g.close(); this.g.day.camp(); }]]);
  }

  private complete() {
    const g = this.g, D = g.day, d = this.dayN;
    const bonus = (d === 3 && this.flags.waited ? 500 : 0) + (d === 4 && this.flags.crept ? 500 : 0) + (d === 5 && this.flags.nat ? 500 : 0);
    const pay = CH[d - 1].pay + bonus;
    const stars = Math.max(3, Math.min(5, 3 + (this.flags.photo ? 1 : 0) + (this.flags.clean ? 1 : 0)));
    D.s.money += pay; this.save.earn += pay; this.save.stars[d - 1] = stars;
    const fin = d === 5;
    if (fin) this.save.done = true;
    this.save.d = Math.min(5, d + 1);
    this.store();
    this.cleanup();
    D.standing(2);
    D.save();
    if (fin) { this.completionCard(); return; }
    g.card(CH[d - 1].title + ' — done', `<p>${stars} stars. The office pays ${D.rs(pay)}${bonus ? `, including a ${D.rs(bonus)} bonus` : ''}.</p>`, [
      [`Day ${d + 1}: ${CH[d].title.split('· ')[1]}`, () => { g.close(); D.camp(); void this.start(d + 1); }],
      ['Back to the camp board', () => { g.close(); D.camp(); }],
    ]);
  }

  private completionCard() {
    const D = this.g.day, s = this.save;
    const top = Object.entries(D.s.book).sort((a, b) => b[1].best - a[1].best).slice(0, 3);
    const shots = top.map(([k, b]) => { const img = D.bank.get(k) ?? b.img; return img ? `<figure><img alt="Your photograph" src="${img}"><figcaption>${SPECIES[k]?.name ?? k}</figcaption></figure>` : ''; }).join('');
    const studied = s.studied.map(k => SPECIES[k]?.name ?? k).join(', ') || 'none yet';
    const totalStars = s.stars.reduce((a, b) => a + b, 0);
    this.g.card('Five Days in Ranbagh — complete', `<p>Five mornings, one jeep, and the whole forest had a name by Friday.</p><div class="arc cmp">${shots}</div><dl><dt>Earned over the five days</dt><dd>${D.rs(s.earn)}</dd><dt>Species studied through the glasses</dt><dd>${studied}</dd><dt>Stars earned</dt><dd>${totalStars} of 25</dd><dt>Best frame of the week</dt><dd>${this.bestKind ? `${SPECIES[this.bestKind]?.name ?? this.bestKind}${this.bestQ > 0 ? ` — quality ${this.bestQ.toFixed(2)}` : ''}` : 'none kept'}</dd><dt>Closest you crept to her</dt><dd>${this.closest < 1e8 ? `${Math.round(this.closest)} m` : '—'}</dd></dl>`, [
      ['Run it again', () => { this.save = { d: 1, earn: 0, stars: [], studied: [], done: false }; this.store(); this.g.close(); D.camp(); void this.start(1); }],
      ['Free roam', () => { this.g.close(); D.camp(); }],
    ], 'wide');
  }

  tick(dt: number) {
    if (!this.active) return;
    const g = this.g, D = g.day, cat = g.cat;
    if (D.phase !== 'drive') { this.cleanup(); return; }
    this.markStudied();
    if (cat.mood === 'flee' && (this.dayN === 2 || this.dayN === 5)) this.flags.clean = false;
    if (this.dayN === 5) this.closest = Math.min(this.closest, Math.hypot(cat.p[0] - g.car.p[0], cat.p[2] - g.car.p[2]));
    const J = D.jobs;

    if (this.dayN === 1) {
      if (this.stage === 0 && this.eleF && this.dist(this.eleF.at[0], this.eleF.at[1]) < 75) { this.stage = 1; this.say('Elephants at the water — and not one of them has seen us. Glass the big one (B).'); }
      else if (this.stage === 1 && this.eleF?.m.some(b => b.scanned)) { this.stage = 2; this.say('Studied. Now her picture, while she is still at ease.'); }
      else if (this.stage === 2 && this.flags.photo) this.stage = 3;
      else if (this.stage === 3 && this.atCamp()) this.complete();
    } else if (this.dayN === 2) {
      const tp = this.templeSpot();
      if (this.stage === 0 && this.dist(tp[0], tp[1]) < 65) { this.stage = 1; this.say('There — down by the stones. Glasses up (B), and hold still.'); }
      else if (this.stage === 1 && cat.scanned) { this.stage = 2; this.say('Studied. One clean frame of her at ease, and the morning is ours.'); }
      else if (this.stage === 2 && this.flags.photo) { this.stage = 3; this.say(this.flags.nat ? 'At ease, and she never knew. That is the picture.' : 'Got her — she knows we are here, but it is logged.'); }
      else if (this.stage === 3 && this.atCamp()) this.complete();
    } else if (this.dayN === 3) {
      if (this.stage === 0 && this.eleF) {
        const f = this.eleF, d = this.dist(f.at[0], f.at[1]);
        if (this.chargeT > 0) {
          this.chargeT -= dt;
          if (this.chargeT <= 0) { const a = Math.atan2(g.car.p[2] - f.at[1], g.car.p[0] - f.at[0]); g.wild.push(f, [f.at[0] + Math.sin(a + 1.4) * 34, f.at[1] + Math.cos(a + 1.4) * 34], 1); this.stage = 1; this.say('She has had her bluff. The track is ours — slowly, to the wire.'); }
        } else if (!this.flags.waited && !this.flags.bluff) {
          if (d < 45 && Math.abs(g.car.speed) < .6) { this.stopT += dt; if (this.stopT > 2.5) { this.flags.waited = true; const a = Math.atan2(g.car.p[2] - f.at[1], g.car.p[0] - f.at[0]); g.wild.push(f, [f.at[0] + Math.sin(a + 1.4) * 34, f.at[1] + Math.cos(a + 1.4) * 34], 1); this.stage = 1; this.say('There. Engine off, patience — she decides we are furniture and moves on.'); } }
          else this.stopT = Math.max(0, this.stopT - dt);
        }
      } else if (this.stage === 1) {
        if (!J.live && !this.jobTitle) { /* job maker failed upstream */ }
        if (!J.live) {
          const done = J.done.some(q => q.title === this.jobTitle);
          if (done) { this.stage = 2; this.say('Free, and gone into the rain. Back to camp the same slow way.'); }
          else if (this.jobTitle) this.fail('The deer tore itself free in the wire before Raghu could reach it. Come up slower next time.');
        }
      }
      else if (this.stage === 2 && this.atCamp()) this.complete();
    } else if (this.dayN === 4) {
      const mk = J.live?.marks()[0];
      const bx = mk?.x ?? J.job?.at[0] ?? 0, bz = mk?.z ?? J.job?.at[1] ?? 0;
      const d = this.dist(bx, bz);
      if (this.stage === 0) {
        if (g.lights && d < 60) { this.stage = 1; this.say('Eye-shine — there. Lights OFF (L), and creep in slow.'); }
      } else if (this.stage === 1) {
        if (d < 40 && g.lights && !this.flags.spottedEarly) { this.flags.spottedEarly = true; this.flags.clean = false; this.say('Lights — they will hear us. Off, now.'); }
        if (d < 40 && !g.lights) { this.flags.crept = true; this.stage = 2; this.say('Close enough that neither of them has heard a thing. Together now.'); }
      } else if (this.stage === 2) {
        if (!J.live) {
          if (J.done.some(q => q.title === this.jobTitle)) this.complete();
          else this.fail('The motorbike got away into the dark. Raghu has the plate — tomorrow night, then.');
        }
      }
    } else {
      if (this.stage === 0) { const dc = Math.hypot(cat.p[0] - g.car.p[0], cat.p[2] - g.car.p[2]); if (dc < 75) { this.stage = 1; this.say('She is down by the water. Glasses up — study her first.'); } }
      else if (this.stage === 1 && cat.scanned) { this.stage = 2; g.night = true; this.setLights(true); this.say('Studied. The light is going — her picture, now, before dark takes the detail.'); }
      else if (this.stage === 2 && this.flags.photo) this.stage = 3;
      else if (this.stage === 2 && (cat.mood === 'flee') && !this.flags.photo) { this.stage = 3; this.say('Gone. No frame — but the tracking was clean work all the same.'); }
      else if (this.stage === 3 && this.atCamp()) this.complete();
    }
  }
}
