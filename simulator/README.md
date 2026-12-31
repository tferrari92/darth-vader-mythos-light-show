# Simulator

Runs the **real compiled firmware** of both Nanos, not a copy of the logic: an emulator of the ATmega328P
([avr8js](https://github.com/wokwi/avr8js), MIT) executes the same bytes that get flashed. The page itself is in Spanish.

## Changing a show

1. Edit `master/master.ino` (or `accessory/accessory.ino`).
2. Compile and open the simulator:

   ```bash
   python3 simulator/build.py --serve
   ```

3. Press the show's number. *Cargar la música* loads the MP3s from the SD card, named with their track number
   (`0001 - ….mp3`). They stay in your browser: they are not uploaded or committed.
4. Run every show and fault, and refresh the results the page shows. It takes a few minutes and needs Node:

   ```bash
   python3 simulator/build.py --test
   ```

   For one show, with its timeline: `node simulator/test.js show 2`

`build.py` needs `arduino-cli` and the same libraries as the boards. It takes `MultiRGBWLeds` from the folder next to
this repo, or from `--library PATH`. Commit `firmware.js` and `results.js` with the sketch, so the page matches the code.

## What is simulated

| Real | Here |
|---|---|
| Both Nanos, their timers, interrupts and serial ports | Emulated, instruction by instruction |
| I²C between the boxes and to the PCA9685 | Byte by byte. The second Nano answers with its own code |
| Remote | NEC frames on pin D2, decoded by IRremote |
| MP3 module | Reads the serial orders and drives BUSY. `PLAYER_DELAY` (0.3 s) is inferred from track 1, not measured |
| LED strips | Decoded from the pulses on D6 and D7 |
| Discs, fan, lightsaber, water sensor | Pin levels only |

**Not simulated:** wiring, fuses, the supply, real currents, brightness, and how the vapor behaves. The vapor on
screen is a drawing. A pass here doesn't replace trying it on the boards.

## Files

| File | |
|---|---|
| `songs.js` | Track names and lengths. Those marked `guess` were not measured |
| `rig.js` | The two boards and what is wired to them. If a pin changes in the sketches, change it here |
| `index.html`, `worker.js` | The page |
| `build.py`, `test.js` | Compile and test |
| `firmware.js`, `results.js` | Generated |
| `avr8js.js` | The emulator, version 0.21.2, bundled |
