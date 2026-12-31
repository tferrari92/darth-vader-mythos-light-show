// The two Arduino Nanos, running the compiled firmware, and everything wired to them.
// Works in a browser worker and in Node. Needs the globals avr8js, SONGS and FIRMWARE.
const MHZ = 16;
const US = MHZ;            // cycles per microsecond
const MS = MHZ * 1000;     // cycles per millisecond

const BUTTONS = {
  power: 0xBA45FF00, stop: 0xB847FF00,
  1: 0xF30CFF00, 2: 0xE718FF00, 3: 0xA15EFF00, 4: 0xF708FF00, 5: 0xE31CFF00,
};

const decode = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

class Nano {
  constructor(binary) {
    const A = avr8js;
    const flash = new Uint16Array(0x4000);
    new Uint8Array(flash.buffer).set(binary);
    this.cpu = new A.CPU(flash);
    this.timers = [A.timer0Config, A.timer1Config, A.timer2Config].map(c => new A.AVRTimer(this.cpu, c));
    this.B = new A.AVRIOPort(this.cpu, A.portBConfig);
    this.C = new A.AVRIOPort(this.cpu, A.portCConfig);
    this.D = new A.AVRIOPort(this.cpu, A.portDConfig);
    this.usart = new A.AVRUSART(this.cpu, A.usart0Config, 16e6);
    this.twi = new A.AVRTWI(this.cpu, A.twiConfig, 16e6);
    this.log = '';
    this.onLine = () => {};
    this.usart.onByteTransmit = b => {
      if (b === 10) { this.onLine(this.log.trim()); this.log = ''; }
      else this.log += String.fromCharCode(b);
    };
  }
  runTo(cycle) {
    const { cpu } = this, step = avr8js.avrInstruction;
    const data = cpu.data;
    while (cpu.cycles < cycle) {
      const masked = !(data[95] & 0x80);
      step(cpu);
      // A real AVR always runs one more instruction after interrupts are enabled.
      // The compiler counts on it when it moves the stack pointer.
      if (masked && data[95] & 0x80) step(cpu);
      cpu.tick();
    }
  }
}

// Decodes a WS2812 data line from the width of its pulses.
class PixelLine {
  constructor(bytes) { this.data = new Uint8Array(bytes); this.shown = new Uint8Array(bytes); this.bits = 0; this.last = 0; this.frames = 0; this.badBits = 0; this.level = false; }
  edge(level, cycle) {
    if (level === this.level) return;
    this.level = level;
    if (level) {
      if (cycle - this.last > 50 * US) this.latch();
      this.rise = cycle;
    } else {
      const width = cycle - this.rise;
      const one = width > 0.55 * US;
      if (width < 3 || width > 2 * US) this.badBits++;
      const i = this.bits >> 3;
      if (i < this.data.length) {
        const m = 0x80 >> (this.bits & 7);
        this.data[i] = one ? this.data[i] | m : this.data[i] & ~m;
      }
      this.bits++;
    }
    this.last = cycle;
  }
  latch() { if (this.bits) { this.shown.set(this.data); this.frames++; this.lastBits = this.bits; } this.bits = 0; }
}

class Rig {
  constructor(opts = {}) {
    this.world = { accessory: true, water: true, fireCable: true, ...opts };
    this.events = [];
    this.mainBinary = decode(FIRMWARE.main); this.accBinary = decode(FIRMWARE.accessory);
    this.pca = new Uint8Array(256); this.pcaReg = 0;
    this.track = 0; this.trackEnd = 0; this.volume = 0; this.i2cErrors = 0; this.i2cStretchMax = 0;
    this.now = 0; this.busyUntil = 0;
    this.bootMain(); this.bootAcc();
  }
  note(who, text) { this.events.push({ t: this.now / MS / 1000, who, text }); if (this.onEvent) this.onEvent(this.events[this.events.length - 1]); }

  bootMain() {
    const n = this.main = new Nano(this.mainBinary);
    n.cpu.cycles = this.now;
    n.onLine = s => this.note('main', s);
    n.D.setPin(2, true);           // IR receiver idles high
    n.D.setPin(4, true);           // BUSY idles high
    this.irQueue = [];
    n.D.setPin(4, !(this.track && this.now < this.trackEnd));
    this.serial = { level: true, bit: -1, byte: 0, start: 0, buffer: [] };
    n.B.addListener(v => this.mp3Edge(!!(v & 8), n.cpu.cycles));
    n.twi.eventHandler = this.bus();
  }
  bootAcc() {
    this.front = new PixelLine(FIRMWARE.front * 4);
    this.rear = new PixelLine(FIRMWARE.rear * 3);
    if (!this.world.accessory) { this.acc = null; return; }
    const n = this.acc = new Nano(this.accBinary);
    n.cpu.cycles = this.now;
    n.onLine = s => this.note('acc', s);
    n.D.addListener(v => { this.front.edge(!!(v & 64), n.cpu.cycles); this.rear.edge(!!(v & 128), n.cpu.cycles); });
    this.setWater(this.world.water);
    this.pwm = { fan: this.meter(n.B, 1), saber: this.meter(n.B, 2) };
    this.discs = false;
  }
  // Average level of a PWM pin.
  meter(port, bit) {
    const n = this.acc, m = { on: 0, since: n.cpu.cycles, from: n.cpu.cycles, level: false };
    port.addListener(v => { const l = !!(v & (1 << bit)); if (l === m.level) return; const c = n.cpu.cycles; if (m.level) m.on += c - m.since; m.since = c; m.level = l; });
    m.read = () => { const c = n.cpu.cycles; if (m.level) { m.on += c - m.since; m.since = c; } const r = c > m.from ? m.on / (c - m.from) : 0; m.on = 0; m.from = c; return Math.min(1, r); };
    return m;
  }

  // ---- I2C: the main Nano is the master; the lamp driver and the other Nano listen.
  bus() {
    const twi = this.main.twi, cpu = this.main.cpu;
    let target = 0, first = false;
    const byteTime = () => 9 * Math.round(16e6 / twi.sclFrequency);
    const later = (f, d) => cpu.addClockEvent(f, d);
    // Hands one bus event to the second Nano and waits until its program has dealt with it.
    const toSlave = (status, data, done) => {
      const s = this.acc;
      if (!s) return done(false);
      const c = s.cpu.data;
      const ready = () => (c[0xbc] & 0x45) === 0x45 && !(c[0xbc] & 0x80);
      if (!ready()) return done(false);
      if (data !== null) c[0xbb] = data;
      s.twi.updateStatus(status);
      const began = cpu.cycles;
      const wait = () => {
        if (this.now && s !== this.acc) return done(false);
        const pending = s.pendingTwi();
        if (!pending) { this.i2cStretchMax = Math.max(this.i2cStretchMax, cpu.cycles - began); return done(true); }
        later(wait, 40);
      };
      later(wait, 40);
    };
    return {
      start: () => { this.busyUntil = this.now + 2 * MS; later(() => twi.completeStart(), 80); },
      stop: () => { const t = target; target = 0; later(() => { if (t === 0x23) toSlave(0xa0, null, () => {}); twi.completeStop(); }, 80); },
      connectToSlave: (addr, write) => later(() => {
        if (addr === 0x40) { target = addr; first = write; return twi.completeConnect(true); }
        if (addr === 0x23 && write) return toSlave(0x60, null, ok => { target = ok ? addr : 0; if (!ok) this.i2cErrors++; twi.completeConnect(ok); });
        target = 0; if (addr !== 0x40) this.i2cErrors++; twi.completeConnect(false);
      }, byteTime()),
      writeByte: v => later(() => {
        if (target === 0x23) return toSlave(0x80, v, ok => twi.completeWrite(ok));
        if (first) { this.pcaReg = v; first = false; } else { this.pca[this.pcaReg] = v; if (this.pca[0] & 0x20) this.pcaReg = (this.pcaReg + 1) & 255; }
        twi.completeWrite(true);
      }, byteTime()),
      readByte: () => later(() => { const v = this.pca[this.pcaReg]; if (this.pca[0] & 0x20) this.pcaReg = (this.pcaReg + 1) & 255; twi.completeRead(v); }, byteTime()),
    };
  }

  // ---- MP3 player: listens to the real serial line and answers with BUSY.
  mp3Edge(level, cycle) {
    const s = this.serial, bit = 16e6 / 9600;
    if (level === s.level) return;
    if (s.start) {
      // fill the bits since the last edge
      const upto = Math.round((cycle - s.start) / bit);
      for (; s.bit < upto; s.bit++) if (s.bit >= 1 && s.bit <= 8) s.byte |= (s.level ? 1 : 0) << (s.bit - 1);
      if (s.bit >= 9) { this.mp3Byte(s.byte); s.start = 0; }
    }
    if (!s.start && !level) { s.start = cycle; s.bit = 0; s.byte = 0; }
    s.level = level; s.edgeAt = cycle;
  }
  mp3Idle() { // the line went quiet: close the byte in progress
    const s = this.serial, bit = 16e6 / 9600;
    if (s.start && this.main.cpu.cycles - s.start > 10 * bit) {
      for (; s.bit < 9; s.bit++) if (s.bit >= 1) s.byte |= (s.level ? 1 : 0) << (s.bit - 1);
      this.mp3Byte(s.byte); s.start = 0;
    }
  }
  mp3Byte(b) {
    const q = this.serial.buffer;
    q.push(b);
    while (q.length && q[0] !== 0xaa) q.shift();
    if (q.length < 3 || q.length < q[2] + 4) return;
    const f = q.splice(0, q[2] + 4);
    const sum = f.slice(0, -1).reduce((a, x) => a + x, 0) & 255;
    if (sum !== f[f.length - 1]) return this.note('mp3', 'Mensaje dañado');
    if (f[1] === 0x07) this.play(f[3] << 8 | f[4]);
    else if (f[1] === 0x04 || f[1] === 0x10) { this.track = 0; this.main.D.setPin(4, true); this.note('mp3', 'Se detiene'); }
    else if (f[1] === 0x13) { this.volume = f[3]; this.note('mp3', 'Volumen ' + f[3]); }
    else this.note('mp3', 'Comando ' + f.map(x => x.toString(16)).join(' '));
  }
  play(track) {
    this.track = track; this.trackStart = this.now;
    this.trackEnd = track === 6 ? Infinity : this.now + Math.round((PLAYER_DELAY + (SONGS[track] ? SONGS[track].seconds : 60)) * 1000 * MS);
    this.main.D.setPin(4, false);
    this.note('mp3', 'Pista ' + track);
  }

  // ---- Remote: a real NEC frame on the receiver pin (active low).
  press(name, repeats = 0) {
    const code = BUTTONS[name];
    let t = Math.max(this.main.cpu.cycles, this.irEnd || 0) + 2 * MS;
    const push = (level, us) => { this.irQueue.push([t, level]); t += us * US; };
    push(false, 9000); push(true, 4500);
    for (let i = 0; i < 32; i++) { push(false, 560); push(true, (code >>> i) & 1 ? 1690 : 560); }
    push(false, 560); push(true, 40000);
    for (let r = 0; r < repeats; r++) { push(false, 9000); push(true, 2250); push(false, 560); push(true, 96000); }
    this.irEnd = t;
    this.note('ir', name);
  }
  setWater(on) { this.world.water = on; if (this.acc) this.acc.D.setPin(2, !on); }
  setAccessory(on) {
    this.world.accessory = on;
    if (on && !this.acc) this.bootAcc();
    if (!on) { this.acc = null; this.front = new PixelLine(FIRMWARE.front * 4); this.rear = new PixelLine(FIRMWARE.rear * 3); }
  }
  resetMain() { this.track = 0; this.bootMain(); }

  // Runs both chips side by side.
  run(ms) {
    const end = this.now + Math.round(ms * MS);
    while (this.now < end) {
      // Short steps only while the two chips are talking.
      const slice = (this.now < this.busyUntil || this.irQueue.length ? 20 : 250) * US;
      this.now = Math.min(end, this.now + slice);
      while (this.irQueue.length && this.irQueue[0][0] <= this.now) this.main.D.setPin(2, this.irQueue.shift()[1]);
      if (this.track && this.now >= this.trackEnd) { this.track = 0; this.main.D.setPin(4, true); this.note('mp3', 'Terminó la pista'); }
      this.main.runTo(this.now);
      if (this.serial.start) this.mp3Idle();
      if (this.acc) this.acc.runTo(this.now);
    }
  }

  // What you would see and measure right now.
  state() {
    const lamp = o => [0, 1, 2, 3].map(c => {
      const r = 6 + 4 * (o + c), p = this.pca;
      if (p[r + 3] & 16) return 0;
      if (p[r + 1] & 16) return 1;
      return ((p[r + 2] | p[r + 3] << 8) - (p[r] | p[r + 1] << 8)) / 4095;
    });
    const c = this.acc && this.acc.cpu.cycles;
    for (const l of [this.front, this.rear]) if (l.bits && c - l.last > 50 * US) l.latch();
    return {
      t: this.now / MS / 1000,
      lamps: { frontLeft: lamp(0), backLeft: lamp(4), backRight: lamp(8), frontRight: lamp(12) },
      front: this.front.shown, rear: this.rear.shown,
      discs: this.acc ? this.acc.D.pinState(4) === 1 : false,
      fan: this.acc ? this.pwm.fan.read() : 0,
      saber: this.acc ? this.pwm.saber.read() : 0,
      track: this.track, trackTime: this.track ? (this.now - this.trackStart) / MS / 1000 : 0,
    };
  }
}
// The slave has dealt with a bus event once its program clears the TWI flag,
// or once the interrupt has been taken (avr8js clears the flag then) and has returned.
Nano.prototype.pendingTwi = function () {
  const d = this.cpu.data;
  if (d[0xbc] & 0x80) return true;       // interrupt not taken yet
  return !(d[0x5f] & 0x80);              // still inside the interrupt
};
if (typeof module !== 'undefined') module.exports = { Rig, BUTTONS };
