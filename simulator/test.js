// Runs every show and every fault with the compiled firmware, and writes results.js.
//   node simulator/test.js           everything (a few minutes)
//   node simulator/test.js show 2    only show 2, with its timeline
const fs = require('fs'), path = require('path'), vm = require('vm');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const load = f => fs.readFileSync(path.join(__dirname, f), 'utf8');
vm.runInThisContext(['avr8js.js', 'songs.js', 'firmware.js', 'rig.js'].map(load).join('\n') + '\nglobalThis.Rig = Rig; globalThis.SONGS = SONGS;');

const lit = d => d.some(v => v > 0);
const sec = v => v.toFixed(1).replace('.', ',') + ' s';
const REST = { frontLeft: [0, 0, 0, .1], frontRight: [0, 0, 0, 1] }; // white lamps of the ambient scene

class Bench {
  constructor(opts) { this.rig = new Rig(opts); this.marks = []; this.was = {}; this.run(5); this.start(); }
  start() { this.t0 = this.rig.now / 16e6; this.marks = []; return this; }
  press(k, repeats) { this.rig.press(k, repeats); return this; }
  run(seconds) {
    for (let i = 0; i < Math.round(seconds * 20); i++) {
      this.rig.run(50);
      const s = this.s = this.rig.state();
      const is = { vapor: s.discs, fan: s.fan > .1, rear: lit(s.rear), front: lit(s.front), saber: s.saber > .5, lamps: Object.values(s.lamps).some(lit) };
      for (const k in is) if (is[k] !== !!this.was[k]) this.marks.push({ t: s.t - (this.t0 || 0), what: k, on: is[k] });
      this.was = is;
    }
    return this;
  }
  at(what, on) { const m = this.marks.find(m => m.what === what && m.on === on); return m && m.t; }
  get accessoryOff() { const s = this.s; return !s.discs && s.fan < .01 && s.saber < .01 && !lit(s.rear) && !lit(s.front); }
  get resting() { return Object.entries(REST).every(([k, v]) => v.every((x, i) => Math.abs(this.s.lamps[k][i] - x) < .02)); }
  get dark() { return !Object.values(this.s.lamps).some(lit); }
  get reboots() { return this.rig.events.filter(e => e.who === 'mp3' && e.text.startsWith('Volumen')).length - 1; }
}

const checks = {
  show(n) {
    const b = new Bench().press(n).run(Math.max(SONGS[n].seconds, 105) + 5);
    const on = b.at('vapor', true), off = b.at('vapor', false);
    if (!process.env.QUIET && process.argv[2] === 'show') {
      for (const m of b.marks) console.log(sec(m.t).padStart(9), m.what, m.on ? 'on' : 'off');
      for (const e of b.rig.events) if (e.t > b.t0) console.log(sec(e.t - b.t0).padStart(9), e.who + ':', e.text);
    }
    return { name: 'Show ' + n + ': ' + SONGS[n].name, ok: b.reboots === 0 && b.accessoryOff && b.resting,
      detail: (on ? `Fuego de ${sec(on)} a ${off ? sec(off) : 'nunca'}. ` : 'Sin fuego. ') + 'Termina en la luz de reposo' };
  },
  stop() {
    const b = new Bench().press(1).run(20).start().press('stop').run(3);
    return { name: 'Frenar en pleno fuego', ok: b.accessoryOff && b.resting && b.rig.track !== 1 && b.at('vapor', false) < .5, detail: `El vapor se corta en ${sec(b.at('vapor', false))}` };
  },
  power() {
    const b = new Bench().press(1).run(20).start().press('power').run(2);
    const rested = b.accessoryOff && b.resting && b.at('vapor', false) < .5;
    b.press('power').run(2);
    return { name: 'Power durante un show', ok: rested && b.dark, detail: 'Corta y queda la luz de reposo. Otra vez, apaga todo' };
  },
  change() {
    const b = new Bench().press(1).run(20).start().press(2).run(3);
    return { name: 'Cambiar de tema', ok: b.accessoryOff && b.rig.track === 2, detail: 'Corta todo y arranca el otro' };
  },
  hold() {
    const b = new Bench().press('power', 12).run(3);
    return { name: 'Mantener Power apretado', ok: b.dark, detail: 'Cuenta una sola vez' };
  },
  water() {
    const b = new Bench().press(2).run(25).start();
    b.rig.setWater(false); b.run(6); const off = b.at('vapor', false);
    b.start(); b.rig.setWater(true); b.run(6); const back = b.at('vapor', true);
    return { name: 'Se acaba el agua', ok: off < 1 && back >= 2.9 && back < 4, detail: off && back ? `El vapor para en ${sec(off)} y vuelve ${sec(back)} después de cargarla` : 'El vapor no reacciona' };
  },
  dry() {
    const b = new Bench({ water: false }).press(1).run(30);
    return { name: 'Arrancar con el tanque vacío', ok: !b.at('vapor', true), detail: 'No prende el vapor' };
  },
  alone() {
    const b = new Bench({ accessory: false }).press(1).run(42);
    return { name: 'Sin la caja accesoria', ok: b.reboots === 0 && b.resting, detail: 'El show sigue con lámparas y música' };
  },
  reboot() {
    const b = new Bench().press(2).run(25).start(); b.rig.resetMain(); b.run(8);
    return { name: 'Se reinicia la caja principal', ok: b.accessoryOff && b.resting, detail: 'Apaga el fuego al arrancar' };
  },
  dead() {
    const b = new Bench().press(2).run(18); const from = b.t0 + b.at('vapor', true);
    b.rig.main.runTo = () => {}; b.start().run(125); const off = b.at('vapor', false);
    return { name: 'La principal deja de responder', ok: off <= 121, detail: off ? `El vapor se corta solo a los ${Math.round(b.t0 + off - from)} s` : 'El vapor no se corta' };
  },
};

if (!isMainThread) {
  const [name, arg] = workerData;
  parentPort.postMessage(checks[name](arg));
} else if (process.argv[2]) {
  const r = checks[process.argv[2]](process.argv[3]);
  console.log(r.ok ? 'OK' : 'FALLA', '-', r.name + '.', r.detail);
  process.exitCode = r.ok ? 0 : 1;
} else {
  const jobs = [...Object.keys(SONGS).map(n => ['show', n]), ...Object.keys(checks).filter(k => k !== 'show').map(k => [k])];
  const results = Array(jobs.length); let next = 0;
  const one = () => new Promise(done => {
    if (next >= jobs.length) return done();
    const i = next++;
    const w = new Worker(__filename, { workerData: jobs[i] });
    const end = r => { results[i] = r; console.log(r.ok ? 'OK   ' : 'FALLA', r.name + '.', r.detail); one().then(done); };
    w.once('message', end); w.once('error', e => end({ name: jobs[i].join(' '), ok: false, detail: String(e.message) }));
  });
  Promise.all(Array.from({ length: require('os').cpus().length }, one)).then(() => {
    fs.writeFileSync(path.join(__dirname, 'results.js'), '// Made by test.js. Do not edit.\nconst RESULTS = ' + JSON.stringify({ checks: results }, null, 2) + ';\n');
    process.exitCode = results.every(r => r.ok) ? 0 : 1;
  });
}
