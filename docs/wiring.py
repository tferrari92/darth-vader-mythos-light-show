"""Generates docs/wiring.png, the illustrated "which wire goes where" diagram.

Usage: python3 docs/wiring.py
Needs Google Chrome to turn the SVG into a PNG. Elsewhere: CHROME=/path/to/chrome
(as root, e.g. in a container, also set CHROME_FLAGS=--no-sandbox)

2600 x 2350 canvas. Each component is a "# ---- Name" block with its coordinates.
If you move a component, move the ends of its wires too.
  wire(color, (x, y), ...)  wire through those points   r5(y, ...)  wire from the main box's +5V rail
  dot(x, y, color)          joint between wires         rg(y, ...)  wire from the GND rail
  pin / tag / rect / circ / t   pin, label, rectangle, circle, text
PSU (dark red) is +5V straight from the supply, before the fuses; V45 is the lamps' ~4.6 V.
Pins must match master/master.ino and attiny85/attiny85.ino.
"""
import os
import subprocess
import tempfile
import time
from pathlib import Path

PNG = Path(__file__).with_suffix('.png')
MAC = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
CHROME = os.environ.get('CHROME', MAC if os.path.exists(MAC) else 'google-chrome')
W, H = 2600, 2350

o = []; a = o.append
RED, BLK, V45, PSU = '#e02020', '#111', '#f08a00', '#7d1128'
SDA, SCL = '#1c7ed6', '#d6a400'
IR, MP3, STR, FAN, HUM, SAB = '#8a3ffc', '#0b9aa8', '#12a150', '#a0522d', '#5c7cfa', '#e64980'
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


t(W/2, 62, 'Darth Vader Mythos: qué cable va dónde', 42, 800, an='middle')
t(W/2, 100, 'Componentes vistos desde arriba. Las barras gruesas son donde se junta todo. Conectá con las fuentes y el USB desenchufados.',
  21, 400, GRY, 'middle')

# ---- optional area
rect(1235, 1105, 1325, 1225, '#f1f5ea', '#b9c7a2', 3, 18, 'stroke-dasharray="12 8"')
OPT = '#f1f5ea'
t(1260, 1142, 'OPCIONALES', 24, 800, '#4d6b1f')
t(1432, 1142, 'Cada uno en su caja. Armá solo los que uses, y poné en 1 su línea ENABLE_… arriba de master.ino.', 18, 400, GRY)

# ---- rails
RX5, RXG, RXP, RX45 = 1090, 1145, 1200, 2090
for x, c, y0, y1 in ((RX5, RED, 200, 1735), (RXG, BLK, 200, 2262), (RXP, PSU, 1150, 2285), (RX45, V45, 200, 905)):
    a(f'<line x1="{x}" x2="{x}" y1="{y0}" y2="{y1}" stroke="{c}" stroke-width="16" stroke-linecap="round"/>')
tag(1072, 166, '+5V', RED, 64); tag(1154, 166, 'GND', BLK, 64); tag(RX45, 166, '+4,6V', V45, 78, '#111')
t(1212, 1132, '+5V', 15, 800, PSU, 'middle')
def r5(y, *p, bg='#fdfdfb'): wire(RED, (RX5, y), *p, bg=bg); dot(RX5, y, RED)
def rg(y, *p, bg='#fdfdfb'): wire(BLK, (RXG, y), *p, bg=bg); dot(RXG, y, BLK)

# ---- power: Uno, IR, MP3, 5V supply (left side)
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
wire(SDA, (1000, 382), (1000, 1210), (1420, 1210)); dot(1000, 382, SDA)
wire(SCL, (1030, 350), (1030, 1245), (1420, 1245)); dot(1030, 350, SCL)
# ---- signals to the optional modules
wire(FAN, (782, 476), (918, 476), (918, 1590), (1420, 1590))
wire(HUM, (782, 540), (892, 540), (892, 1870), (1420, 1870))
wire(SAB, (782, 572), (944, 572), (944, 2150), (1420, 2150))

# ---- Arduino Nano
rect(642, 262, 76, 76, '#c9ccd1', GRY, 2, 4); t(680, 296, 'USB', 17, 700, an='middle')
rect(560, 322, 240, 540, '#1565b8', '#0b3c70', 3, 10)
rect(646, 480, 68, 74, '#1d1d1f', '#000', 2, 4); t(680, 523, 'Nano', 20, 700, '#fff', 'middle')
L = ['D13', '3V3', 'REF', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', '5V', 'RST', 'GND', 'VIN']
D = ['D12', 'D11', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'GND', 'RST', 'RX0', 'TX1']
use = {'A4': SDA, 'A5': SCL, '5V': RED, 'GNDl': BLK, 'D11': MP3, 'D9': FAN, 'D7': HUM, 'D6': SAB, 'D4': MP3, 'D2': IR}
for i in range(15):
    y = 380 + 32*i
    for n, x, tx, an, k in ((L[i], 578, 596, 'start', L[i] + ('l' if L[i] == 'GND' else '')), (D[i], 782, 764, 'end', D[i])):
        c = use.get(k); pin(x, y, c or '#d9b44a', 11 if c else 7)
        t(tx, y+6, n, 18 if c else 13, 800 if c else 400, '#fff' if c else '#a9c9ee', an)
t(680, 896, 'Arduino Nano', 23, 800, an='middle'); t(680, 920, 'El USB es para programarlo,', 16, 400, GRY, 'middle')
t(680, 941, 'con la fuente ya prendida.', 16, 400, GRY, 'middle')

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

# ---- power supplies (flip: terminals on the left)
def supply(x, y, flip=False):
    f = (lambda px, w=0: 2*x + 216 - px - w) if flip else (lambda px, w=0: px)
    rect(f(x, 122), y, 122, 84, '#2b2b2e', '#000', 2, 10); circ(f(x+32), y+42, 21, BLK, '#888', 3); circ(f(x+32), y+42, 6, '#d9b44a')
    rect(f(x+118, 98), y-2, 98, 88, '#2e9e57', '#14532d', 2, 5)
    for yy, n in ((y+20, '+'), (y+60, '−')): circ(f(x+194), yy, 13, '#d5d8dc', GRY); t(f(x+144), yy+9, n, 27, 800, '#fff', 'middle')

supply(120, 1780); t(120, 1756, 'Fuente de 5 V, 10 A: la única', 23, 800)
wire(PSU, (314, 1800), (RXP, 1800)); dot(RXP, 1800, PSU); rg(1840, (314, 1840))
wire(PSU, (560, 1800), (560, 1735), (640, 1735)); dot(560, 1800, PSU); wire(RED, (640, 1735), (RX5, 1735)); dot(RX5, 1735, RED); fuse(640, 1735, '2 A')
t(120, 1892, 'El repartidor de 5 V va afuera, al lado de la fuente: de ahí sale', 16, 400, GRY)
t(120, 1914, 'un par de cables para cada caja, cada uno con su fusible.', 16, 400, GRY)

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

# ---- Digispark + strip
def ps(y, *p): wire(PSU, (RXP, y), *p, bg=OPT); dot(RXP, y, PSU)
def go(y, *p): rg(y, *p, bg=OPT)
t(1410, 1182, 'Digispark ATtiny85', 21, 800); t(1620, 1182, 'ENABLE_FRONT_STRIP', 15, 700, '#4d6b1f')
ps(1375, (1755, 1375), (1755, 1280), (1790, 1280)); wire(PSU, (1360, 1375), (1360, 1280), (1420, 1280), bg=OPT); dot(1360, 1375, PSU); fuse(1300, 1375, '3 A', OPT)
go(1315, (1420, 1315)); go(1410, (1725, 1410), (1725, 1315), (1790, 1315))
wire(STR, (1570, 1245), (1790, 1245), bg=OPT)
rect(1400, 1193, 190, 140, '#1a1a1c', '#000', 3, 6)
for y, c, n in ((1210, SDA, 'P0'), (1245, SCL, 'P2'), (1280, PSU, '5V'), (1315, BLK, 'GND')): pin(1420, y, c); t(1440, y+6, n, 16, 800, '#fff')
pin(1570, 1245, STR); t(1550, 1251, 'P1', 16, 800, '#fff', 'end')
rect(1630, 1233, 80, 24, '#e8cfa0', '#8a6d3b', 2, 11)
for x, c in ((1646, V45), (1660, V45), (1674, '#7a4a1e'), (1694, '#d4a017')): a(f'<rect x="{x}" y="1233" width="6" height="24" fill="{c}"/>')
tag(1670, 1212, '330 Ω', STR, 74)
rect(1780, 1222, 80, 116, '#2b2b2e', '#000', 2, 6)
for y, n in ((1245, 'DIN'), (1280, '5V'), (1315, 'GND')): t(1820, y+6, n, 16, 800, '#fff', 'middle')
rect(1860, 1232, 660, 96, '#f5f2ea', '#999', 2, 4)
for i in range(10): x = 1905+i*63; rect(x-20, 1261, 40, 40, '#fff', '#777', 2, 4); circ(x, 1281, 13, ['#ff922b', '#ff4d4d'][i % 2], '#888', 1.5)
t(1860, 1212, 'Tira de adelante, RGBW de 5 V (usa 55 LED)', 20, 800); t(2520, 1354, 'flechas de la tira →', 15, 400, GRY, 'end')
wire(PSU, (1560, 1375), (1560, 1440), bg=OPT); dot(1560, 1375, PSU); wire(BLK, (1605, 1410), (1605, 1440), bg=OPT); dot(1605, 1410, BLK)
rect(1541, 1436, 84, 74, '#23395d', '#111', 2, 8); a('<rect x="1595" y="1437" width="24" height="72" fill="#d9dee7"/>')
for y in (1452, 1473, 1494): a(f'<rect x="1601" y="{y-2}" width="12" height="4" fill="#111"/>')
t(1563, 1482, '+', 26, 800, '#fff', 'middle')
t(1645, 1456, 'Capacitor de 1000 µF, 10 V o más', 18, 800); t(1645, 1479, 'La franja con “−” va a GND.', 16, 400, GRY)
t(1645, 1501, 'Al revés puede reventar.', 16, 700, RED)

# ---- MOSFET module (used by smoke and saber)
def mosfet(y, c, name, flag):
    rect(1400, y, 330, 130, '#1f4fb5', '#0f2c6b', 3, 6)
    pin(1420, y+40, c); pin(1420, y+85, BLK); t(1440, y+46, 'TRIG', 15, 800, '#fff'); t(1440, y+91, 'GND', 15, 800, '#fff')
    for x in (1505, 1555): rect(x, y+36, 40, 56, '#1d1d1f', '#000', 2, 4)
    for y0, ny, sy, ns in ((y+2, y+46, y+20, ('OUT−', 'OUT+')), (y+76, y+90, y+110, ('VIN−', 'VIN+'))):
        rect(1608, y0, 114, 52, '#2f86d8', '#0f2c6b', 2, 4)
        for x, n in zip((1640, 1690), ns): circ(x, sy, 13, '#d5d8dc', GRY); t(x, ny, n, 12.5, 800, '#fff', 'middle')
    t(1410, y-14, name, 21, 800); t(1410, y-38, flag, 15, 700, '#4d6b1f')
def mosfet_wires(y, c, ysup):
    go(y+85, (1420, y+85)); go(y+152, (1640, y+152), (1640, y+112)); wire(PSU, (1360, ysup), (1690, ysup), (1690, y+112), bg=OPT)
    wire(BLK, (1640, y+18), (1640, y-36), (1830, y-36), (1830, y+35), (1890, y+35), bg=OPT)
    a(f'<polyline points="1640,{y+18} 1640,{y-36} 1830,{y-36} 1830,{y+35} 1890,{y+35}" fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="9 9"/>')
    wire(PSU, (1690, y+18), (1690, y-14), (1795, y-14), (1795, y+75), (1890, y+75), bg=OPT)

# ---- Smoke: fan + humidifier
go(1625, (1420, 1625)); go(1695, (1420, 1695))
ps(2005, (1360, 2005)); wire(PSU, (1360, 2005), (1360, 1660), (1420, 1660), bg=OPT); fuse(1300, 2005, '3 A', OPT, 28)
t(1410, 1562, 'Ventilador (L9110)', 21, 800); t(1610, 1562, 'ENABLE_SMOKE', 15, 700, '#4d6b1f')
rect(1400, 1572, 190, 142, '#b3261e', '#6d120d', 3, 6)
for y, c, n in ((1590, FAN, 'INB'), (1625, BLK, 'INA'), (1660, PSU, 'VCC'), (1695, BLK, 'GND')): pin(1420, y, c); t(1440, y+6, n, 16, 800, '#fff')
wire('#777', (1590, 1625), (1700, 1625), bg=OPT); wire('#777', (1590, 1660), (1700, 1660), bg=OPT)
circ(1750, 1643, 58, '#2b2b2e', '#000', 3)
for rr in (0, 90, 180, 270): a(f'<ellipse cx="1750" cy="1617" rx="13" ry="25" fill="#868e96" transform="rotate({rr+20} 1750 1643)"/>')
circ(1750, 1643, 10, '#ddd')
t(1835, 1628, 'INB al pin 9. INA va directo a GND.', 17, 700); t(1835, 1653, 'Si sopla al revés, cambiá entre sí INA e INB.', 16, 400, GRY)
y = 1830
mosfet_wires(y, HUM, 2005); wire(HUM, (1200, y+40), (1420, y+40), bg=OPT); mosfet(y, HUM, 'MOSFET D4184', 'ENABLE_SMOKE')
rect(1880, y, 130, 110, '#e7f5ff', '#1971c2', 3, 14); circ(1955, y+55, 27, '#a5d8ff', '#1971c2', 3); t(1896, y+42, '−', 22, 800); t(1896, y+82, '+', 22, 800, PSU)
t(2035, y+22, 'Humidificador de 5 V', 19, 800); t(2035, y+48, 'El − va a OUT− del módulo, nunca a GND:', 16, 700, RED); t(2035, y+70, 'si no, queda siempre prendido.', 16, 700, RED)
t(2035, y+96, 'Los nombres están impresos atrás del módulo.', 16, 400, GRY)

dot(1360, 2005, PSU)

# ---- Lightsaber
y = 2110
ps(2285, (1360, 2285)); mosfet_wires(y, SAB, 2285); fuse(1300, 2285, '1 A', OPT, 28)
wire(SAB, (1200, y+40), (1420, y+40), bg=OPT); mosfet(y, SAB, 'MOSFET D4184', 'ENABLE_LIGHTSABER')
wire(BLK, (1880, y+35), (1980, y+35), bg=OPT); a(f'<path d="M1830,{y+35} H1980" stroke="#fff" stroke-width="2.5" stroke-dasharray="9 9"/>')
wire(PSU, (1880, y+75), (2540, y+75), (2540, y+35), (2520, y+35), bg=OPT)
rect(1980, y+21, 540, 28, '#ffe3e3', '#e64980', 3, 14); rect(2002, y+31, 496, 8, '#ff6b6b', '#fff', 1, 4)
rect(1870, y+62, 84, 26, '#e8cfa0', '#8a6d3b', 2, 11); tag(1912, y+112, 'R', '#8a6d3b', 34); 
t(1980, y+6, 'Filamento LED de 3 V', 19, 800)
t(1980, y+112, 'La resistencia R es obligatoria. Su valor sale de medir', 16, 700, RED); t(1980, y+134, 'cuánta corriente toma hoy el sable con sus 3 V.', 16, 700, RED)

# ---- legend
rect(80, 180, 385, 566, '#fff', '#bbb', 2, 12); t(104, 218, 'Colores', 24, 800)
for i, (c, n) in enumerate(((PSU, '+5V de la fuente'), (RED, '+5V de la caja principal'), (BLK, 'GND'), (V45, '+4,6V (solo lámparas)'),
                            (SDA, 'SDA (datos I²C) → A4'), (SCL, 'SCL (reloj I²C) → A5'), (IR, 'Control remoto → 2'), (MP3, 'MP3 → 4 y 11'),
                            (FAN, 'Ventilador → 9'), (HUM, 'Humidificador → 7'), (SAB, 'Sable → 6'), (STR, 'Datos de la tira → P1'))):
    y = 254+i*34; a(f'<line x1="108" x2="158" y1="{y}" y2="{y}" stroke="{c}" stroke-width="8" stroke-linecap="round"/>'); t(176, y+6, n, 18)
dot(133, 674, BLK); t(176, 680, 'Con puntito: unidos', 18)
a(f'<path d="M108,718 H158" stroke="{RED}" stroke-width="7"/><path d="M133,698 V738" stroke="#fff" stroke-width="15"/><path d="M133,698 V738" stroke="{SDA}" stroke-width="7"/>')
t(176, 724, 'Sin puntito: solo se cruzan', 18)
# ---- notes
rect(80, 2040, 830, 250, '#fff', '#bbb', 2, 12)
t(104, 2078, 'Para tener en cuenta', 23, 800)
for i, n in enumerate(('Los fusibles cuidan los cables: con 10 A disponibles, uno fino se derrite en un corto.',
                       'Usá cable de 22 AWG o más grueso para los + y los GND.',
                       'Negro con rayas: el − que corta el MOSFET. No es GND.',
                       'Prendé todas las cajas juntas. Una enchufada pero apagada puede frenar las lámparas.',
                       'Los 12 V, los 4,5 V y los 3 V de antes ya no se usan. No los enchufes acá.',
                       'El LED del humo está en la lista de materiales, pero ningún pin lo maneja.')): t(104, 2112+i*31, n, 17)

SVG = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="Helvetica,Arial,sans-serif"><rect width="{W}" height="{H}" fill="#fdfdfb"/>\n' + '\n'.join(o) + '\n</svg>\n')


def export_png():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        svg, png = Path(tmp, 'wiring.svg'), Path(tmp, 'wiring.png')
        svg.write_text(SVG, encoding='utf-8')
        # Chrome sometimes doesn't exit on its own: wait for the image, then stop it.
        chrome = subprocess.Popen(
            [CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={tmp}/profile',
             *os.environ.get('CHROME_FLAGS', '').split(),
             '--force-device-scale-factor=1.5', f'--window-size={W},{H}', f'--screenshot={png}', svg.as_uri()],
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
            PNG.write_bytes(png.read_bytes())
        finally:
            chrome.terminate()
            chrome.wait(timeout=10)
    print(f'Done: {PNG}')


if __name__ == '__main__':
    export_png()
