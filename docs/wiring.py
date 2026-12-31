"""Generates the illustrated "which wire goes where" diagrams:
  docs/wiring-main.png        main box (lamps, audio, remote)
  docs/wiring-accessory.png   accessory box (strips, fire module, lightsaber)

Usage: python3 docs/wiring.py
Needs Google Chrome to turn the SVG into a PNG. Elsewhere: CHROME=/path/to/chrome
(as root, e.g. in a container, also set CHROME_FLAGS=--no-sandbox)

2600 wide canvas. Each component is a "# ---- Name" block with its coordinates.
If you move a component, move the ends of its wires too.
  wire(color, (x, y), ...)  wire through those points   r5(y, ...)  wire from the +5V rail
  dot(x, y, color)          joint between wires         rg(y, ...)  wire from the GND rail
  pin / tag / rect / circ / t   pin, label, rectangle, circle, text
PSU (dark red) is +5V before the fuses, RED after them; V45 is the lamps' ~4.6 V.
Pins must match master/master.ino and accessory/accessory.ino.
"""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

DOCS = Path(__file__).parent
MAC = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
CHROME = os.environ.get('CHROME', MAC if os.path.exists(MAC) else 'google-chrome')
W = 2600

o = []; a = o.append
RED, BLK, V45, PSU = '#e02020', '#111', '#f08a00', '#7d1128'
SDA, SCL = '#1c7ed6', '#d6a400'
IR, MP3, STR, FAN, HUM, SAB = '#8a3ffc', '#0b9aa8', '#12a150', '#a0522d', '#5c7cfa', '#e64980'
REA = '#f76707'
GRY = '#555'


def t(x, y, s, sz=17, w=400, f='#222', an='start'):
    a(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" fill="{f}" text-anchor="{an}">{s}</text>')
def rect(x, y, w, h, f, s='#222', sw=2, r=6, ex=''):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}" {ex}/>')
def circ(x, y, r, f, s='#222', sw=2):
    a(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>')
def wire(c, *p, w=7, bg='#fdfdfb'):
    q = ' '.join(f'{x},{y}' for x, y in p)
    a(f'<polyline points="{q}" fill="none" stroke="{bg}" stroke-width="{w+8}" stroke-linejoin="round"/>')
    if c == '#fff':
        a(f'<polyline points="{q}" fill="none" stroke="#777" stroke-width="{w+2}" stroke-linejoin="round" stroke-linecap="round"/>')
    a(f'<polyline points="{q}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
def dot(x, y, c): circ(x, y, 9, c, '#fff', 2.5)
def pin(x, y, c='#d9b44a', r=11): circ(x, y, r, c, '#fff' if c == BLK else '#333', 1.5)
def fuse(x, y, s, bg='#fdfdfb', dy=-28):
    a(f'<rect x="{x-32}" y="{y-13}" width="64" height="26" fill="{bg}"/>')
    rect(x-30, y-11, 60, 22, '#eef6fb', '#555', 2, 4); a(f'<path d="M{x-18},{y} q9,-9 18,0 t18,0" fill="none" stroke="#777" stroke-width="2.5"/>')
    for d in (-30, 18): rect(x+d, y-12, 12, 24, '#c9ccd1', '#555', 2, 2)
    tag(x, y+dy, s, '#495057', 14+10*len(s))
def tag(x, y, s, c, w=None, f='#fff'):
    w = w or 16 + 9.4 * len(s); rect(x-w/2, y-14, w, 28, c, '#fff', 2, 8); t(x, y+5.5, s, 15, 700, f, 'middle')
def title(s):
    t(W/2, 62, s, 42, 800, an='middle')
    t(W/2, 100, 'Componentes vistos desde arriba. Las barras gruesas son donde se junta todo. Conectá con la fuente y el USB desenchufados.',
      21, 400, GRY, 'middle')
def rails(*r):
    for x, c, y0, y1, n, tx, w, f in r:
        a(f'<line x1="{x}" x2="{x}" y1="{y0}" y2="{y1}" stroke="{c}" stroke-width="16" stroke-linecap="round"/>'); tag(tx, y0-34, n, c, w, f)
def resistor(x, y, bands, label, c):
    rect(x-40, y-12, 80, 24, '#e8cfa0', '#8a6d3b', 2, 11)
    for dx, b in zip((-24, -10, 4, 24), bands): a(f'<rect x="{x+dx}" y="{y-12}" width="6" height="24" fill="{b}"/>')
    tag(x, y-33, label, c, 74)
def legend(x, y, rows):
    rect(x, y, 385, 158+34*len(rows), '#fff', '#bbb', 2, 12); t(x+24, y+38, 'Colores', 24, 800)
    for i, (c, n) in enumerate(rows):
        yy = y+74+i*34; a(f'<line x1="{x+28}" x2="{x+78}" y1="{yy}" y2="{yy}" stroke="{c}" stroke-width="8" stroke-linecap="round"/>'); t(x+96, yy+6, n, 18)
    yy = y+80+34*len(rows); dot(x+53, yy, BLK); t(x+96, yy+6, 'Con puntito: unidos', 18); yy += 42
    a(f'<path d="M{x+28},{yy} h50" stroke="{RED}" stroke-width="7"/><path d="M{x+53},{yy-20} v40" stroke="#fff" stroke-width="15"/><path d="M{x+53},{yy-20} v40" stroke="{SDA}" stroke-width="7"/>')
    t(x+96, yy+6, 'Sin puntito: solo se cruzan', 18)
def notes(x, y, w, rows):
    rect(x, y, w, 64+31*len(rows), '#fff', '#bbb', 2, 12); t(x+24, y+38, 'Para tener en cuenta', 23, 800)
    for i, n in enumerate(rows): t(x+24, y+72+i*31, n, 17)
def svg(h):
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
         f'font-family="Helvetica,Arial,sans-serif"><rect width="{W}" height="{h}" fill="#fdfdfb"/>\n' + '\n'.join(o) + '\n</svg>\n')
    o.clear()
    return s
def nano(use, name):
    """Nano seen from above, USB up. use = {pin: color}, GNDl is the left GND."""
    rect(642, 262, 76, 76, '#c9ccd1', GRY, 2, 4); t(680, 296, 'USB', 17, 700, an='middle')
    rect(560, 322, 240, 540, '#1565b8', '#0b3c70', 3, 10)
    rect(646, 480, 68, 74, '#1d1d1f', '#000', 2, 4); t(680, 523, 'Nano', 20, 700, '#fff', 'middle')
    L = ['D13', '3V3', 'REF', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', '5V', 'RST', 'GND', 'VIN']
    D = ['D12', 'D11', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'GND', 'RST', 'RX0', 'TX1']
    for i in range(15):
        y = 380 + 32*i
        for n, x, tx, an, k in ((L[i], 578, 596, 'start', L[i] + ('l' if L[i] == 'GND' else '')), (D[i], 782, 764, 'end', D[i])):
            c = use.get(k); pin(x, y, c or '#d9b44a', 11 if c else 7)
            t(tx, y+6, n, 18 if c else 13, 800 if c else 400, '#fff' if c else '#a9c9ee', an)
    t(680, 896, name, 23, 800, an='middle'); t(680, 920, 'El USB es para programarlo,', 16, 400, GRY, 'middle')
    t(680, 941, 'con la fuente ya prendida.', 16, 400, GRY, 'middle')
def supply(x, y):
    rect(x, y, 122, 84, '#2b2b2e', '#000', 2, 10); circ(x+32, y+42, 21, BLK, '#888', 3); circ(x+32, y+42, 6, '#d9b44a')
    rect(x+118, y-2, 98, 88, '#2e9e57', '#14532d', 2, 5)
    for yy, n in ((y+20, '+'), (y+60, '−')): circ(x+194, yy, 13, '#d5d8dc', GRY); t(x+144, yy+9, n, 27, 800, '#fff', 'middle')

# ============================================================ MAIN BOX
title('Vader, caja principal: qué cable va dónde')
RX5, RXG, RX45 = 1090, 1145, 2090
rails((RX5, RED, 200, 1800, '+5V', 1072, 64, '#fff'), (RXG, BLK, 200, 1840, 'GND', 1154, 64, '#fff'), (RX45, V45, 200, 905, '+4,6V', RX45, 78, '#111'))
def r5(y, *p): wire(RED, (RX5, y), *p); dot(RX5, y, RED)
def rg(y, *p): wire(BLK, (RXG, y), *p); dot(RXG, y, BLK)

# ---- power: Nano, IR, MP3 (left side)
r5(1015, (525, 1015), (525, 732), (578, 732)); rg(1050, (495, 1050), (495, 796), (578, 796))
r5(1145, (400, 1145)); rg(1180, (400, 1180))
rg(1500, (440, 1500)); r5(1540, (440, 1540))
# ---- signals to the left side
wire(IR, (782, 700), (840, 700), (840, 1110), (400, 1110))
wire(MP3, (782, 412), (866, 412), (866, 1420), (440, 1420))
wire(MP3, (782, 636), (814, 636), (814, 1380), (440, 1380))
# ---- I2C
wire(SCL, (578, 636), (500, 636), (500, 180), (876, 180), (876, 350), (1300, 350))
wire(SDA, (578, 604), (525, 604), (525, 208), (850, 208), (850, 382), (1300, 382))
wire(SDA, (1000, 382), (1000, 1210), (1310, 1210)); dot(1000, 382, SDA)
wire(SCL, (1030, 350), (1030, 1245), (1310, 1245)); dot(1030, 350, SCL)
nano({'A4': SDA, 'A5': SCL, '5V': RED, 'GNDl': BLK, 'D11': MP3, 'D4': MP3, 'D2': IR}, 'Arduino Nano')

# ---- IR receiver
t(120, 1062, 'Receptor IR', 23, 800)
rect(120, 1076, 296, 138, '#1a1a1c', '#000', 3, 6)
for y, c, n in ((1110, IR, 'S'), (1145, RED, '+'), (1180, BLK, '−')): pin(400, y, c); t(374, y+7, n, 21, 800, '#fff', 'end')
rect(270, 1105, 34, 80, '#c2c6cc', '#666', 2, 3); circ(235, 1145, 36, '#2d2830', '#666', 3)
a('<path d="M214,1126 L256,1164 M256,1126 L214,1164" stroke="#77707d" stroke-width="4"/>')
t(120, 1240, 'S es la señal. Si el pin del medio no tiene nombre, es el +.', 16, 400, GRY)

# ---- MP3 player
t(240, 1330, 'Reproductor MP3 DY-SV5W', 23, 800)
rect(240, 1345, 216, 228, '#1f4fb5', '#0f2c6b', 3, 8)
for y, c, n in ((1380, MP3, 'BUSY'), (1420, MP3, 'RXD/IO1'), (1500, BLK, 'GND'), (1540, RED, '+5V')):
    pin(440, y, c); t(418, y+6, n, 15, 800, '#fff', 'end')
rect(262, 1368, 58, 56, '#c9ccd1', GRY, 2, 3); t(291, 1392, 'micro', 13, 700, an='middle'); t(291, 1409, 'SD', 13, 700, an='middle')
rect(262, 1450, 62, 40, '#d43c3c', '#7a1010', 2, 3)
for i in range(3): rect(269+18*i, 1457, 12, 26, '#fff', '#7a1010', 1, 2); rect(271+18*i, 1459 if i == 2 else 1471, 8, 10, '#333', '#333', 1, 1)
t(293, 1508, '1  2  3', 13, 700, '#fff', 'middle')
rect(224, 1405, 26, 26, '#222', '#000', 2, 3)
wire(BLK, (224, 1418), (196, 1418), w=5)
rect(80, 1368, 116, 100, '#3a3a3d', '#000', 3, 12); circ(138, 1418, 34, '#1d1d1f', '#888', 3); circ(138, 1418, 10, '#666')
t(138, 1494, 'Parlante', 17, 800, an='middle'); t(138, 1515, 'cable auxiliar', 15, 400, GRY, 'middle')
rect(560, 1408, 80, 24, '#e8cfa0', '#8a6d3b', 2, 11)
for x, c in ((576, '#7a4a1e'), (590, '#111'), (604, RED), (624, '#d4a017')): a(f'<rect x="{x}" y="1408" width="6" height="24" fill="{c}"/>')
tag(720, 1420, '1 kΩ', MP3, 64)
wire(BLK, (510, 1420), (510, 1500)); dot(510, 1420, MP3); dot(510, 1500, BLK)
rect(498, 1436, 24, 48, '#e8cfa0', '#8a6d3b', 2, 9)
for y, c in ((1443, RED), (1452, '#111'), (1461, RED), (1473, '#d4a017')): a(f'<rect x="498" y="{y}" width="24" height="5" fill="{c}"/>')
tag(570, 1462, '2 kΩ', MP3, 64)
t(80, 1612, 'RXD al pin 11 y BUSY al pin 4. TXD queda sin cable.', 16, 700)
t(80, 1636, 'Llavecitas: la 3 en ON, la 1 y la 2 en OFF (modo serie).', 16, 400, GRY)
t(80, 1660, 'Las dos resistencias bajan la señal del Nano de 5 V a 3,3 V.', 16, 400, GRY)

# ---- 5V input
supply(120, 1780); t(120, 1756, 'Entrada de 5 V', 23, 800)
wire(PSU, (314, 1800), (640, 1800)); wire(RED, (640, 1800), (RX5, 1800)); dot(RX5, 1800, RED); rg(1840, (314, 1840)); fuse(640, 1800, '2 A')
t(120, 1892, 'Viene de la caja accesoria o directo de la fuente de 5 V, 10 A.', 16, 400, GRY)

# ---- PCA9685
t(1290, 200, 'PCA9685', 23, 800); t(1400, 200, '(16 canales)', 16, 400, GRY)
r5(414, (1300, 414)); rg(286, (1300, 286))
rect(1280, 215, 210, 735, '#20409a', '#0f2258', 3, 8)
rect(1345, 480, 60, 130, '#1d1d1f', '#000', 2, 4)
for y, c, n in ((286, BLK, 'GND'), (318, 0, 'OE'), (350, SCL, 'SCL'), (382, SDA, 'SDA'), (414, RED, 'VCC'), (446, 0, 'V+')):
    pin(1300, y, c or '#d9b44a', 11 if c else 7); t(1320, y+6, n, 17 if c else 13, 800 if c else 400, '#fff' if c else '#a9c9ee')
for i, n in enumerate(('OE y V+ de', 'este lado van', 'sin cable.')): t(1298, 680+20*i, n, 14, 400, '#cfe0ff')

# ---- lamps, each through its own board
COL = (('R', RED), ('G', '#12a150'), ('B', '#1c6fe0'), ('W', '#fff'))
LAMPS = ((0, 'Adelante izquierda'), (4, 'Atrás izquierda'), (8, 'Atrás derecha'), (12, 'Adelante derecha'))
wire(BLK, (1472, 930), (1600, 930), (1600, 354)); wire(V45, (1472, 905), (RX45, 905)); dot(RX45, 905, V45)
for y, c, n in ((905, V45, 'V+'), (930, BLK, 'GND')): pin(1472, y, c, 9); t(1456, y+5, n, 14, 800, '#fff', 'end')
for k, (ch, name) in enumerate(LAMPS):
    y0 = 250 + 168*k; yg = y0 + 104
    wire(BLK, (1600, yg), (1680, yg)); dot(1600, yg, BLK)
    for j, (n, c) in enumerate(COL):
        y = y0 + 26*j
        wire(c, (1472, y), (1680, y), w=6)
        pin(1472, y, c, 8); t(1456, y+5, str(ch+j), 14, 700, '#fff', 'end')
    rect(1655, y0-20, 180, 142, '#e4dfd0', '#8d8672', 3, 8)
    for j, (n, c) in enumerate(COL):
        y = y0 + 26*j
        wire(c, (1812, y), (2250, y), w=6); pin(1680, y, c, 8); pin(1812, y, c, 8)
        a(f'<path d="M1690,{y} H1802" stroke="#8d8672" stroke-width="3"/>')
        rect(1700, y-6, 20, 12, '#333', '#000', 1, 2); rect(1733, y-8, 26, 16, '#111', '#000', 1, 2); rect(1772, y-6, 20, 12, '#333', '#000', 1, 2)
        t(2232, y-6, n, 13, 800, '#333', 'middle')
    pin(1680, yg, BLK, 9); t(1698, yg+7, '−', 22, 800)
    wire(V45, (RX45, yg), (2250, yg), w=6); dot(RX45, yg, V45); t(2240, yg+22, 'amarillo (+)', 14, 700, '#b36200', 'end')
    rect(2244, y0-20, 30, 144, '#3a3a3d', '#000', 2, 5)
    cy = y0 + 52
    circ(2345, cy, 62, '#c9ccd1', GRY, 3); circ(2345, cy, 46, '#fffbe6', '#999', 2)
    for dx, dy, c in ((-16, -16, '#ff6b6b'), (16, -16, '#69db7c'), (-16, 16, '#4dabf7'), (16, 16, '#fff')): circ(2345+dx, cy+dy, 12, c, '#888', 1.5)
    a1, a2 = name.split(' '); t(2424, cy-10, a1, 20, 800); t(2424, cy+14, a2, 20, 800); t(2424, cy+38, f'canales {ch}–{ch+3}', 15, 400, GRY)
t(1745, 200, 'Plaquita de cada lámpara', 21, 800, an='middle')
t(2345, 200, '4 lámparas RGBW', 23, 800, an='middle')
t(1640, 940, 'Es la original de la lámpara (SK-001-A), sin su chip. Cada fila lleva una resistencia, un transistor y otra resistencia:', 16, 400, GRY)
t(1640, 962, 'la señal entra por la punta de la primera, del lado del transistor que no va a la lámpara.', 16, 400, GRY)

# ---- lamp supply: +5V through a Schottky diode
rect(1405, 947, 80, 34, '#2e9e57', '#14532d', 2, 4); circ(1425, 964, 11, '#d5d8dc', GRY); circ(1465, 964, 11, '#d5d8dc', GRY)
wire(RED, (RX5, 985), (1290, 985)); dot(RX5, 985, RED); wire(V45, (1290, 985), (1425, 985), (1425, 969)); rg(1050, (1465, 1050), (1465, 969))
rect(1255, 970, 72, 30, '#222', '#000', 2, 5); rect(1306, 970, 10, 30, '#d5d8dc', '#d5d8dc', 0, 0)
t(1290, 1030, 'Diodo 1N5822', 18, 800, an='middle')
t(1510, 1010, 'La raya clara del diodo va del lado del PCA9685. Baja los 5 V a unos 4,6 V para las lámparas.', 17)
t(1510, 1038, 'Va a la bornera verde. De los pines V+ del PCA9685 sale el + de las cuatro lámparas.', 17)
t(1510, 1066, 'Sin el diodo, las lámparas reciben 5 V y se calientan de más.', 17, 700, RED)

# ---- link to the accessory box
rect(1290, 1180, 130, 95, '#3a3a3d', '#000', 3, 8)
for y, c, n in ((1210, SDA, 'SDA'), (1245, SCL, 'SCL')): pin(1310, y, c); t(1332, y+6, n, 17, 800, '#fff')
t(1445, 1206, 'A la caja accesoria', 23, 800); t(1445, 1234, 'Opcional: sin ella funcionan igual las lámparas, la música y el control.', 17)
t(1445, 1260, 'Usá un cable corto, de menos de 50 cm.', 17, 400, GRY)

legend(80, 180, ((RED, '+5V'), (PSU, '+5V antes del fusible'), (BLK, 'GND'), (V45, '+4,6V (solo lámparas)'), (SDA, 'SDA (datos I²C) → A4'),
                 (SCL, 'SCL (reloj I²C) → A5'), (IR, 'Control remoto → 2'), (MP3, 'MP3 → 4 y 11')))
notes(1290, 1360, 1130, ('El fusible cuida los cables: con 10 A disponibles, uno fino se derrite en un corto.',
                         'Usá cable de 22 AWG o más grueso para los + y los GND, y de 18 AWG para el que trae los 5 V a la caja.',
                         'La corriente de esta caja y la de la accesoria salen siempre de la misma fuente.',
                         'Los 12 V y los 4,5 V de antes ya no se usan. No los enchufes acá.'))
MAIN = svg(1940)


# ============================================================ ACCESSORY BOX
title('Vader, caja accesoria: qué cable va dónde')
RXP, RXG = 1090, 1145
OUT = '#f1f5ea'
rect(1935, 150, 630, 1660, OUT, '#b9c7a2', 3, 18, 'stroke-dasharray="12 8"'); t(1960, 190, 'AFUERA DE LA CAJA', 22, 800, '#4d6b1f')
rails((RXP, PSU, 200, 1615, '+5V', 1072, 64, '#fff'), (RXG, BLK, 200, 1592, 'GND', 1154, 64, '#fff'))
def ps(y, *p): wire(PSU, (RXP, y), *p); dot(RXP, y, PSU)
def rg(y, *p): wire(BLK, (RXG, y), *p); dot(RXG, y, BLK)
def dash(*p):
    """A negative that a MOSFET switches: not GND."""
    wire(BLK, *p); a('<polyline points="' + ' '.join(f'{x},{y}' for x, y in p) + '" fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="9 9"/>')
def branch(y, amps, *p, dy=-28):
    """+5V rail, fuse, and the rest of the wire already protected."""
    ps(y, (1250, y)); wire(RED, (1250, y), *p); fuse(1250, y, amps, dy=dy)
def mosfet(y, c, name):
    rect(1400, y, 330, 130, '#1f4fb5', '#0f2c6b', 3, 6)
    pin(1420, y+40, c); pin(1420, y+85, BLK); t(1440, y+46, 'TRIG', 15, 800, '#fff'); t(1440, y+91, 'GND', 15, 800, '#fff')
    for x in (1505, 1555): rect(x, y+36, 40, 56, '#1d1d1f', '#000', 2, 4)
    for y0, ny, sy, ns in ((y+2, y+46, y+20, ('OUT−', 'OUT+')), (y+76, y+90, y+110, ('VIN−', 'VIN+'))):
        rect(1608, y0, 114, 52, '#2f86d8', '#0f2c6b', 2, 4)
        for x, n in zip((1640, 1690), ns): circ(x, sy, 13, '#d5d8dc', GRY); t(x, ny, n, 12.5, 800, '#fff', 'middle')
    t(1410, y-14, name, 21, 800)
def mosfet_wires(y, ysup):
    rg(y+85, (1420, y+85)); rg(y+152, (1640, y+152), (1640, y+112)); wire(RED, (1340, ysup), (1690, ysup), (1690, y+112))

# ---- 5V in, 5V out to the main box, I2C
t(80, 164, 'Entrada: fuente de 5 V, 10 A', 23, 800); rect(80, 178, 260, 88, '#3a3a3d', '#000', 3, 8); ps(202, (320, 202)); rg(242, (320, 242))
t(80, 294, 'Usá una ficha de 10 A o más. El enchufe redondo', 16, 400, GRY); t(80, 316, 'común suele aguantar solo 5 A.', 16, 400, GRY)
t(80, 560, 'A la caja principal', 23, 800)
rect(80, 574, 260, 92, '#3a3a3d', '#000', 3, 8); rect(80, 1008, 260, 88, '#3a3a3d', '#000', 3, 8)
wire(SDA, (578, 604), (320, 604)); wire(SCL, (578, 636), (320, 636))
ps(1036, (320, 1036)); rg(1068, (320, 1068))
for y, c, n in ((604, SDA, 'SDA'), (636, SCL, 'SCL'), (1036, PSU, '+5V'), (1068, BLK, 'GND'), (202, PSU, '+5V'), (242, BLK, 'GND')): pin(320, y, c); t(298, y+6, n, 17, 800, '#fff', 'end')
t(80, 992, 'Salida de 5 V a la caja principal', 23, 800); t(80, 1124, 'Cable de 18 AWG. Su fusible está en la otra caja.', 16, 400, GRY)

# ---- Nano: power and signals
wire(BLK, (578, 796), (495, 796), (495, 1000), (RXG, 1000)); dot(RXG, 1000, BLK)
wire(STR, (782, 572), (944, 572), (944, 290), (1980, 290))
wire(REA, (782, 540), (866, 540), (866, 640), (1980, 640))
wire(HUM, (782, 636), (840, 636), (840, 820), (1420, 820))
wire(FAN, (782, 476), (892, 476), (892, 1100), (1420, 1100))
wire(SAB, (782, 444), (918, 444), (918, 1480), (1420, 1480))
wire(IR, (782, 700), (814, 700), (814, 1320), (1980, 1320))

# ---- front strip
branch(325, '3 A', (1980, 325)); rg(360, (1980, 360)); resistor(1440, 290, (V45, V45, '#7a4a1e', '#d4a017'), '330 Ω', STR)
wire(RED, (1560, 325), (1560, 425)); dot(1560, 325, RED); wire(BLK, (1605, 360), (1605, 425)); dot(1605, 360, BLK)
rect(1541, 420, 84, 74, '#23395d', '#111', 2, 8); a('<rect x="1595" y="421" width="24" height="72" fill="#d9dee7"/>')
for y in (436, 457, 478): a(f'<rect x="1601" y="{y-2}" width="12" height="4" fill="#111"/>')
t(1563, 466, '+', 26, 800, '#fff', 'middle')
t(1645, 440, 'Capacitor, 1000 µF', 18, 800); t(1645, 463, 'La franja con “−” va a GND.', 16, 400, GRY); t(1645, 485, 'Al revés puede reventar.', 16, 700, RED)
t(1960, 236, 'Tira delantera, RGBW, 55 LED', 21, 800)
def strip(x, y, w, pins):
    rect(1970, pins[0][0]-24, 84, pins[-1][0]-pins[0][0]+48, '#2b2b2e', '#000', 2, 6)
    for yy, n in pins: t(2012, yy+6, n, 16, 800, '#fff', 'middle')
    rect(x, y, w, 84, '#f5f2ea', '#999', 2, 4)
    for i in range(int((w-20)//54)): cx = x+38+i*54; rect(cx-18, y+24, 36, 36, '#fff', '#777', 2, 4); circ(cx, y+42, 12, ['#ff922b', '#ff4d4d'][i % 2], '#888', 1.5)
strip(2054, 283, 490, ((290, 'DIN'), (325, '5V'), (360, 'GND')))

# ---- fire module
rect(1955, 520, 590, 900, '#fffaf0', '#e8590c', 3, 14); t(2070, 556, 'Módulo fuego', 24, 800, '#a33a00'); t(2240, 556, '(cable de 6 hilos)', 17, 400, GRY)
branch(590, '3 A', (1980, 590)); wire(RED, (1340, 590), (1340, 1215)); dot(1340, 590, RED); resistor(1440, 640, (V45, V45, '#7a4a1e', '#d4a017'), '330 Ω', REA)
rg(690, (1980, 690))
mosfet_wires(780, 960); dot(1340, 960, RED); dash((1640, 798), (1640, 740), (1980, 740)); mosfet(780, HUM, 'MOSFET del vapor')
mosfet_wires(1060, 1240); wire(RED, (1340, 1215), (1340, 1240), (1400, 1240)); dash((1640, 1078), (1640, 1020), (1980, 1020)); mosfet(1060, FAN, 'MOSFET ventilador')
t(1745, 880, 'OUT+ queda', 15, 400, GRY); t(1745, 900, 'sin cable.', 15, 400, GRY); t(1745, 1160, 'OUT+ queda', 15, 400, GRY); t(1745, 1180, 'sin cable.', 15, 400, GRY)
FM = '#fffaf0'
wire(RED, (2020, 590), (2085, 590), (2085, 1110), (2230, 1110), bg=FM); wire(RED, (2085, 610), (2150, 610), bg=FM); dot(2085, 610, RED); wire(RED, (2085, 800), (2150, 800), bg=FM); dot(2085, 800, RED)
wire(REA, (2020, 640), (2150, 640), bg=FM); wire(BLK, (2020, 690), (2115, 690), (2115, 1360), (2230, 1360), bg=FM); wire(BLK, (2115, 670), (2115, 690), bg=FM); wire(BLK, (2115, 670), (2150, 670), bg=FM); dot(2115, 690, BLK)
wire(BLK, (2020, 740), (2150, 740), bg=FM); wire(BLK, (2020, 1020), (2230, 1020), (2230, 1040), bg=FM); wire(IR, (2020, 1320), (2230, 1320), bg=FM)
for p in ('2020,740 2150,740', '2020,1020 2230,1020 2230,1040'): a(f'<polyline points="{p}" fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="9 9"/>')
rect(1965, 565, 74, 780, '#2b2b2e', '#000', 2, 8)
for y, c, n in ((590, RED, '+5V'), (640, REA, 'DIN'), (690, BLK, 'GND'), (740, BLK, 'VAP−'), (1020, BLK, 'VEN−'), (1320, IR, 'AGUA')): pin(1980, y, c, 9); t(1994, y+5, n, 13.5, 800, '#fff')
rect(2140, 592, 390, 96, '#f5f2ea', '#999', 2, 4)
for i in range(6): cx = 2200+i*58; rect(cx-18, 622, 36, 36, '#fff', '#777', 2, 4); circ(cx, 640, 12, ['#ff922b', '#ff4d4d'][i % 2], '#888', 1.5)
t(2140, 710, 'Tira trasera WS2812B, en la ranura', 17, 800)
rect(2140, 724, 200, 92, '#2b8a3e', '#0b4a1c', 3, 6); t(2160, 747, '−', 22, 800, '#fff'); t(2160, 807, '+', 22, 800, '#fff'); t(2255, 777, 'Placa de vapor', 16, 800, '#fff', 'middle')
for i in range(3): cx = 2395+i*52; a(f'<path d="M2340,{750+i*18} H{cx} V842" fill="none" stroke="#777" stroke-width="3"/>'); circ(cx, 862, 21, '#e7f5ff', '#1971c2', 3); circ(cx, 862, 8, '#74c0fc', '#1971c2', 1.5)
t(2140, 850, 'Va en seco. Alimentala por', 16, 400, GRY); t(2140, 872, 'el +5V y el −, sin su USB-C.', 16, 400, GRY); t(2445, 910, 'Discos', 17, 800, an='middle')
circ(2275, 1075, 56, '#2b2b2e', '#000', 3)
for rr in (0, 72, 144, 216, 288): a(f'<ellipse cx="2275" cy="1048" rx="12" ry="25" fill="#868e96" transform="rotate({rr+20} 2275 1075)"/>')
circ(2275, 1075, 12, '#ddd'); t(2350, 1058, 'Ventilador de 5 V,', 17, 800); t(2350, 1080, '2 cables', 17, 800); t(2350, 1106, 'Empuja aire seco', 16, 400, GRY); t(2350, 1127, 'hacia adentro.', 16, 400, GRY)
rect(2225, 1300, 24, 80, '#dee2e6', '#666', 2, 5); rect(2213, 1318, 48, 34, '#ffe066', '#a68a00', 2, 10); a('<path d="M2140,1392 q15,-9 30,0 t30,0 t30,0 t30,0 t30,0" fill="none" stroke="#4dabf7" stroke-width="4"/>')
t(2285, 1300, 'Flotante de nivel', 17, 800); t(2285, 1326, 'Con agua tiene que cerrar', 16, 400, GRY); t(2285, 1347, 'el contacto. Si no, dalo vuelta.', 16, 400, GRY)

# ---- lightsaber, Nano 5V from the same fuse
branch(1615, '1 A', (1340, 1615), dy=28); wire(RED, (1330, 1615), (1330, 1665), (525, 1665), (525, 732), (578, 732)); dot(1330, 1615, RED)
mosfet_wires(1440, 1615)
dash((1640, 1458), (1640, 1404), (1830, 1404), (1830, 1505), (2010, 1505)); wire(RED, (1690, 1458), (1690, 1426), (1795, 1426), (1795, 1560), (2550, 1560), (2550, 1505), (2530, 1505))
mosfet(1440, SAB, 'MOSFET del sable')
rect(2000, 1491, 535, 28, '#ffe3e3', '#e64980', 3, 14); rect(2020, 1501, 495, 8, '#ff6b6b', '#fff', 1, 4)
rect(1838, 1547, 84, 26, '#e8cfa0', '#8a6d3b', 2, 11); tag(1880, 1597, 'R', '#8a6d3b', 34)
t(1960, 1470, 'Sable: filamento LED de 3 V', 21, 800); t(1960, 1604, 'La resistencia R es obligatoria. Su valor sale de medir', 16, 700, RED)
t(1960, 1626, 'cuánta corriente toma hoy el sable con sus 3 V.', 16, 700, RED)
t(1960, 1690, 'Usá fichas distintas para cada salida, y ninguna', 17, 800); t(1960, 1714, 'igual a las de 5 pines de las lámparas.', 17, 800)

nano({'A4': SDA, 'A5': SCL, '5V': RED, 'GNDl': BLK, 'D10': SAB, 'D9': FAN, 'D7': REA, 'D6': STR, 'D4': HUM, 'D2': IR}, 'Segundo Nano')
legend(80, 1200, ((PSU, '+5V antes del fusible'), (RED, '+5V después del fusible'), (BLK, 'GND'), (STR, 'Tira delantera → 6'), (REA, 'Tira trasera → 7'),
                  (HUM, 'Vapor → 4'), (FAN, 'Ventilador → 9'), (SAB, 'Sable → 10'), (IR, 'Sensor de agua → 2')))
notes(560, 1705, 1330, ('Negro con rayas: el − que corta un MOSFET. No es GND. Si lo unís a GND, esa parte queda siempre prendida.',
                       'Los tres MOSFET son módulos D4184. Los nombres OUT y VIN están impresos atrás.',
                       'La placa de vapor, las fichas y las soldaduras van por encima del nivel del agua. Las cajas, nunca debajo del módulo fuego.',
                       'Sin sensor de agua conectado no sale vapor: es a propósito, para que los discos no trabajen en seco.',
                       'El fusible de 3 A del módulo fuego se confirma cuando midas cuánto toman los discos.'))
ACCESSORY = svg(1950)


def export_png(name, code):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        svg, png = Path(tmp, 'd.svg'), Path(tmp, 'd.png')
        svg.write_text(code, encoding='utf-8')
        # Chrome sometimes doesn't exit on its own: wait for the image, then stop it.
        chrome = subprocess.Popen(
            [CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={tmp}/profile',
             *os.environ.get('CHROME_FLAGS', '').split(),
             '--force-device-scale-factor=1.5', '--window-size=' + re.search(r'width="(\d+)" height="(\d+)"', code).expand(r'\1,\2'), f'--screenshot={png}', svg.as_uri()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            size = 0
            for _ in range(60):
                time.sleep(0.5)
                now = png.stat().st_size if png.exists() else 0
                if now and now == size:
                    break
                size = now
            else:
                raise SystemExit('Chrome did not produce the image')
            (DOCS / name).write_bytes(png.read_bytes())
        finally:
            chrome.terminate()
            chrome.wait(timeout=10)
    print(f'Done: {DOCS / name}')


if __name__ == '__main__':
    export_png('wiring-main.png', MAIN)
    export_png('wiring-accessory.png', ACCESSORY)
