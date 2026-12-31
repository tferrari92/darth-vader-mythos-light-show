#include <Arduino.h>
#include "SoftwareSerial.h"
#include "Wire.h"
#include <MultiRGBWLeds.h>
#include "DYPlayerArduino.h"
#include "IRremote.h"
#include <setjmp.h>

// ============================================================
//  FEATURE FLAGS
//  ------------------------------------------------------------
//  The basic build is 4 RGBW lamps + audio, which works with
//  every flag below set to 0. Turn on the extra hardware you
//  actually wired up by setting its flag to 1.
//
//  You can either edit the defaults here, OR override them at
//  build time without touching this file (the closest thing to
//  an "env var" on Arduino), e.g. with arduino-cli:
//    --build-property "build.extra_flags=-DENABLE_SMOKE=1"
//  or in platformio.ini:
//    build_flags = -DENABLE_SMOKE=1
// ============================================================
#ifndef ENABLE_FRONT_STRIP
#define ENABLE_FRONT_STRIP 0 // ATtiny85 NeoPixel front strip (I2C slave)
#endif
#ifndef ENABLE_SMOKE
#define ENABLE_SMOKE 0 // Humidifier + fan
#endif
#ifndef ENABLE_LIGHTSABER
#define ENABLE_LIGHTSABER 0 // Lightsaber
#endif

// RGBW lamps -- the MultiRGBWLeds library owns the PCA9685 (default 0x40).
MultiRGBWLeds leds;

// MP3 Player -- always required for audio
// Only TX is wired. Pin 3 is the RX that SoftwareSerial insists on: leave it empty.
SoftwareSerial mySerial(3, 11); // RX (unused), TX (MP3 Player RXD, through 1k/2k)
const int busyPin = 4;          // MP3 Player BUSY
const int busyPlaying = LOW;    // BUSY level while a track is playing
const int volume = 25;          // Volume level
DY::Player player(&mySerial);

// IR Receiver -- always required
// Not pin 13: on the Nano its on-board LED loads the pin and garbles the signal.
const int receiver = 2;           // Signal pin of the IR receiver
IRrecv irrecv(receiver);          // Create instance of 'irrecv'
bool ambientOn = false;               // Power button toggles the static ambient scene
unsigned long lastPressMs = 0;        // millis() of the last accepted IR press
const unsigned long debounceMs = 500; // ignore repeat presses within this window

// Audio amp keep-alive: a low, looping tone (track 6 on the SD) plays whenever
// nothing else is, so the amp never sees silence and never auto-sleeps.
const int keepAliveTrack = 6;
unsigned long lastKeepAliveMs = 0;
const unsigned long keepAliveCheckMs = 1000; // how often to re-check play state

// ATtiny I2C Slave Address (front strip)
#define slaveAddress 0x23

// Humidifier (MOSFET module) -- smoke
const int humidifierPin = 7;

// Fan (L9110) -- smoke. This pin goes to INB; INA is wired to GND.
const int fanPin = 9;
const int fanSpeed = 120; // 0 to 255

// Lightsaber (MOSFET module). Needs a PWM pin that no timer steals: 5 or 6.
const int saberPin = 6;
const uint8_t saberStepMs = 2; // 255 steps, so about half a second to ignite
uint8_t saberLevel = 0;
uint8_t saberTarget = 0;

// ------------------------------------------------------------
//  Interruptible shows
//  The shows are long chains of delays and fades. delay() (and the
//  lamp library's crossFade) call yield() while they wait, so that is
//  where the remote gets read. When a button is pressed, longjmp()
//  leaves the show right there and goes back to runShow().
// ------------------------------------------------------------
typedef void (*ShowFunction)();
jmp_buf showExit;
bool showRunning = false;
uint32_t pendingButton = 0; // button that interrupted a show

const uint32_t BTN_POWER = 0xBA45FF00;
const uint32_t BTN_STOP = 0xB847FF00; // FUNC/STOP
const uint32_t BTN_1 = 0xF30CFF00;
const uint32_t BTN_2 = 0xE718FF00;
const uint32_t BTN_3 = 0xA15EFF00;
const uint32_t BTN_4 = 0xF708FF00;
const uint32_t BTN_5 = 0xE31CFF00;

// Returns the button just pressed, or 0.
uint32_t readButton()
{
    if (!irrecv.decode())
        return 0;

    unsigned long now = millis();
    uint32_t code = irrecv.decodedIRData.decodedRawData;
    bool isRepeat = irrecv.decodedIRData.flags & IRDATA_FLAGS_IS_REPEAT;
    irrecv.resume(); // Receive the next value

    // Guardrail: ignore NEC repeat frames (button held) and any press within
    // the debounce window. Stops one physical press being read twice, which
    // made the Power toggle flicker on/off.
    if (isRepeat || code == 0 || (now - lastPressMs) < debounceMs)
        return 0;
    lastPressMs = now;

    Serial.print("Button HEX: 0x");
    Serial.println(code, HEX);
    return code;
}

bool isMappedButton(uint32_t code)
{
    return code == BTN_POWER || code == BTN_STOP || code == BTN_1 || code == BTN_2 ||
           code == BTN_3 || code == BTN_4 || code == BTN_5;
}

// Moves the saber one step towards its target. Never blocks.
void saberTick()
{
#if ENABLE_LIGHTSABER
    static unsigned long lastStepMs = 0;
    if (saberLevel == saberTarget || millis() - lastStepMs < saberStepMs)
        return;
    lastStepMs = millis();
    saberLevel += (saberLevel < saberTarget) ? 1 : -1;
    analogWrite(saberPin, saberLevel);
#endif
}

// Called by the Arduino core over and over while delay() waits.
void yield()
{
    saberTick();
    if (!showRunning)
        return;
    uint32_t button = readButton();
    if (isMappedButton(button))
    {
        pendingButton = button;
        longjmp(showExit, 1);
    }
}

// ------------------------------------------------------------
//  Optional-hardware wrappers
//  These no-op when their feature is disabled, so the show
//  functions below stay readable and the #if guards live here.
// ------------------------------------------------------------

// Write a command to the ATtiny front-strip slave. If the strip isn't plugged in
// nobody answers, and the show just goes on without it.
void frontStripWrite(uint16_t command)
{
#if ENABLE_FRONT_STRIP
    Wire.beginTransmission(slaveAddress);
    Wire.write(highByte(command));
    Wire.write(lowByte(command));
    if (Wire.endTransmission() == 0)
        Serial.print("Sent command: 0x");
    else
        Serial.print("Front strip not answering. Command: 0x");
    Serial.println(command, HEX);
#else
    (void)command;
#endif
}

// The original protocol included a 500ms settle delay that the
// show timings are tuned around -- we keep it even when the strip
// is disabled so the lamp choreography stays in sync with the audio.
void frontStripSend(uint16_t command)
{
    frontStripWrite(command);
    delay(500);
}

// Smoke = humidifier + fan, switched on/off together.
void smokeOn()
{
#if ENABLE_SMOKE
    analogWrite(fanPin, fanSpeed);
    digitalWrite(humidifierPin, HIGH);
#endif
}

void smokeOff()
{
#if ENABLE_SMOKE
    digitalWrite(humidifierPin, LOW);
    digitalWrite(fanPin, LOW);
#endif
}

// The saber fades in and out by itself, see saberTick().
void saberOn()
{
    saberTarget = 255;
}

void saberOff()
{
    saberTarget = 0;
}

// ------------------------------------------------------------
//  Ambient scene
//  The calm resting state the rig falls back to. The Power button
//  snaps to it; finished shows fade up into it.
// ------------------------------------------------------------

// Snap straight to the ambient scene (used by the Power toggle).
void setAmbient()
{
    leds.set(
        LampPosition::FrontLeft, LampColor::White, 1,
        LampPosition::BackLeft, LampColor::Orange, 5,
        LampPosition::FrontRight, LampColor::White, 10,
        LampPosition::BackRight, LampColor::Red, 2);
    ambientOn = true;
}

// Fade up into the ambient scene from dark over durationMs.
void fadeToAmbient(uint16_t durationMs)
{
    leds.resetAllPositions(); // known starting point (off) so the fade is clean
    leds.crossFade(
        LampPosition::FrontLeft, LampColor::White, 0, LampColor::White, 1,
        LampPosition::BackLeft, LampColor::Orange, 0, LampColor::Orange, 5,
        LampPosition::FrontRight, LampColor::White, 0, LampColor::White, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 2,
        durationMs);
    ambientOn = true;
}

// Called when a light show finishes: hold for a couple of seconds,
// then gently drift back into the ambient scene.
void returnToAmbient()
{
    leds.resetAllPositions(); // clear whatever the show left lit
    delay(500);              // a couple of seconds of darkness after the show
    fadeToAmbient(3000);      // gentle fade-in
}

void setup()
{
    // Terminal
    Serial.begin(9600);

    // MP3 Player
    player.begin();
    mySerial.stopListening(); // nothing is wired to RX
    player.setVolume(volume);

    pinMode(busyPin, INPUT);

    // IR Receiver
    irrecv.enableIRIn(); // Start the receiver

    // RGBW lamps. begin() creates/configures the PCA9685 and calls Wire.begin().
    // Each lamp is four PCA9685 channels (0-15) in {R, G, B, W} order.
    const uint8_t backLeft[4] = {4, 5, 6, 7};
    const uint8_t frontLeft[4] = {0, 1, 2, 3};
    const uint8_t frontRight[4] = {12, 13, 14, 15};
    const uint8_t backRight[4] = {8, 9, 10, 11};
    leds.begin(backLeft, frontLeft, frontRight, backRight);
    Wire.setWireTimeout(3000, true); // never hang if a cable comes loose

#if ENABLE_SMOKE
    pinMode(humidifierPin, OUTPUT);
    pinMode(fanPin, OUTPUT);
#endif

#if ENABLE_LIGHTSABER
    pinMode(saberPin, OUTPUT);
#endif

    // Power-on default: rig rests in the ambient scene.
    returnToAmbient(); 
    setAmbient();
}

// Runs a show from start to finish, or until a button is pressed.
void runShow(uint8_t track, ShowFunction show)
{
    if (setjmp(showExit) == 0)
    {
        showRunning = true;
        player.playSpecified(track);
        show();
        returnToAmbient();
        showRunning = false;
    }
    else
    {
        // A button was pressed: yield() jumped back here.
        showRunning = false;
        stopEverything();
    }
}

void stopEverything()
{
    Serial.println("Stop");
    player.stop();
    smokeOff();
    saberOff();
    frontStripWrite(0xCCCC);
    leds.resetAllPositions();
}

void loop()
{
    saberTick();

    // Keep the audio amp awake. If nothing is playing, (re)start the looping
    // keep-alive tone. Throttled so we don't spam the player over serial.
    unsigned long tNow = millis();
    if (pendingButton == 0 && tNow - lastKeepAliveMs >= keepAliveCheckMs)
    {
        lastKeepAliveMs = tNow;
        if (digitalRead(busyPin) != busyPlaying)
        {
            player.playSpecified(keepAliveTrack);
        }
    }

    // OTHER BUTTON HEX CODES:
    // VOL+               0xB946FF00
    // |<< (Rewind)       0xBB44FF00
    // >|| (Play/Pause)   0xBF40FF00
    // >>| (Fast Forward) 0xBC43FF00
    // Arrow Down         0xF807FF00
    // VOL-               0xEA15FF00
    // Arrow Up           0xF609FF00
    // 0                  0xE916FF00
    // EQ                 0xE619FF00
    // ST/REPT            0xF20DFF00
    // 6                  0xA55AFF00
    // 7                  0xBD42FF00
    // 8                  0xAD52FF00
    // 9                  0xB54AFF00

    bool interrupted = pendingButton != 0;
    uint32_t button = interrupted ? pendingButton : readButton();
    pendingButton = 0;

    switch (button)
    {
    case BTN_POWER: // toggle static ambient scene (no audio, no animation)
        ambientOn = interrupted || !ambientOn; // during a show: stop it and rest
        if (ambientOn)
        {
            Serial.println("Ambient ON");
            setAmbient();
        }
        else
        {
            Serial.println("Ambient OFF");
            leds.resetAllPositions();
        }
        break;

    case BTN_STOP: // stop show and music, back to the ambient scene
        if (!interrupted)
            stopEverything();
        setAmbient();
        break;

    case BTN_1:
        Serial.println("Playing: 'I Did - Original'");
        runShow(1, iDidOriginal);
        break;

    case BTN_2:
        Serial.println("Playing: 'I Did - Cumbia'");
        runShow(2, iDidCumbia);
        break;

    case BTN_3:
        Serial.println("Playing: 'I Did - Lofi'");
        runShow(3, iDidLofi);
        break;

    case BTN_4:
        Serial.println("Playing: 'I Did - Metal'");
        runShow(4, iDidMetal);
        break;

    case BTN_5:
        Serial.println("Playing: 'For Whom The Bell Tolls'");
        runShow(5, forWhomTheBellTolls);
        break;
    }
}

void iDidOriginal()
{
    iDidIntro();

    smokeOn();
    saberOn();

    leds.set(
        LampPosition::BackLeft, LampColor::Orange, 10,
        LampPosition::FrontLeft, LampColor::Red, 3,
        LampPosition::FrontRight, LampColor::White, 6,
        LampPosition::BackRight, LampColor::Red, 10);

    frontStripSend(0xAAAA); // Has a 500ms delay (kept for audio sync)... + 0.5 = 17.5

    delay(1800); // + 1.8 = 19.3

    leds.crossFade(
        LampPosition::BackLeft, LampColor::Orange, 10, LampColor::Orange, 3,
        LampPosition::FrontLeft, LampColor::Red, 3, LampColor::Red, 1,
        LampPosition::FrontRight, LampColor::White, 6, LampColor::White, 1,
        LampPosition::BackRight, LampColor::Red, 10, LampColor::Red, 3,
        5500);

    leds.set(
        LampPosition::BackLeft, LampColor::Orange, 10,
        LampPosition::FrontLeft, LampColor::Red, 3,
        LampPosition::FrontRight, LampColor::White, 6,
        LampPosition::BackRight, LampColor::Red, 10);

    delay(5900); // + 5.9 = 30.7

    leds.crossFade(
        LampPosition::BackLeft, LampColor::Orange, 10, LampColor::Orange, 0,
        LampPosition::FrontLeft, LampColor::Red, 3, LampColor::Red, 0,
        LampPosition::FrontRight, LampColor::White, 6, LampColor::White, 0,
        LampPosition::BackRight, LampColor::Red, 10, LampColor::Red, 0,
        3000);

    smokeOff();
    saberOff();

    delay(3000);
}

void iDidCumbia()
{
    iDidIntro();

    smokeOn();
    saberOn();

    // La primera vuelta de sideToSide la hacemos manual apra poder meter el frontStripSend en el medio

    ////////////////////////////////////////////////////////////////////////
    // Arranca la cumbia bebeeeeee
    leds.set(
        LampPosition::BackLeft, LampColor::Green, 10,
        LampPosition::FrontLeft, LampColor::Green, 10,
        LampPosition::FrontRight, LampColor::Indigo, 10,
        LampPosition::BackRight, LampColor::Indigo, 10);

    frontStripSend(0xBBBB); // Has a 500ms delay (kept for audio sync)

    delay(164);

    leds.set(
        LampPosition::BackLeft, LampColor::Indigo, 10,
        LampPosition::FrontLeft, LampColor::Indigo, 10,
        LampPosition::FrontRight, LampColor::Green, 10,
        LampPosition::BackRight, LampColor::Green, 10);

    delay(664);

    leds.sideToSide(Axis::LeftRight, LampColor::Green, LampColor::Indigo, 664, 3); // axis, color1, color2, halfPeriodMs, cycles
    leds.sideToSide(Axis::LeftRight, LampColor::Sky, LampColor::Pink, 664, 4);    // axis, color1, color2, halfPeriodMs, cycles

    cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa();
    cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa();
    cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa();

    paaPaaPaaPaaPaPaaPaaPaPaaPeePeePeePeePePeePeePePee();

    cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa();
    cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa();

    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 10, LampColor::Red, 0,
        LampPosition::FrontLeft, LampColor::Red, 10, LampColor::Red, 0,
        LampPosition::FrontRight, LampColor::Red, 10, LampColor::Red, 0,
        LampPosition::BackRight, LampColor::Red, 10, LampColor::Red, 0,
        8000);

    smokeOff();
    saberOff();
}

void iDidLofi()
{
    iDidIntro();

    leds.set(
        LampPosition::BackLeft, LampColor::Indigo, 10,
        LampPosition::FrontLeft, LampColor::Indigo, 10,
        LampPosition::FrontRight, LampColor::Magenta, 10,
        LampPosition::BackRight, LampColor::Magenta, 10);

    frontStripSend(0xBBBB); // Has a 500ms delay (kept for audio sync)... + 0.5 = 17.5
}

void iDidMetal()
{
    iDidIntro();

    leds.set(
        LampPosition::BackLeft, LampColor::Orange, 10,
        LampPosition::FrontLeft, LampColor::Orange, 10,
        LampPosition::FrontRight, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 10);

    frontStripSend(0xAAAA); // Has a 500ms delay (kept for audio sync)... + 0.5 = 17.5
}

void forWhomTheBellTolls()
{
    delay(23300);
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        100);
}

void iDidIntro()
{
    leds.resetAllPositions();
    delay(1200); // + 1.2

    //////////////////////////////////////////
    // Up to here we MUST sum 1.2 seconds!!!
    leds.crossFade(
        LampPosition::FrontLeft, LampColor::Sky, 0, LampColor::Sky, 10,
        LampPosition::FrontRight, LampColor::White, 0, LampColor::White, 10,
        8000);

    leds.crossFade(
        LampPosition::FrontLeft, LampColor::Sky, 10, LampColor::Sky, 0,
        LampPosition::FrontRight, LampColor::White, 10, LampColor::White, 0,
        4500);

    //////////////////////////////////////////
    // Up to here we MUST sum 13.7 seconds!!!
    delay(3300); // + 3.3 = 17
}

void paaPaaPaaPaaPaPaaPaaPaPaaPeePeePeePeePePeePeePePee()
{
    leds.sideToSide(Axis::LeftRight, LampColor::Green, LampColor::Indigo, 664, 4); // axis, color1, color2, halfPeriodMs, cycles
    leds.sideToSide(Axis::LeftRight, LampColor::Sky, LampColor::Pink, 664, 4);    // axis, color1, color2, halfPeriodMs, cycles
}

void cuaaCuCuCuaaCuCuCuararaCuCuaaCuCuCuararaCuCuaaCuCuCuaaCuuCuCuaa()
{

    // cuaaa1
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        400);

    delay(270);

    leds.resetAllPositions();

    // cucu2.1
    leds.flash(
        LampPosition::BackLeft, LampColor::Orange, 10,
        LampPosition::BackRight, LampColor::Orange, 10,
        200, 100);
        
        // cucu2.2
        leds.flash(
        LampPosition::FrontRight, LampColor::Yellow, 10,
        LampPosition::FrontLeft, LampColor::Yellow, 10,
        200, 100);

    // cuaaa3
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        400);

    delay(270);

    leds.resetAllPositions();

    // cucu4.1
    leds.flash(
        LampPosition::FrontRight, LampColor::Yellow, 10,
        LampPosition::BackRight, LampColor::Yellow, 10,
        200, 100);

    // cucu4.2
    leds.flash(
        LampPosition::BackLeft, LampColor::Yellow, 10,
        LampPosition::FrontLeft, LampColor::Yellow, 10,
        200, 100);

    // cuarara5
    leds.spin(LampColor::Aqua, Direction::Clockwise, 90, 2); // color, direction, stepMs, rotations
    leds.resetAllPositions();

    delay(200);

    // cucuaa6.1
    leds.flash(
        LampPosition::FrontRight, LampColor::Yellow, 10,
        LampPosition::BackRight, LampColor::Yellow, 10,
        200, 100);

    // cucuaa6.2
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        400);

    delay(350);

    leds.resetAllPositions();

    // cucu7.1
    leds.flash(
        LampPosition::FrontRight, LampColor::Yellow, 10,
        LampPosition::BackRight, LampColor::Yellow, 10,
        200, 100);

    // cucu7.2
    leds.flash(
        LampPosition::BackLeft, LampColor::Yellow, 10,
        LampPosition::FrontLeft, LampColor::Yellow, 10,
        200, 100);

    // cuarara8
    leds.spin(LampColor::Orange, Direction::Anticlockwise, 90, 2); // color, direction, stepMs, rotations
    leds.resetAllPositions();

    delay(200);

    // cucuaa9.1
    leds.flash(
        LampPosition::FrontRight, LampColor::Yellow, 10,
        LampPosition::BackRight, LampColor::Yellow, 10,
        200, 100);

    // cucuaa9.2
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        400);

    delay(300);

    leds.resetAllPositions();

    // cuuucu10.1
    leds.set(
        LampPosition::BackRight, LampColor::Yellow, 10,
        LampPosition::BackLeft, LampColor::Yellow, 10);
    delay(300);

    // cuuucu10.2
    leds.set(
        LampPosition::FrontLeft, LampColor::Yellow, 10,
        LampPosition::FrontRight, LampColor::Yellow, 10);
    delay(300);

    // cuaaa11
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        400);

    delay(300);

    leds.resetAllPositions();

    // cuuucu12.1
    leds.set(
        LampPosition::BackRight, LampColor::Yellow, 10,
        LampPosition::BackLeft, LampColor::Yellow, 10);
    delay(400);

    // cuuucu12.2
    leds.set(
        LampPosition::FrontLeft, LampColor::Yellow, 10,
        LampPosition::FrontRight, LampColor::Yellow, 10);
    delay(300);

    // cuaaaaaa13
    leds.crossFade(
        LampPosition::BackLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontLeft, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::FrontRight, LampColor::Red, 0, LampColor::Red, 10,
        LampPosition::BackRight, LampColor::Red, 0, LampColor::Red, 10,
        500);

    delay(800);
}
