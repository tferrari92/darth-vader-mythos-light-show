"""Generates docs/schematic.svg, the electrical schematic.

Usage: python3 docs/schematic.py   (no dependencies)

Same net name = same wire (SDA, SCL, +5V, +12V, GND...).
Pins must match master/master.ino and attiny85/attiny85.ino.
"""
from pathlib import Path

W, H = 2000, 1500
o = []; a = o.append


def t(x, y, s, c='v', an='start'): a(f'<text class="{c}" x="{x}" y="{y}" text-anchor="{an}">{s}</text>')
def w(*p): a('<polyline class="w" points="' + ' '.join(f'{x},{y}' for x, y in p) + '"/>')
def dot(x, y): a(f'<circle class="d" cx="{x}" cy="{y}" r="3.8"/>')
def gnd(x, y):
    w((x, y), (x, y+12))
    for i, h in enumerate((12, 7.5, 3)): w((x-h, y+12+5*i), (x+h, y+12+5*i))
def pwr(x, y, n='+5V'):
    w((x, y), (x, y-12)); a(f'<path class="s" d="M{x-7},{y-10} L{x},{y-22} L{x+7},{y-10}"/>'); t(x, y-28, n, 'n', 'middle')
def net(x, y, n, side='r'):
    """Net label: flag whose tip touches (x, y)."""
    k = 1 if side == 'r' else -1; L = 14 + 8.2*len(n)
    a(f'<path class="l" d="M{x},{y} l{8*k},-10 h{L*k} v20 h{-L*k} Z"/>'); t(x + k*(8+L/2), y+4.5, n, 'n', 'middle')
def box(x, y, ww, h, ref, name, dash=False):
    a(f'<rect class="b" x="{x}" y="{y}" width="{ww}" height="{h}"' + (' stroke-dasharray="9 6"' if dash else '') + '/>')
    t(x, y-10, f'<tspan class="r">{ref}</tspan>  {name}')
def res(x, y, ref, val, L=60):
    a(f'<rect class="s" x="{x}" y="{y-9}" width="{L}" height="18"/>'); t(x+L/2, y-15, ref, 'r', 'middle'); t(x+L/2, y+25, val, 'v', 'middle')
def lpin(x, y, n, s=40): w((x-s, y), (x, y)); t(x+8, y+4, n, 'n'); return x-s, y
def rpin(x, y, n, s=40): w((x, y), (x+s, y)); t(x-8, y+4, n, 'n', 'end'); return x+s, y
def power(x, y5, yg, n5='VCC', ng='GND', s=40):
    pwr(*lpin(x, y5, n5, s)); gnd(*lpin(x, yg, ng, s))


a(f'<rect width="{W}" height="{H}" fill="#fff"/><rect class="s" x="20" y="20" width="{W-40}" height="{H-40}"/>')
t(45, 58, 'Darth Vader Mythos Light Show: esquema eléctrico', 'big')
t(45, 80, 'Mismo nombre = mismo cable. Línea de trazos = a confirmar.')

# ---- U1 Arduino Uno
box(150, 170, 220, 420, 'U1', 'Arduino Uno'); t(260, 390, 'ATmega328P, 5 V', 'v', 'middle')
power(150, 230, 550, '5V')
for y, p, n in ((200, 'SDA (A4)', 'SDA'), (235, 'SCL (A5)', 'SCL'), (285, 'D13', 'IR'), (325, 'D3 (RX)', 'MP3_TX'), (365, 'D11 (TX)', 'MP3_RX'),
                (415, 'D9 ~', 'FAN_A'), (450, 'D10 ~', 'FAN_B'), (500, 'D7', 'HUM'), (540, 'D8', 'SABLE')):
    net(*rpin(370, y, p), n)

# ---- U2 PCA9685
box(680, 170, 200, 300, 'U2', 'PCA9685, I²C 0x40')
net(*lpin(680, 200, 'SDA'), 'SDA', 'l'); net(*lpin(680, 235, 'SCL'), 'SCL', 'l'); power(680, 310, 400)
t(688, 444, 'V+, OE: sin conectar')
t(872, 204, 'CH0–CH3', 'n', 'end'); t(872, 264, 'CH4–CH7', 'n', 'end'); t(872, 324, 'CH8–CH11', 'n', 'end'); t(872, 384, 'CH12–CH15', 'n', 'end')
for y, s in ((200, 'LA1 adelante izquierda'), (260, 'LA2 atrás izquierda'), (320, 'LA3 atrás derecha'), (380, 'LA4 adelante derecha')):
    w((880, y), (930, y)); a(f'<path class="s" d="M900,{y+8} L910,{y-8}"/>'); t(912, y-10, '4', 'v'); t(938, y+4, s)
t(938, 408, 'En cada grupo: R, G, B, W')

# ---- power stage, one of 16
a('<rect class="z" x="1160" y="120" width="800" height="400"/>')
t(1180, 148, '<tspan class="r">Etapa de potencia, un canal de 16</tspan>  (a confirmar: no figura en la lista de materiales)')
net(1240, 380, 'CHn', 'l'); w((1240, 380), (1280, 380)); res(1280, 380, 'R1–R16', '220 Ω'); w((1340, 380), (1452, 380))
w((1390, 380), (1390, 405)); dot(1390, 380); a('<rect class="s" x="1381" y="405" width="18" height="42"/>'); w((1390, 447), (1390, 462)); gnd(1390, 462)
t(1374, 430, '10 kΩ', 'v', 'end')
# N-MOSFET
a('<path class="p" d="M1452,352 V404 M1462,348 V364 M1462,370 V386 M1462,392 V408"/>')
w((1462, 356), (1500, 356), (1500, 330)); w((1462, 400), (1500, 400), (1500, 462)); w((1462, 378), (1500, 378), (1500, 400)); dot(1500, 400)
a('<path class="f" d="M1464,378 l11,-6 v12 Z"/>'); gnd(1500, 462)
t(1516, 372, 'Q1–Q16', 'r'); t(1516, 390, 'MOSFET canal N,'); t(1516, 407, 'nivel lógico')
# LED
w((1500, 330), (1500, 270)); a('<path class="f" d="M1486,246 H1514 L1500,270 Z"/><path class="p" d="M1485,270 H1515"/>')
a('<path class="s" d="M1522,250 l14,-9 m-6,0 h6 v6 M1522,262 l14,-9 m-6,0 h6 v6"/>')
w((1500, 246), (1500, 214)); pwr(1500, 214, '+12V')
t(1552, 256, 'Un color de una lámpara'); t(1552, 273, '(ánodo común; la resistencia va en la lámpara)')
t(1700, 372, 'Por qué del lado del negativo:', 'n'); t(1700, 392, 'la lámpara es de ánodo común y'); t(1700, 409, 'el firmware usa más PWM = más'); t(1700, 426, 'brillo, sin invertir.')

# ---- U3 IR
box(150, 720, 160, 150, 'U3', 'Receptor IR')
pwr(*rpin(310, 750, '+')); net(*rpin(310, 795, 'S'), 'IR'); gnd(*rpin(310, 840, '−'))

# ---- U4 MP3
box(680, 640, 220, 230, 'U4', 'DY-SV5W, reproductor MP3')
net(*lpin(680, 680, 'TXD/IO0'), 'MP3_TX', 'l')
w((680, 725), (650, 725)); t(688, 729, 'RXD/IO1', 'n'); res(590, 725, 'R17', '1 kΩ (recom.)'); w((590, 725), (560, 725)); net(560, 725, 'MP3_RX', 'l')
pwr(*lpin(680, 800, '+5V', 30)); gnd(*lpin(680, 845, 'GND', 60))
t(890, 770, 'CON3 = ON', 'n', 'end'); t(890, 788, 'CON1, CON2 = OFF', 'n', 'end')
w((900, 690), (960, 690)); t(892, 694, 'Auxiliar', 'n', 'end'); a('<path class="s" d="M960,676 h14 l20,-16 v60 l-20,-16 h-14 Z"/>'); t(1004, 694, '<tspan class="r">LS1</tspan>  Parlante con amplificador')

# ---- supplies
def supply(x, y, ref, name, n):
    box(x, y, 150, 90, ref, name); xx, yy = rpin(x+150, y+25, '+'); pwr(xx, yy, n); gnd(*rpin(x+150, y+65, '−'))
supply(1240, 640, 'PS1', 'Fuente de 5 V', '+5V'); supply(1600, 640, 'PS2', 'Fuente de 12 V', '+12V')
t(1240, 778, 'Los GND de las dos fuentes van unidos. El +12V va solo a las lámparas.', 'n')
t(1240, 802, 'U1 se alimenta por el pin 5V (a confirmar): no enchufar el USB a la vez.')

# ---- optional
a('<rect class="z" x="45" y="925" width="1910" height="530"/>'); t(65, 952, '<tspan class="r">Opcionales</tspan>  (flags ENABLE_… en master.ino)')
# strip
box(200, 1010, 150, 170, 'U5', 'Digispark ATtiny85, I²C 0x23')
net(*lpin(200, 1035, 'P0 SDA'), 'SDA', 'l'); net(*lpin(200, 1070, 'P2 SCL'), 'SCL', 'l'); power(200, 1125, 1160, '5V', s=30)
w((350, 1070), (390, 1070)); t(342, 1074, 'P3', 'n', 'end'); res(390, 1070, 'R18', '330 Ω (recom.)'); w((450, 1070), (640, 1070))
box(640, 1035, 190, 160, 'LED1', 'Tira RGBW de 5 V, 55 LED')
t(648, 1074, 'DIN', 'n'); t(648, 1134, '5V', 'n'); t(648, 1174, 'GND', 'n')
w((640, 1130), (520, 1130)); w((640, 1170), (540, 1170)); pwr(520, 1130); gnd(540, 1170)
w((590, 1130), (590, 1145)); w((590, 1155), (590, 1170)); dot(590, 1130); dot(590, 1170)
a('<path class="p" d="M577,1145 H603 M577,1159 Q590,1151 603,1159"/>'); t(571, 1148, '+', 'r', 'middle')
t(560, 1222, '<tspan class="r">C1</tspan>  1000 µF, 10 V (recomendado)')
# fan
box(1010, 1010, 150, 170, 'U6', 'L9110, ventilador')
net(*lpin(1010, 1035, 'INA'), 'FAN_A', 'l'); net(*lpin(1010, 1070, 'INB'), 'FAN_B', 'l'); power(1010, 1125, 1160, s=30)
w((1160, 1050), (1230, 1050), (1230, 1068)); w((1160, 1140), (1230, 1140), (1230, 1112)); a('<circle class="s" cx="1230" cy="1090" r="22"/>'); t(1230, 1096, 'M', 'big', 'middle')
t(1262, 1086, 'M1', 'r'); t(1262, 1103, 'Ventilador')
# relays
def relay(x, y, ref, name, sig):
    box(x, y, 210, 150, ref, name); net(*lpin(x, y+25, 'IN'), sig, 'l'); power(x, y+80, y+120, s=30)
    for yy, n in ((y+30, 'NO'), (y+75, 'COM'), (y+120, 'NC')): t(x+202, yy+4, n, 'n', 'end')
    a(f'<path class="p" d="M{x+165},{y+75} L{x+130},{y+38}"/><circle class="d" cx="{x+165}" cy="{y+75}" r="3.8"/><circle class="s" cx="{x+128}" cy="{y+34}" r="4"/>')
relay(200, 1275, 'K1', 'Relé del humidificador', 'HUM')
w((410, 1350), (450, 1350)); pwr(450, 1350); w((410, 1305), (520, 1305))
box(520, 1285, 130, 90, 'HU1', 'Humidificador, 5 V'); t(528, 1309, '+', 'n'); t(528, 1359, '−', 'n'); w((520, 1355), (495, 1355)); gnd(495, 1355)
relay(1010, 1275, 'K2', 'Relé del sable', 'SABLE')
w((1220, 1350), (1260, 1350)); a('<rect class="b" x="1260" y="1332" width="120" height="36" stroke-dasharray="9 6"/>'); t(1320, 1355, '+3 V', 'n', 'middle')
t(1260, 1386, 'A confirmar: de dónde salen los'); t(1260, 1403, '3 V y cuánta corriente toma')
w((1220, 1305), (1440, 1305)); a('<path class="f" d="M1440,1291 V1319 L1464,1305 Z"/><path class="p" d="M1464,1290 V1320"/>'); w((1464, 1305), (1520, 1305)); gnd(1520, 1305)
t(1420, 1280, '<tspan class="r">LED2</tspan>  Filamento de 3 V')
t(1500, 1040, 'K1 y K2 se activan con nivel alto (HIGH).', 'n'); t(1500, 1062, 'Con módulos de nivel bajo, funcionan al revés.')
t(1500, 1096, 'El LED del humo de la lista de materiales'); t(1500, 1113, 'no tiene pin en el firmware: no está dibujado.')

SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="ti">
<title id="ti">Esquema eléctrico de Darth Vader Mythos Light Show</title>
<style>
text{{font-family:Helvetica,Arial,sans-serif;font-size:14px;fill:#222}}
.r{{font-weight:700;fill:#8a1c1c}}.n{{font-size:13px;font-weight:600;fill:#123c69}}.big{{font-size:20px;font-weight:700}}
.w,.s,.p{{fill:none;stroke-linejoin:round;stroke-linecap:round}}
.w{{stroke:#1c6b34;stroke-width:1.8}}.s{{stroke:#222;stroke-width:1.6}}.p{{stroke:#222;stroke-width:2.4}}
.b{{stroke:#222;stroke-width:2;fill:#fffbea}}.l{{stroke:#123c69;stroke-width:1.4;fill:#eaf2fb}}.z{{stroke:#999;stroke-width:1.4;fill:none;stroke-dasharray:9 6}}
.f{{fill:#222;stroke:#222;stroke-width:1.6}}.d{{fill:#1c6b34}}
</style>
''' + '\n'.join(o) + '\n</svg>\n'

if __name__ == '__main__':
    out = Path(__file__).with_suffix('.svg'); out.write_text(SVG, encoding='utf-8'); print(f'Done: {out}')
