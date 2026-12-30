"""Generates docs/wiring.png, the illustrated "which wire goes where" diagram.

Usage: python3 docs/wiring.py
Needs Google Chrome to turn the SVG into a PNG. Elsewhere: CHROME=/path/to/chrome
(as root, e.g. in a container, also set CHROME_FLAGS=--no-sandbox)

2600 x 2150 canvas. Each component is a "# ---- Name" block with its coordinates.
If you move a component, move the ends of its wires too.
  wire(color, (x, y), ...)  wire through those points   r5(y, ...)  wire from the +5V rail
  dot(x, y, color)          joint between wires         rg(y, ...)  wire from the GND rail
  pin / tag / rect / circ / t   pin, label, rectangle, circle, text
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
W, H = 2600, 2150

o = []; a = o.append
RED, BLK, V12 = '#e02020', '#111', '#f08a00'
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
def tag(x, y, s, c, w=None, f='#fff'):
    w = w or 16 + 9.4 * len(s); rect(x-w/2, y-14, w, 28, c, '#fff', 2, 8); t(x, y+5.5, s, 15, 700, f, 'middle')
def ask(x, y, n): circ(x, y, 17, '#ffd43b', '#111', 2.5); t(x, y+7, n, 20, 800, '#111', 'middle')


t(W/2, 62, 'Darth Vader Mythos: qué cable va dónde', 42, 800, an='middle')
t(W/2, 100, 'Componentes vistos desde arriba. Las barras gruesas son donde se junta todo. Conectá con las fuentes y el USB desenchufados.',
  21, 400, GRY, 'middle')

# ---- optional area
rect(1225, 1105, 1335, 1015, '#f1f5ea', '#b9c7a2', 3, 18, 'stroke-dasharray="12 8"')
OPT = '#f1f5ea'
t(1250, 1142, 'OPCIONALES', 24, 800, '#4d6b1f')
t(1422, 1142, 'Armá solo los que uses, y poné en 1 su línea ENABLE_… arriba de master.ino.', 18, 400, GRY)

# ---- rails
RX5, RXG, RX12 = 1090, 1145, 2090
for x, c, y0, y1 in ((RX5, RED, 200, 2098), (RXG, BLK, 200, 2098), (RX12, V12, 200, 985)):
    a(f'<line x1="{x}" x2="{x}" y1="{y0}" y2="{y1}" stroke="{c}" stroke-width="16" stroke-linecap="round"/>')
tag(1072, 166, '+5V', RED, 64); tag(1154, 166, 'GND', BLK, 64); tag(RX12, 166, '+12V', V12, 72, '#111')
def r5(y, *p, bg='#fdfdfb'): wire(RED, (RX5, y), *p, bg=bg); dot(RX5, y, RED)
def rg(y, *p, bg='#fdfdfb'): wire(BLK, (RXG, y), *p, bg=bg); dot(RXG, y, BLK)

# ---- power: Uno, IR, MP3, 5V supply (left side)
r5(1015, (525, 1015), (525, 606), (578, 606)); rg(1050, (495, 1050), (495, 638), (578, 638))
r5(1145, (400, 1145)); rg(1180, (400, 1180))
r5(1460, (440, 1460)); rg(1500, (440, 1500))
r5(1760, (330, 1760)); rg(1800, (330, 1800))
# ---- signals to the left side
wire(IR, (782, 478), (840, 478), (840, 1110), (400, 1110))
wire(MP3, (782, 542), (866, 542), (866, 1420), (440, 1420))
wire(MP3, (782, 814), (814, 814), (814, 1380), (440, 1380))
# ---- I2C
wire(SCL, (782, 350), (1300, 350)); wire(SDA, (782, 382), (1300, 382))
wire(SDA, (1000, 382), (1000, 1210), (1300, 1210)); dot(1000, 382, SDA)
wire(SCL, (1030, 350), (1030, 1245), (1300, 1245)); dot(1030, 350, SCL)
# ---- signals to the optional modules
wire(FAN, (782, 606), (918, 606), (918, 1590), (1300, 1590))
wire(FAN, (782, 574), (944, 574), (944, 1625), (1300, 1625))
wire(SAB, (782, 638), (970, 638), (970, 1980), (1300, 1980))
wire(HUM, (782, 686), (892, 686), (892, 1785), (1300, 1785))

# ---- Arduino Uno
rect(690, 236, 74, 76, '#c9ccd1', GRY, 2, 4); t(727, 280, 'USB', 17, 700, an='middle')
rect(588, 250, 60, 62, '#222', '#000', 2, 4)
rect(560, 300, 240, 680, '#00808a', '#004e55', 3, 12)
rect(655, 700, 56, 210, '#1d1d1f', '#000', 2, 4)
a('<text transform="translate(690,805) rotate(90)" font-size="17" font-weight="700" fill="#fff" text-anchor="middle">Arduino Uno</text>')
R = ['SCL', 'SDA', 'AREF', 'GND', '13', '12', '11', '10', '9', '8', '7', '6', '5', '4', '3', '2', '1', '0']
use = {'SCL': SCL, 'SDA': SDA, '13': IR, '11': MP3, '10': FAN, '9': FAN, '8': SAB, '7': HUM, '3': MP3}
for i, n in enumerate(R):
    y = 350 + 32*i + (16 if i > 9 else 0); c = use.get(n)
    pin(782, y, c or '#d9b44a', 11 if c else 7)
    t(764, y+6, n, 18 if c else 13, 800 if c else 400, '#fff' if c else '#a8dce0', 'end')
for n, y, c in (('IOREF', 510, 0), ('RESET', 542, 0), ('3V3', 574, 0), ('5V', 606, RED), ('GND', 638, BLK), ('GND', 670, 0), ('VIN', 702, 0),
                *((f'A{i}', 750+32*i, 0) for i in range(6))):
    pin(578, y, c or '#d9b44a', 11 if c else 7)
    t(596, y+6, n, 18 if c else 13, 800 if c else 400, '#fff' if c else '#a8dce0')
t(780, 258, 'Arduino Uno', 23, 800); t(780, 282, '(USB para arriba)', 16, 400, GRY)
ask(548, 570, '2')

# ---- IR receiver
t(120, 1062, 'Receptor IR', 23, 800)
rect(120, 1076, 296, 138, '#1a1a1c', '#000', 3, 6)
for y, c, n in ((1110, IR, 'S'), (1145, RED, '+'), (1180, BLK, '−')): pin(400, y, c); t(374, y+7, n, 21, 800, '#fff', 'end')
rect(270, 1105, 34, 80, '#c2c6cc', '#666', 2, 3); circ(235, 1145, 36, '#2d2830', '#666', 3)
a('<path d="M214,1126 L256,1164 M256,1126 L214,1164" stroke="#77707d" stroke-width="4"/>')
t(120, 1240, 'S es la señal. Si el pin del medio no tiene nombre, es el +.', 16, 400, GRY)

# ---- MP3 player
t(240, 1330, 'Reproductor MP3 DY-SV5W', 23, 800)
rect(240, 1345, 216, 190, '#1f4fb5', '#0f2c6b', 3, 8)
for y, c, n in ((1380, MP3, 'TXD/IO0'), (1420, MP3, 'RXD/IO1'), (1460, RED, '+5V'), (1500, BLK, 'GND')):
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
t(80, 1566, 'Van cruzados: TXD al pin 3, RXD al pin 11.', 16, 700, RED)
t(80, 1590, 'Llavecitas: la 3 en ON, la 1 y la 2 en OFF (modo serie).', 16, 400, GRY)
t(80, 1614, 'La de 1 kΩ es recomendada: el módulo trabaja a 3,3 V y el Uno a 5 V.', 16, 400, GRY)

# ---- 5V supply
t(120, 1715, 'Fuente de 5 V', 23, 800)
def supply(x, y, flip=False):
    rect(x, y, 122, 84, '#2b2b2e', '#000', 2, 10); circ(x+32, y+42, 21, BLK, '#888', 3); circ(x+32, y+42, 6, '#d9b44a')
    rect(x+118, y-2, 98, 88, '#2e9e57', '#14532d', 2, 5)
    for yy, n in ((y+20, '+'), (y+60, '−')): circ(x+194, yy, 13, '#d5d8dc', GRY); t(x+144, yy+9, n, 27, 800, '#fff', 'middle')
supply(120, 1740)
t(120, 1853, 'Alimenta todo menos las lámparas.', 16, 400, GRY)

# ---- PCA9685
t(1290, 200, 'PCA9685', 23, 800); t(1400, 200, '(16 canales)', 16, 400, GRY)
r5(414, (1300, 414)); rg(286, (1300, 286))
rect(1280, 215, 210, 690, '#20409a', '#0f2258', 3, 8)
rect(1345, 480, 60, 130, '#1d1d1f', '#000', 2, 4)
for y, c, n in ((286, BLK, 'GND'), (318, 0, 'OE'), (350, SCL, 'SCL'), (382, SDA, 'SDA'), (414, RED, 'VCC'), (446, 0, 'V+')):
    pin(1300, y, c or '#d9b44a', 11 if c else 7); t(1320, y+6, n, 17 if c else 13, 800 if c else 400, '#fff' if c else '#a9c9ee')
t(1296, 935, 'V+ y OE van sin cable.', 16, 400, GRY)

# ---- lamps, driver stage
COL = (('R', RED), ('G', '#12a150'), ('B', '#1c6fe0'), ('W', '#fff'))
LAMPS = ((0, 'Adelante izquierda'), (4, 'Atrás izquierda'), (8, 'Atrás derecha'), (12, 'Adelante derecha'))
rg(960, (1720, 960), (1720, 900))
rect(1630, 215, 180, 690, '#fff7d6', '#c79a00', 3, 8, 'stroke-dasharray="10 6"')
for k, (ch, name) in enumerate(LAMPS):
    y0 = 250 + 168*k
    for j, (n, c) in enumerate(COL):
        y = y0 + 26*j
        wire(c, (1472, y), (1650, y), w=6); wire(c, (1790, y), (2250, y), w=6)
        pin(1472, y, c, 8); t(1456, y+5, str(ch+j), 14, 700, '#fff', 'end')
        pin(1650, y, c, 8); pin(1790, y, c, 8)
        rect(1688, y-10, 64, 20, '#1d1d1f', '#000', 1, 3); t(1720, y+5, 'MOSFET', 12, 700, '#ccc', 'middle')
        t(2232, y-6, n, 13, 800, '#333', 'middle')
    y = y0 + 104
    wire(V12, (RX12, y), (2250, y), w=6); dot(RX12, y, V12); t(2200, y+22, 'común (+)', 14, 700, '#b36200', 'middle')
    rect(2244, y0-20, 30, 144, '#3a3a3d', '#000', 2, 5)
    cy = y0 + 52
    circ(2345, cy, 62, '#c9ccd1', GRY, 3); circ(2345, cy, 46, '#fffbe6', '#999', 2)
    for dx, dy, c in ((-16, -16, '#ff6b6b'), (16, -16, '#69db7c'), (-16, 16, '#4dabf7'), (16, 16, '#fff')): circ(2345+dx, cy+dy, 12, c, '#888', 1.5)
    a1, a2 = name.split(' '); t(2424, cy-10, a1, 20, 800); t(2424, cy+14, a2, 20, 800); t(2424, cy+38, f'canales {ch}–{ch+3}', 15, 400, GRY)
t(1720, 200, 'Etapa de potencia', 23, 800, an='middle'); ask(1850, 193, '1')
t(2345, 200, '4 lámparas RGBW', 23, 800, an='middle')
t(1755, 930, '16 llaves, una por color', 16, 400, GRY)

# ---- 12V supply
rg(1050, (1604, 1050)); wire(V12, (1604, 1010), (RX12, 1010), (RX12, 985)); dot(RX12, 985, V12)
rg(1050, (1604, 1050))
supply(1410, 990); t(1395, 1020, 'Fuente de 12 V', 23, 800, an='end'); t(1395, 1080, 'solo lámparas', 16, 400, GRY, 'end')
t(1650, 1046, '12 V solo a las lámparas: en el Uno o en cualquier módulo de 5 V, los quema.', 17, 700, RED)
t(1650, 1072, 'El GND de las dos fuentes va unido. Sin eso, las lámparas no responden.', 17, 700, '#222')

# ---- Digispark + strip
def ro(y, *p): r5(y, *p, bg=OPT)
def go(y, *p): rg(y, *p, bg=OPT)
t(1290, 1182, 'Digispark ATtiny85', 21, 800); t(1500, 1182, 'ENABLE_FRONT_STRIP', 15, 700, '#4d6b1f')
ro(1280, (1300, 1280)); go(1315, (1300, 1315))
ro(1375, (1745, 1375), (1745, 1280), (1780, 1280)); go(1410, (1715, 1410), (1715, 1315), (1780, 1315))
wire(STR, (1450, 1245), (1780, 1245), bg=OPT)
rect(1280, 1193, 190, 140, '#1a1a1c', '#000', 3, 6)
for y, c, n in ((1210, SDA, 'P0'), (1245, SCL, 'P2'), (1280, RED, '5V'), (1315, BLK, 'GND')): pin(1300, y, c); t(1320, y+6, n, 16, 800, '#fff')
pin(1450, 1245, STR); t(1430, 1251, 'P3', 16, 800, '#fff', 'end')
rect(1545, 1233, 80, 24, '#e8cfa0', '#8a6d3b', 2, 11)
for x, c in ((1561, V12), (1575, V12), (1589, '#7a4a1e'), (1609, '#d4a017')): a(f'<rect x="{x}" y="1233" width="6" height="24" fill="{c}"/>')
tag(1585, 1212, '330 Ω', STR, 74)
rect(1770, 1222, 90, 116, '#2b2b2e', '#000', 2, 6)
for y, n in ((1245, 'DIN'), (1280, '5V'), (1315, 'GND')): t(1815, y+6, n, 16, 800, '#fff', 'middle')
rect(1860, 1232, 660, 96, '#f5f2ea', '#999', 2, 4)
for i in range(10): x = 1905+i*63; rect(x-20, 1261, 40, 40, '#fff', '#777', 2, 4); circ(x, 1281, 13, ['#ff922b', '#ff4d4d'][i % 2], '#888', 1.5)
t(1860, 1212, 'Tira de adelante, RGBW de 5 V (usa 55 LED)', 20, 800); t(2520, 1354, 'flechas de la tira →', 15, 400, GRY, 'end')
wire(RED, (1560, 1375), (1560, 1440), bg=OPT); dot(1560, 1375, RED); wire(BLK, (1605, 1410), (1605, 1440), bg=OPT); dot(1605, 1410, BLK)
rect(1541, 1436, 84, 74, '#23395d', '#111', 2, 8); a('<rect x="1595" y="1437" width="24" height="72" fill="#d9dee7"/>')
for y in (1452, 1473, 1494): a(f'<rect x="1601" y="{y-2}" width="12" height="4" fill="#111"/>')
t(1563, 1482, '+', 26, 800, '#fff', 'middle')
t(1645, 1456, 'Capacitor de 1000 µF, 10 V o más', 18, 800); t(1645, 1479, 'La franja con “−” va a GND.', 16, 400, GRY)
t(1645, 1501, 'Al revés puede reventar.', 16, 700, RED)
t(2010, 1456, 'Este y la resistencia de 330 Ω son recomendados.', 16, 400, GRY)
t(2010, 1479, 'Para programar el Digispark, soltá el cable de P3:', 16, 400, GRY); t(2010, 1501, 'ese pin también es del USB.', 16, 400, GRY)

# ---- Fan
t(1290, 1562, 'Ventilador (L9110)', 21, 800); t(1490, 1562, 'ENABLE_SMOKE', 15, 700, '#4d6b1f')
ro(1660, (1300, 1660)); go(1695, (1300, 1695))
rect(1280, 1572, 190, 142, '#b3261e', '#6d120d', 3, 6)
for y, c, n in ((1590, FAN, 'INA'), (1625, FAN, 'INB'), (1660, RED, 'VCC'), (1695, BLK, 'GND')): pin(1300, y, c); t(1320, y+6, n, 16, 800, '#fff')
wire('#777', (1470, 1625), (1590, 1625), bg=OPT); wire('#777', (1470, 1660), (1590, 1660), bg=OPT)
circ(1640, 1643, 58, '#2b2b2e', '#000', 3)
for r in (0, 90, 180, 270): a(f'<ellipse cx="1640" cy="1617" rx="13" ry="25" fill="#868e96" transform="rotate({r+20} 1640 1643)"/>')
circ(1640, 1643, 10, '#ddd')
t(1725, 1628, 'INA al pin 9, INB al pin 10.', 17, 700); t(1725, 1653, 'Si sopla al revés, cambiá entre sí INA e INB.', 16, 400, GRY)

# ---- Relays
def relay(y, c, name, flag):
    rect(1280, y-18, 250, 124, '#1864ab', '#0b3c70', 3, 6); rect(1370, y-4, 88, 96, '#4dabf7', '#0b3c70', 2, 4); t(1414, y+50, 'RELÉ', 18, 800, '#0b3c70', 'middle')
    for yy, cc, n in ((y, c, 'IN'), (y+35, RED, 'VCC'), (y+70, BLK, 'GND')): pin(1300, yy, cc); t(1320, yy+6, n, 15, 800, '#fff')
    for yy, n in ((y+8, 'NO'), (y+44, 'COM'), (y+80, 'NC')): circ(1512, yy, 12, '#d5d8dc', GRY); t(1494, yy+5, n, 13, 800, '#fff', 'end')
    t(1290, y-28, name, 21, 800); t(1290+len(name)*11.6, y-28, flag, 15, 700, '#4d6b1f')
# humidifier
y = 1785
ro(y+35, (1300, y+35)); go(y+70, (1300, y+70))
ro(y+118, (1570, y+118), (1570, y+44), (1512, y+44)); go(y+134, (1710, y+134), (1710, y+78))
wire(RED, (1512, y+8), (1650, y+8), bg=OPT)
relay(y, HUM, 'Relé del humidificador', 'ENABLE_SMOKE')
rect(1645, y-22, 130, 104, '#e7f5ff', '#1971c2', 3, 14); circ(1710, y+30, 27, '#a5d8ff', '#1971c2', 3); t(1664, y+14, '+', 22, 800, RED); t(1728, y+76, '−', 24, 800)
t(1800, y+8, 'Humidificador de 5 V', 19, 800); t(1800, y+32, 'El + pasa por el relé (COM y NO). El − va directo a GND.', 16, 400, GRY)
t(1800, y+56, 'NC queda sin cable. Los dos relés tienen que activarse con', 16, 400, GRY); t(1800, y+78, 'nivel alto (HIGH). Si no, funcionan al revés: prendidos en reposo.', 16, 700, RED)
# lightsaber
y = 1980
ro(y+35, (1300, y+35)); go(y+70, (1300, y+70))
wire(SAB, (1512, y+44), (1610, y+44), bg=OPT); wire(SAB, (1512, y+8), (1660, y+8), (1660, y-6), (1800, y-6), bg=OPT)
go(y+118, (2400, y+118), (2400, y-6), (2350, y-6))
relay(y, SAB, 'Relé del sable', 'ENABLE_LIGHTSABER')
rect(1605, y+22, 170, 50, '#fff7d6', '#c79a00', 3, 8, 'stroke-dasharray="10 6"'); t(1690, y+54, '+3 V', 20, 800, an='middle'); ask(1775, y+22, '3')
rect(1800, y-20, 550, 28, '#ffe3e3', '#e64980', 3, 14); rect(1822, y-10, 506, 8, '#ff6b6b', '#fff', 1, 4)
t(1812, y-34, 'Filamento LED de 3 V', 19, 800); t(1800, y+44, 'Es de 3 V: conectado directo a 5 V se quema.', 16, 700, RED)
t(1800, y+68, 'Si no prende, dalo vuelta: tiene + y −.', 16, 400, GRY)

# ---- legend
rect(80, 180, 385, 566, '#fff', '#bbb', 2, 12); t(104, 218, 'Colores', 24, 800)
for i, (c, n) in enumerate(((RED, '+5V'), (BLK, 'GND'), (V12, '+12V (solo lámparas)'), (SDA, 'SDA (datos I²C)'), (SCL, 'SCL (reloj I²C)'),
                            (IR, 'Control remoto → 13'), (MP3, 'MP3 → 3 y 11'), (FAN, 'Ventilador → 9 y 10'),
                            (HUM, 'Humidificador → 7'), (SAB, 'Sable → 8'), (STR, 'Datos de la tira → P3'))):
    y = 254+i*34; a(f'<line x1="108" x2="158" y1="{y}" y2="{y}" stroke="{c}" stroke-width="8" stroke-linecap="round"/>'); t(176, y+6, n, 18)
dot(133, 640, BLK); t(176, 646, 'Con puntito: unidos', 18)
a(f'<path d="M108,684 H158" stroke="{RED}" stroke-width="7"/><path d="M133,664 V704" stroke="#fff" stroke-width="15"/><path d="M133,664 V704" stroke="{SDA}" stroke-width="7"/>')
t(176, 690, 'Sin puntito: solo se cruzan', 18); ask(133, 724, '?'); t(176, 730, 'Número: a confirmar, ver abajo', 18)
t(80, 790, 'SDA y SCL también están en A4 y A5:', 16, 400, GRY); t(80, 812, 'son los mismos pines.', 16, 400, GRY)

# ---- to confirm
rect(80, 1885, 860, 245, '#fffbe6', '#c79a00', 3, 12)
t(104, 1922, 'A confirmar antes de soldar', 23, 800)
for i, (n, h, s) in enumerate((
        ('1', 'Etapa de potencia:', 'el PCA9685 no puede con 12 V. Hace falta una llave (MOSFET de'),
        ('', '', 'canal N) por color. No figura en la lista de materiales.'),
        ('2', 'Cómo se alimenta el Uno:', 'acá, por el pin 5V. No enchufes el USB a la vez.'),
        ('3', 'Los 3 V del sable:', 'falta saber de dónde salen y cuánta corriente toma.'),
        ('', 'LED del humo:', 'está en la lista de materiales, pero ningún pin lo maneja: no está dibujado.'))):
    y = 1960 + i*37
    if n: ask(121, y-6, n)
    t(150, y, h, 17, 800); t(150 + (len(h)*8.7 + 14 if h else 0), y, s, 17)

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
