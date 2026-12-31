#include <Wire.h>
#include "FastLED.h"
#include "FastLED_RGBW.h"

// ============================================================
//  ACCESSORY BOX (Arduino Nano, I2C slave)
//  ------------------------------------------------------------
//  Runs every effect that isn't lamps or audio:
//    - front strip (RGBW)
//    - "fire" module: ultrasonic discs + fan + rear strip in the
//      vapor slot + water level sensor
//    - lightsaber
//  The main box only sends it commands, so the long fades and
//  delays of a show never disturb these animations.
// ============================================================

// ---- Things to adjust to your build
#define NUM_FRONT 55              // LEDs of the front strip
#define NUM_REAR 60               // LEDs of the rear strip: 1 m slot, 60 per meter
#define HAS_WATER_SENSOR 1        // 0 only if there is no float switch
const uint8_t fanSpeed = 180;     // PLACEHOLDER: 0 to 255
const uint8_t rearBrightness = 255;
const uint16_t rearMaxMilliamps = 1000; // PLACEHOLDER: leaves room for the discs in their 3 A fuse

// ---- Pins
#define FRONT_PIN 6
#define REAR_PIN 7
const uint8_t waterPin = 2;  // float switch to GND: closed (LOW) = there is water
const uint8_t discsPin = 4;  // MOSFET
const uint8_t fanPin = 9;    // MOSFET, PWM
const uint8_t saberPin = 10; // MOSFET, PWM

// ---- Commands from the main box
const uint8_t slaveAddress = 0x23;
const uint16_t CMD_FRONT_FIRE = 0xAAAA;
const uint16_t CMD_FRONT_BLUE = 0xBBBB;
const uint16_t CMD_ALL_OFF = 0xCCCC;
const uint16_t CMD_FIRE_OFF = 0x1100; // fire module
const uint16_t CMD_FIRE_ON = 0x1101;
const uint16_t CMD_SABER_OFF = 0x2200;
const uint16_t CMD_SABER_ON = 0x2201;

// ---- Timings
const unsigned long frontFireMs = 16700;
const unsigned long frontBlueMs = 87000;
const unsigned long frameMs = 16;       // about 60 frames per second
const unsigned long fanKickMs = 300;    // full speed first, so the fan always starts
const uint8_t saberStepMs = 2;          // 255 steps: about half a second
// Safety net: if the "off" command never arrives (loose cable, main box
// reset), the discs still stop. The longest show needs 84 seconds.
const unsigned long fireMaxMs = 120000;
// The water moves, so the level has to hold for a while before it counts.
const unsigned long waterLowMs = 500;
const unsigned long waterBackMs = 3000;

enum FrontMode : uint8_t { FRONT_OFF, FRONT_FIRE, FRONT_BLUE };
FrontMode frontMode = FRONT_OFF;
unsigned long frontStartMs = 0;

bool fireOn = false;
unsigned long fireStartMs = 0;
bool waterOk = !HAS_WATER_SENSOR; // no vapor until the sensor confirms there is water
unsigned long waterChangeMs = 0;

uint8_t saberLevel = 0;
uint8_t saberTarget = 0;

CRGBW front[NUM_FRONT];
CRGB *frontRGB = (CRGB *)&front[0];
CRGB rear[NUM_REAR];

const TProgmemRGBPalette16 firePalette PROGMEM = {
    CRGB::DarkRed, CRGB::DarkRed, CRGB::DarkRed, CRGB::Maroon,
    CRGB::Maroon, CRGB::OrangeRed, CRGB::Maroon, CRGB::OrangeRed,
    CRGB::Maroon, CRGB::OrangeRed, CRGB::Red, CRGB::DarkRed,
    CRGB::Maroon, CRGB::Orange, CRGB::Red, CRGB::OrangeRed};
const uint8_t brightnessScale = 150; // how different neighbour LEDs are in brightness
const uint8_t indexScale = 100;      // and in color

// Commands arrive inside an interrupt, so they only get queued there.
const uint8_t queueSize = 8;
volatile uint16_t queue[queueSize];
volatile uint8_t queueHead = 0;
volatile uint8_t queueTail = 0;

void receiveEvent(int howMany)
{
    if (howMany == 2)
    {
        uint16_t command = (uint16_t)Wire.read() << 8;
        command |= Wire.read();
        uint8_t next = (queueHead + 1) % queueSize;
        if (next != queueTail)
        {
            queue[queueHead] = command;
            queueHead = next;
        }
    }
    while (Wire.available())
        Wire.read();
}

void setFire(bool on)
{
    fireOn = on;
    fireStartMs = millis();
}

void setFront(FrontMode mode)
{
    frontMode = mode;
    frontStartMs = millis();
}

void handleCommand(uint16_t command)
{
    Serial.print("Command: 0x");
    Serial.println(command, HEX);
    switch (command)
    {
    case CMD_FRONT_FIRE:
        setFront(FRONT_FIRE);
        break;
    case CMD_FRONT_BLUE:
        setFront(FRONT_BLUE);
        break;
    case CMD_FIRE_ON:
        setFire(true);
        break;
    case CMD_FIRE_OFF:
        setFire(false);
        break;
    case CMD_SABER_ON:
        saberTarget = 255;
        break;
    case CMD_SABER_OFF:
        saberTarget = 0;
        break;
    case CMD_ALL_OFF:
        setFront(FRONT_OFF);
        setFire(false);
        saberTarget = 0;
        break;
    }
}

// An unplugged sensor reads the same as an empty tank: no vapor.
void updateWater()
{
#if HAS_WATER_SENSOR
    bool reading = digitalRead(waterPin) == LOW;
    if (reading == waterOk)
    {
        waterChangeMs = millis();
        return;
    }
    if (millis() - waterChangeMs >= (reading ? waterBackMs : waterLowMs))
    {
        waterOk = reading;
        waterChangeMs = millis();
        Serial.println(waterOk ? "Water OK" : "No water: discs off");
    }
#endif
}

void updateFire()
{
    if (fireOn && millis() - fireStartMs >= fireMaxMs)
    {
        Serial.println("Fire module: time limit");
        fireOn = false;
    }
    bool vapor = fireOn && waterOk;
    digitalWrite(discsPin, vapor ? HIGH : LOW);
    if (!vapor)
        analogWrite(fanPin, 0);
    else
        analogWrite(fanPin, millis() - fireStartMs < fanKickMs ? 255 : fanSpeed);
}

void updateSaber()
{
    static unsigned long lastStepMs = 0;
    if (saberLevel == saberTarget)
    {
        lastStepMs = millis();
        return;
    }
    // Drawing the strips can take longer than a step, so catch up with the clock.
    unsigned long steps = (millis() - lastStepMs) / saberStepMs;
    if (steps == 0)
        return;
    lastStepMs = millis();
    if (saberLevel < saberTarget)
        saberLevel += min(steps, (unsigned long)(saberTarget - saberLevel));
    else
        saberLevel -= min(steps, (unsigned long)(saberLevel - saberTarget));
    analogWrite(saberPin, saberLevel);
}

CRGB flame(uint16_t position)
{
    uint8_t brightness = inoise8(position * brightnessScale, millis() / 5);
    uint8_t index = inoise8(position * indexScale, millis() / 10);
    return ColorFromPalette(firePalette, index, brightness);
}

// 60 LEDs at full white would take over 3 A and blow the fire module's fuse.
// Estimates about 20 mA per color and 1 mA per idle LED, and dims the strip to fit.
void limitRearCurrent()
{
    uint32_t sum = 0;
    for (uint8_t i = 0; i < NUM_REAR; i++)
        sum += rear[i].r + rear[i].g + rear[i].b;

    uint16_t colorMilliamps = sum * 20 / 255;
    uint16_t available = rearMaxMilliamps - NUM_REAR;
    if (colorMilliamps > available)
        nscale8(rear, NUM_REAR, (uint32_t)available * 255 / colorMilliamps);
}

void updateStrips()
{
    static unsigned long lastFrameMs = 0;
    if (millis() - lastFrameMs < frameMs)
        return;
    lastFrameMs = millis();

    unsigned long elapsed = millis() - frontStartMs;
    if ((frontMode == FRONT_FIRE && elapsed >= frontFireMs) ||
        (frontMode == FRONT_BLUE && elapsed >= frontBlueMs))
        frontMode = FRONT_OFF;

    for (uint8_t i = 0; i < NUM_FRONT; i++)
    {
        if (frontMode == FRONT_FIRE)
            front[i] = flame(i);
        else if (frontMode == FRONT_BLUE)
            front[i] = CRGB(CRGB::Blue);
        else
            front[i] = CRGB(CRGB::Black);
    }

    // The rear strip lights the vapor, so it goes with the fire module.
    for (uint8_t i = 0; i < NUM_REAR; i++)
    {
        rear[i] = fireOn ? flame(1000 + i) : CRGB(CRGB::Black);
        rear[i].nscale8(rearBrightness);
    }
    limitRearCurrent();

    // Nothing to redraw while everything stays off.
    static bool wasDark = false;
    bool dark = frontMode == FRONT_OFF && !fireOn;
    if (!(dark && wasDark))
        FastLED.show();
    wasDark = dark;
}

void setup()
{
    pinMode(discsPin, OUTPUT);
    pinMode(fanPin, OUTPUT);
    pinMode(saberPin, OUTPUT);
    pinMode(waterPin, INPUT_PULLUP);

    Serial.begin(9600);

    // The RGBW strip is sent as if it were a longer RGB one.
    FastLED.addLeds<WS2812B, FRONT_PIN, RGB>(frontRGB, getRGBWsize(NUM_FRONT));
    FastLED.addLeds<WS2812B, REAR_PIN, GRB>(rear, NUM_REAR);
    FastLED.clear(true);

    Wire.begin(slaveAddress);
    Wire.onReceive(receiveEvent);
    Serial.println("Accessory box ready");
}

void loop()
{
    while (queueTail != queueHead)
    {
        uint16_t command = queue[queueTail];
        queueTail = (queueTail + 1) % queueSize;
        handleCommand(command);
    }
    updateWater();
    updateFire();
    updateSaber();
    updateStrips();
}
