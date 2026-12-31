"""Generates docs/schematic.svg, the electrical schematic.

Usage: python3 docs/schematic.py   (no dependencies)

Same net name = same wire (SDA, SCL, +5V, V+, GND...).
Pins must match master/master.ino and accessory/accessory.ino.
"""
from pathlib import Path

W, H = 2000, 1720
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
t(45, 80, 'Mismo nombre = mismo cable.')

def fuse(x, y, ref, val, L=50):
    a(f'<rect class="s" x="{x}" y="{y-8}" width="{L}" height="16"/>'); w((x, y), (x+L, y)); t(x+L/2, y-14, ref, 'r', 'middle'); t(x+L/2, y+24, val, 'v', 'middle')


# ---- U1 Arduino Nano
box(150, 170, 220, 420, 'U1', 'Arduino Nano, caja principal'); t(158, 575, 'ATmega328P, 5 V')
power(150, 230, 540, '5V')
for y, p, n in ((200, 'A4 (SDA)', 'SDA'), (240, 'A5 (SCL)', 'SCL'), (295, 'D2', 'IR'), (335, 'D4', 'MP3_BUSY'), (375, 'D11 (TX)', 'MP3_RX')):
    net(*rpin(370, y, p), n)

# ---- U2 PCA9685
box(680, 170, 200, 300, 'U2', 'PCA9685, I²C 0x40')
net(*lpin(680, 200, 'SDA'), 'SDA', 'l'); net(*lpin(680, 235, 'SCL'), 'SCL', 'l'); power(680, 310, 400)
t(688, 432, 'OE: sin conectar'); w((760, 470), (760, 500)); t(752, 462, 'V+', 'n', 'middle'); w((760, 500), (740, 500)); net(740, 500, 'V+', 'l'); t(775, 504, 'por la bornera verde. Los CH ya traen 220 Ω')
t(872, 204, 'CH0–CH3', 'n', 'end'); t(872, 264, 'CH4–CH7', 'n', 'end'); t(872, 324, 'CH8–CH11', 'n', 'end'); t(872, 384, 'CH12–CH15', 'n', 'end')
for y, s in ((200, 'LA1 adelante izquierda'), (260, 'LA2 atrás izquierda'), (320, 'LA3 atrás derecha'), (380, 'LA4 adelante derecha')):
    w((880, y), (930, y)); a(f'<path class="s" d="M900,{y+8} L910,{y-8}"/>'); t(912, y-10, '4', 'v'); t(938, y+4, s)
t(938, 408, 'En cada grupo: R, G, B, W')

# ---- one lamp colour, x16
a('<rect class="z" x="1160" y="105" width="800" height="445"/><rect class="b" x="1385" y="235" width="300" height="250" stroke-dasharray="9 6"/>')
t(1180, 130, '<tspan class="r">Un color de una lámpara</tspan>  (se repite 16 veces: 4 lámparas × R, G, B, W)')
net(1240, 380, 'CHn', 'l'); w((1240, 380), (1290, 380)); w((1290, 380), (1350, 380))
w((1350, 380), (1405, 380)); res(1405, 380, 'Rb', '', 50); w((1455, 380), (1488, 380))
a('<path class="p" d="M1488,356 V404"/><circle class="s" cx="1502" cy="380" r="32"/><path class="s" d="M1488,370 L1520,350 M1488,390 L1520,410"/><path class="f" d="M1520,410 l-12,-2 l6,-9 Z"/>')
w((1520, 410), (1520, 510)); gnd(1520, 510); w((1520, 350), (1520, 312))
a('<rect class="s" x="1511" y="262" width="18" height="50"/>'); w((1520, 262), (1520, 222))
a('<path class="f" d="M1506,198 H1534 L1520,222 Z"/><path class="p" d="M1505,222 H1535"/><path class="s" d="M1542,202 l14,-9 m-6,0 h6 v6 M1542,214 l14,-9 m-6,0 h6 v6"/>')
w((1520, 198), (1520, 188)); pwr(1520, 188, 'V+')
t(1572, 206, 'LED de la lámpara, ánodo común (cable amarillo)')
t(1540, 284, 'R 30 Ω, G 18 Ω,'); t(1540, 301, 'B 15 Ω, W 12 Ω')
t(1546, 376, 'Q1–Q16', 'r'); t(1546, 394, 'tipo sin identificar')
t(1395, 474, 'Plaquita SK-001-A', 'n'); t(1700, 340, 'Es la plaquita original de la', 'v'); t(1700, 358, 'lámpara, sin su chip: ya trae'); t(1700, 376, 'Rb, Q y la resistencia del LED.')

# ---- U3 IR
box(150, 720, 160, 150, 'U3', 'Receptor IR')
pwr(*rpin(310, 750, '+')); net(*rpin(310, 795, 'S'), 'IR'); gnd(*rpin(310, 840, '−'))

# ---- U4 MP3
box(680, 640, 220, 230, 'U4', 'DY-SV5W, reproductor MP3')
net(*lpin(680, 680, 'BUSY'), 'MP3_BUSY', 'l')
w((680, 725), (650, 725)); t(688, 729, 'RXD/IO1', 'n'); dot(662, 725); w((662, 725), (662, 738)); a('<rect class="s" x="654" y="738" width="16" height="32"/>'); w((662, 770), (662, 774)); gnd(662, 774); t(648, 768, 'R2  2 kΩ', 'r', 'end'); res(590, 725, 'R1  1 kΩ', ''); w((590, 725), (560, 725)); net(560, 725, 'MP3_RX', 'l')
pwr(*lpin(680, 850, '+5V', 80)); gnd(*lpin(680, 805, 'GND', 18))
t(890, 760, 'CON3 = ON', 'n', 'end'); t(890, 778, 'CON1, CON2 = OFF', 'n', 'end')
w((900, 690), (960, 690)); t(892, 694, 'Auxiliar', 'n', 'end'); a('<path class="s" d="M960,676 h14 l20,-16 v60 l-20,-16 h-14 Z"/>'); t(1004, 694, '<tspan class="r">LS1</tspan>  Parlante')

# ---- supplies
def supply(x, y, ref, name, n):
    box(x, y, 150, 90, ref, name); xx, yy = rpin(x+150, y+25, '+'); pwr(xx, yy, n); gnd(*rpin(x+150, y+65, '−'))
box(1180, 640, 130, 110, 'PS1', 'Fuente de 5 V, 10 A'); xx, yy = rpin(1310, 675, '+', 30); gnd(*rpin(1310, 720, '−', 30))
w((1340, 675), (1400, 675)); dot(1400, 675); w((1400, 675), (1400, 663)); pwr(1400, 663, '+5V_F'); w((1400, 675), (1430, 675)); fuse(1430, 675, 'F1', '2 A'); w((1480, 675), (1560, 675)); dot(1560, 675); pwr(1560, 675)
w((1560, 675), (1620, 675)); a('<path class="f" d="M1620,661 V689 L1646,675 Z"/><path class="p" d="M1646,659 V691 M1646,659 h7 v6 M1646,691 h-7 v-6"/>'); w((1646, 675), (1740, 675)); pwr(1740, 675, 'V+')
t(1633, 645, 'D1', 'r', 'middle'); t(1633, 712, '1N5822 (Schottky)', 'v', 'middle')
t(1180, 800, '+5V_F: directo de la fuente. +5V: caja principal, después de F1. V+: lámparas, unos 4,6 V.', 'n')
t(1180, 824, 'Con la caja accesoria, F1 recibe +5V_P en lugar de +5V_F. Todos los GND van unidos.'); t(1180, 846, 'Los USB son para programar, con la fuente prendida.')

# ---- accessory box
a('<rect class="z" x="45" y="925" width="1910" height="750"/>'); t(65, 952, '<tspan class="r">Caja accesoria</tspan>  (opcional) y lo que se le enchufa')
box(200, 1010, 220, 330, 'U5', 'Arduino Nano, I²C 0x23')
net(*lpin(200, 1040, 'A4 (SDA)'), 'SDA', 'l'); net(*lpin(200, 1080, 'A5 (SCL)'), 'SCL', 'l'); pwr(*lpin(200, 1170, '5V'), '+5V_S'); gnd(*lpin(200, 1300, 'GND'))
for y, p, n in ((1040, 'D6', 'TIRA_DEL'), (1085, 'D7', 'TIRA_TRAS'), (1140, 'D4', 'VAPOR'), (1185, 'D9 ~', 'VENT'), (1230, 'D10 ~', 'SABLE'), (1290, 'D2', 'AGUA')): net(*rpin(420, y, p), n)
def strip(y, ref, name, sig, rref, v):
    net(720, y+30, sig, 'l'); res(720, y+30, rref, '330 Ω'); w((780, y+30), (950, y+30)); box(950, y, 200, 130, ref, name)
    t(958, y+34, 'DIN', 'n'); pwr(*lpin(950, y+75, '5V', 30), v); gnd(*lpin(950, y+108, 'GND', 30))
strip(1010, 'LED1', 'Tira delantera RGBW, 55 LED', 'TIRA_DEL', 'R3', '+5V_T')
w((1150, 1085), (1190, 1085)); w((1150, 1118), (1190, 1118)); w((1190, 1085), (1190, 1096)); w((1190, 1107), (1190, 1118)); a('<path class="p" d="M1177,1096 H1203 M1177,1110 Q1190,1102 1203,1110"/>'); t(1168, 1098, '+', 'r', 'middle'); t(1130, 1160, '<tspan class="r">C1</tspan>  1000 µF, 10 V o más')
strip(1220, 'LED3', 'Tira trasera WS2812B (fuego)', 'TIRA_TRAS', 'R4', '+5V_FG')
# low-side switches
def mosfet(x, y, ref, name, sig, v):
    box(x, y, 150, 130, ref, name); net(*lpin(x, y+25, 'TRIG'), sig, 'l'); gnd(*lpin(x, y+52, 'GND', 95)); pwr(*lpin(x, y+95, 'VIN+', 28), v); gnd(*lpin(x, y+118, 'VIN−', 28))
    t(x+142, y+99, 'OUT−', 'n', 'end'); w((x+150, y+95), (x+200, y+95))
for y, ref, name, sig, v, lref, load in ((1010, 'Q17', 'D4184', 'VAPOR', '+5V_FG', 'HU1', 'Placa de vapor'), (1220, 'Q18', 'D4184', 'VENT', '+5V_FG', 'M1', 'Ventilador, 5 V')):
    mosfet(1420, y, ref, name, sig, v); box(1660, y+20, 130, 90, lref, load); w((1620, y+95), (1660, y+95)); t(1668, y+99, '−', 'n'); w((1660, y+40), (1595, y+40)); pwr(1595, y+40, v); t(1668, y+44, '+', 'n')
mosfet(1420, 1430, 'Q19', 'D4184', 'SABLE', '+5V_S')
pwr(1620, 1450, '+5V_S'); w((1620, 1450), (1640, 1450)); res(1640, 1450, 'R5', 'a calcular'); w((1700, 1450), (1780, 1450), (1780, 1470)); a('<path class="f" d="M1766,1470 H1794 L1780,1494 Z"/><path class="p" d="M1765,1494 H1795"/>'); w((1780, 1494), (1780, 1525), (1620, 1525))
t(1808, 1480, '<tspan class="r">LED2</tspan>  Filamento'); t(1808, 1498, 'de 3 V (sable)')
t(1420, 1610, 'R5 es obligatoria: sale de medir la corriente del filamento a 3 V.')
t(1420, 1630, 'El − de cada carga va a OUT−, nunca a GND.')
# float switch
t(720, 1425, '<tspan class="r">S1</tspan>  Flotante de nivel (módulo fuego)'); net(780, 1470, 'AGUA', 'l'); w((780, 1470), (820, 1470)); a('<circle class="d" cx="820" cy="1470" r="3.8"/><circle class="s" cx="862" cy="1470" r="4"/><path class="p" d="M820,1470 L858,1452"/>'); w((866, 1470), (900, 1470)); gnd(900, 1470)
t(720, 1520, 'Cerrado = hay agua. Abierto o sin conectar = no sale vapor.')
# fuses
t(200, 1412, 'Fusibles. F5 sale por el conector de 4 pines y sigue a F1', 'n')
for i, (ref, val, n, what) in enumerate((('F2', '3 A', '+5V_T', 'tira delantera'), ('F3', '3 A', '+5V_FG', 'módulo fuego'), ('F4', '1 A', '+5V_S', 'sable y U5'), ('F5', '3 A', '+5V_P', 'a la caja principal'))):
    y = 1462 + 58*i; net(260, y, '+5V_F', 'l'); w((260, y), (290, y)); fuse(290, y, ref, val); w((340, y), (370, y)); net(370, y, n); t(460, y+5, what)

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
