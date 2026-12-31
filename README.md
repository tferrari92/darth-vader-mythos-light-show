# Darth Vader Mythos Light Show

An IR-remote-driven light-and-effects show for a Darth Vader Mythos statue, built on an
Arduino Nano. Each track on the remote triggers a choreographed routine synchronized to
music played from a DY-SV5W MP3 module.

It is split into two boxes:

- **Main box: 4 RGBW lamps + audio + remote.** That's all you need to run the show.
- **Accessory box** *(optional)*: the front LED strip, the "fire" module (vapor, fan and a rear LED
  strip that lights it) and the lightsaber. Plug it in and the shows use it; without it, they run the same
  with just the lamps and the audio. There is nothing to configure.

## Demo

- 🎥 **Video demo:** _TODO: YouTube link_
- 🖼️ **Build photos:** _TODO: link_

## Architecture

- **Master — Arduino Nano** ([`master/master.ino`](master/master.ino))
  - Drives **4× RGBW lamps** through a **PCA9685** 16-channel PWM driver, using the
    [MultiRGBWLeds](https://github.com/tferrari92/MultiRGBWLeds) library for the animations
    (crossfade, set, side-to-side, spin, flash). *(always on)*
  - Plays audio from a **DY-SV5W** MP3 module (SoftwareSerial). *(always on)*
  - Reads an **IR remote** to select tracks, also in the middle of a show. *(always on)*
  - Sends the accessory box its commands over I²C. If nobody answers, the show goes on.

- **Accessory box — second Arduino Nano** ([`accessory/accessory.ino`](accessory/accessory.ino)) *(optional)*
  - Drives the **55-LED RGBW front strip** and the **WS2812B rear strip** with FastLED, running a
    Perlin-noise fire effect or a solid blue fill.
  - Switches the **ultrasonic discs**, the **fan** and the **lightsaber** through MOSFET modules. The
    lightsaber fades in and out.
  - Reads a **float switch**: with no water, or with the sensor unplugged, there is no vapor. It is meant to
    keep the discs from running dry. The vapor also stops by itself after 2 minutes.
  - It has its own microcontroller so the LED timing doesn't disturb the main box's choreography.
  - [`FastLED_RGBW.h`](accessory/FastLED_RGBW.h) adds RGBW support to FastLED
    (credit: Jim Bumgardner & David Madison).

| Command | Action |
|---------|--------|
| `0xAAAA` / `0xBBBB` | Front strip: fire / blue |
| `0x1101` / `0x1100` | Fire module on / off |
| `0x2201` / `0x2200` | Lightsaber on / off |
| `0xCCCC` | Everything off |

## Bill of materials

Build the main box first; add the accessory box, and only the effects you want, later.

### Main box — 4 lamps + audio
- Arduino Nano (ATmega328P). An Uno works too, with the same pins
- [PCA9685 16-channel PWM driver](https://a.co/d/0jiwvAFP)
- [4× RGBW LED lamps (common-anode)](https://a.co/d/08rguR4Z)
- [DY-SV5W Playback Module MP3 Board](https://a.co/d/0iwnKNiH) 
- [3.5mm Aux Cable](https://a.co/d/05ZY8Oyp)
- [Speaker (I used a Bose SoundLink Mini I)](https://a.co/d/0ehsrhri)
- [microSD card](https://a.co/d/0cLakK3m)
- [IR receiver + IR remote](https://a.co/d/0esAqea8)
- [5V 10A power supply](https://a.co/d/0ai2ccZ6) — the only one, it feeds everything
- 1N5822 Schottky diode — drops the 5 V to about 4.6 V for the lamps
- 1 kΩ and 2 kΩ resistors
- 2 A fuse and holder

#### Optional / Quality of life Items
  - [Lever Wire Connectors](https://a.co/d/073DuDCG)
  - [4x 5 Pin Magnetic Pogo Pin Connector](https://a.co/d/08rJCHPg)
  - [12V DC Male + Female Connector](https://a.co/d/08ywx2uR)
  - [USB Extensions Cable](https://a.co/d/0bbNSKzB)
  - [Matte Window Film](https://a.co/d/0bbNSKzB)

### Accessory box
- Arduino Nano (ATmega328P)
- Three 3 A fuses and one 1 A, with holders
- One D4184 MOSFET module for the vapor, one for the fan and one for the lightsaber
- Input connector rated for 10 A
- Panel connectors with 2, 3, 4 and 6 pins, one of each (see below), plus their plugs

### Front LED strip
- [3.28ft/1m 60 Pixel RGBW (Warm White) Led Strip](https://a.aliexpress.com/_m0XdlDt) — the sketch drives the first 55 pixels
- 330 Ω resistor and 1000 µF capacitor, 10 V or more

### Fire module
- [5V Ultrasonic mist / humidifier module](https://a.aliexpress.com/_m0UEqIB)
- 5 V two-wire fan
- WS2812B strip, 5 V, waterproof, for the vapor slot, and a 330 Ω resistor
- Float switch
- A water container

### Lightsaber
- [3V 260mm White Led Filament](https://a.aliexpress.com/_mP3VffN)
- Transparent Acrylic Tube
- UV Resin
- A resistor for the filament. **Required:** its value depends on the current the filament draws at 3 V

## Wiring

The diagrams are in Spanish.

Each box or module takes a single cable, and every connector has a different number of pins, so they
can't be swapped:

| Cable | Pins |
|-------|------|
| Accessory box → main box | 4: +5V, GND, SDA, SCL |
| Accessory box → fire module | 6: +5V, GND, rear strip data, vapor −, fan −, water sensor |
| Accessory box → front strip | 3: +5V, GND, data |
| Accessory box → lightsaber | 2: +, − |

Without the accessory box, the 5 V supply goes to the main box's same 4-pin connector, using only +5V and GND.

**Main box: which wire goes where**

![Main box wiring](docs/wiring-main.png)

**Accessory box: which wire goes where**

![Accessory box wiring](docs/wiring-accessory.png)

**Schematic**

![Electrical schematic](docs/schematic.svg)

They are generated by [`docs/wiring.py`](docs/wiring.py) and [`docs/schematic.py`](docs/schematic.py).
If a pin changes in the sketches, edit those scripts and run them again.

<details>
<summary>Original wiring diagram (first version: Arduino Uno, separate supplies)</summary>

<p title="wiring" align="center"> <img src="https://i.imgur.com/5GWp9F6.jpeg"> </p>

</details>

## Dependencies

Install via the Arduino IDE Library Manager (or "Add .ZIP Library"):

**Master (always required):**
- **[MultiRGBWLeds](https://github.com/tferrari92/MultiRGBWLeds)** — companion library for this project (RGBW lamp animations). Needs the version where `crossFade` calls
  `yield()`; with an older one, a button pressed during a fade only works when the fade ends
- **Adafruit PWM Servo Driver Library** — PCA9685 control
- **DYPlayerArduino** — DY-SV5W MP3 module
- **IRremote — version 3.x** ⚠️

> **Important: use IRremote 3.x, not 4.x.** This sketch uses IRremote's 3.x
> receive API. IRremote 4.x still *compiles* (via a deprecated compatibility
> shim) but **silently fails to decode** — buttons do nothing. In the Library
> Manager, pick a 3.x version (e.g. 3.9.0).

**Accessory box:**
- **FastLED**

`SoftwareSerial` and `Wire` ship with the Arduino core.

## Configuration

The main box needs none. In [`accessory/accessory.ino`](accessory/accessory.ino), adjust these to your build:

```cpp
#define NUM_FRONT 55            // LEDs of the front strip
#define NUM_REAR 60             // LEDs of the rear strip (1 m slot)
#define HAS_WATER_SENSOR 1      // 0 only if there is no float switch
const uint8_t fanSpeed = 180;   // 0 to 255
```

The lamp choreography is timed to the audio, so the small settle delays around the front-strip
commands stay even when the accessory box isn't there.

## Build & flash

1. Install the dependencies above.
2. **Main box:** open [`master/master.ino`](master/master.ino), select **Arduino Nano**, upload.
   Turn the 5 V supply on before plugging in the USB. If the upload fails, try the
   *ATmega328P (Old Bootloader)* processor option.
3. **Accessory box, if you have it:** the same with [`accessory/accessory.ino`](accessory/accessory.ino).

## Simulator

[`simulator/`](simulator) runs the compiled code of both Nanos in the browser, wired to each other: press the
remote, see the lamps, strips, vapor and lightsaber, and hear your own MP3s. Use it to try a change to a show
before flashing it:

```bash
python3 simulator/build.py --serve
```

## Controls

The IR remote maps each track to a routine (timed to the audio). (Button codes are for the bundled NEC remote;
if yours differs, read the HEX over Serial at 9600 and update the cases in `master.ino`.)

| Button | Action |
|--------|--------|
| **1** | **I Did – Original** |
| **2** | **I Did – Cumbia** |
| **3** | **I Did – Lofi** |
| **4** | **I Did – Metal**  |
| **5** | **For Whom The Bell Tolls** |
| **Power** | Toggle the always-on ambient scene. During a show, stop it |
| **Func/Stop** | Stop the show and the music at any time |

Pressing another track during a show jumps straight to it.

## Enclosure

3D-printable enclosure that holds everything together — the STL lives at
[`enclosure/enclosure.stl`](enclosure/enclosure.stl).

## Audio

The audio files live on the DY-SV5W's **microSD card**, numbered in track order:

- `0001 - I Did (Original).mp3`
- `0002 - I Did (Cumbia).mp3`
- `0003 - I Did (Lofi).mp3`
- `0004 - I Did (Metal).mp3`
- `0005 - For Whom The Bell Tolls.mp3` (Epic hallway scene from Rogue One)
- `0006 - KeepAlive.wav` — a low, looping keep-alive tone that plays whenever nothing else is,
  so the audio amp never sees silence and never auto-sleeps

They are **not** committed to this repo.

- ⬇️ [**Download tracks**](https://drive.google.com/drive/folders/14aJys-XmJGN54O0cnzooF6nU0tt411FF?usp=sharing)

## License

[MIT](LICENSE) © Tomas Ferrari
