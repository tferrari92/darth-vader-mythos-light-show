// Runs both chips off the page's main thread and reports what they do.
importScripts('avr8js.js', 'songs.js', 'firmware.js', 'rig.js');
const rig = new Rig();
rig.onEvent = e => postMessage({ event: e });

let paused = false, due = performance.now(), mark = due, markSim = 0, speed = 1;
const channel = new MessageChannel();
channel.port1.onmessage = loop;

function loop() {
  if (paused) return;
  const now = performance.now();
  if (now < due) return void setTimeout(loop, due - now);
  rig.run(20);
  const s = rig.state();
  if (now - mark > 1000) { speed = (s.t - markSim) * 1000 / (now - mark); mark = now; markSim = s.t; }
  postMessage({ state: { ...s, front: s.front.slice(), rear: s.rear.slice(), speed } });
  due = Math.max(due + 20, now - 60);
  channel.port2.postMessage(0);
}
onmessage = ({ data }) => {
  if (data.press) rig.press(data.press);
  if ('water' in data) rig.setWater(data.water);
  if ('accessory' in data) rig.setAccessory(data.accessory);
  if (data.length) SONGS[data.length.track].seconds = data.length.seconds;
  if (data.resetMain) rig.resetMain();
  if ('paused' in data && data.paused !== paused) {
    paused = data.paused;
    if (!paused) { due = mark = performance.now(); markSim = rig.now / 16e6; loop(); }
  }
};
loop();
