
import sys
sys.path.insert(0, '.')
from schlib import Sch
from sexpr import dump

def pin(num, name, x, y, ang, length=2.54, etype='passive'):
    return f'''(pin {etype} line (at {x} {y} {ang}) (length {length})
      (name "{name}" (effects (font (size 1.1 1.1))))
      (number "{num}" (effects (font (size 0.95 0.95)))))'''

lmg_pins = []
for num, name, y in [("1","FLT",10.16),("2","DT",5.08),("12","EN",0.0),("13","IN",-5.08),("14","VDD",-10.16)]:
    lmg_pins.append(pin(num, name, -15.24, y, 0, etype='input' if num in ("12","13") else 'passive'))
lmg_pins.append(pin("7", "VIN", 0, 17.78, 270, etype='power_in'))
for num, name, y in [("10","HB",10.16),("11","HS",2.54),("5","SW",-5.08)]:
    lmg_pins.append(pin(num, name, 15.24, y, 180))
lmg_pins.append(pin("6", "PGND", 0, -17.78, 90, etype='power_in'))
lmg_pins.append(pin("15", "PGND", 0, -17.78, 90, etype='passive'))
lmg_pins.append(pin("17", "PGND", 0, -17.78, 90, etype='passive'))

LMG = f'''(symbol "Custom:LMG2104R044"
  (pin_names (offset 0.6))
  (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -12.7 16.5 0) (effects (font (size 1.4 1.4)) (justify left)))
  (property "Value" "LMG2104R044" (at 0 -21.0 0) (effects (font (size 1.3 1.3))))
  (symbol "LMG2104R044_0_1"
    (rectangle (start -12.7 15.24) (end 12.7 -15.24) (stroke (width 0.3) (type default)) (fill (type background)))
    (polyline (pts (xy 2.54 8.89) (xy 2.54 3.81) (xy 5.08 6.35) (xy 2.54 8.89)) (stroke (width 0.22) (type default)) (fill (type none)))
    (polyline (pts (xy 5.08 3.81) (xy 5.08 8.89)) (stroke (width 0.22) (type default)) (fill (type none)))
    (polyline (pts (xy 2.54 -2.54) (xy 2.54 -7.62) (xy 5.08 -5.08) (xy 2.54 -2.54)) (stroke (width 0.22) (type default)) (fill (type none)))
    (polyline (pts (xy 5.08 -7.62) (xy 5.08 -2.54)) (stroke (width 0.22) (type default)) (fill (type none)))
    (polyline (pts (xy 3.81 3.81) (xy 3.81 -2.54) (xy 7.62 0.635)) (stroke (width 0.22) (type default)) (fill (type none)))
  )
  (symbol "LMG2104R044_1_1"
    {chr(10).join(lmg_pins)}
  )
)'''

ina_pins = [
    pin("8", "+", -11.43, 2.54, 0, etype='input'),
    pin("1", "-", -11.43, -2.54, 0, etype='input'),
    pin("6", "VS", -2.54, 10.16, 270, etype='power_in'),
    pin("2", "GND", -2.54, -10.16, 90, etype='power_in'),
    pin("3", "REF2", 1.27, -10.16, 90),
    pin("7", "REF1", 3.81, -10.16, 90),
    pin("5", "OUT", 11.43, 0, 180, etype='output'),
]
INA = f'''(symbol "Custom:INA241A2"
  (pin_names (offset 0.6))
  (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 7.62 0) (effects (font (size 1.3 1.3))))
  (property "Value" "INA241A2" (at 0 -7.62 0) (effects (font (size 1.3 1.3))))
  (symbol "INA241A2_0_1"
    (polyline (pts (xy -8.89 6.35) (xy 8.89 0) (xy -8.89 -6.35) (xy -8.89 6.35)) (stroke (width 0.3) (type default)) (fill (type background)))
  )
  (symbol "INA241A2_1_1"
    {chr(10).join(ina_pins)}
  )
)'''

s = Sch("A3", "Steerable-Null Coil Cell Topology - One 4-Quadrant H-Bridge Channel (CH01, typical of CH01..CH16)")
R = s.load('Device', 'R'); C = s.load('Device', 'C'); L = s.load('Device', 'L')
P48 = s.load('power', '+48V'); P5 = s.load('power', '+5V'); GND = s.load('power', 'GND')
s.add_custom('Custom:LMG2104R044', LMG)
s.add_custom('Custom:INA241A2', INA)
s.add_custom('power:PGND', dump(s.libs[GND]).replace('"power:GND"', '"power:PGND"').replace('"GND"', '"PGND"').replace('GND_0_1', 'PGND_0_1').replace('GND_1_1', 'PGND_1_1'))
s.add_custom('power:5V_GAN_VDD', dump(s.libs[P5]).replace('"+5V"', '"5V_GAN_VDD"').replace('+5V_0_1', '5V_GAN_VDD_0_1').replace('+5V_1_1', '5V_GAN_VDD_1_1'))
s.add_custom('power:VREF_2V5', dump(s.libs[P5]).replace('"+5V"', '"VREF_2V5"').replace('+5V_0_1', 'VREF_2V5_0_1').replace('+5V_1_1', 'VREF_2V5_1_1'))
PG = 'power:PGND'

def P(ref, n): return s.pin(ref, n)
def top(ref):
    a, b = P(ref, 1), P(ref, 2); return a if a[1] < b[1] else b
def bot(ref):
    a, b = P(ref, 1), P(ref, 2); return a if a[1] > b[1] else b
def lft(ref):
    a, b = P(ref, 1), P(ref, 2); return a if a[0] < b[0] else b
def rgt(ref):
    a, b = P(ref, 1), P(ref, 2); return a if a[0] > b[0] else b

def place_clean(kind, ref, val, x, y, rot=0, mirror=None, rx=0, ry=-3.0, vx=0, vy=3.0, rj='center', vj='center', ref_rot=0):
    s.place(kind, ref, val, x, y, rot=rot, mirror=mirror, ref_at=(x+rx, y+ry), val_at=(x+vx, y+vy), ref_rot=ref_rot)
    if rj != 'center':
        s.items[-1] = s.items[-1].replace(f'(property "Reference" "{ref}" (at ', '__REF__', 1)
        a, b = s.items[-1].split('__REF__', 1)
        i = b.find(')))')
        s.items[-1] = a + f'(property "Reference" "{ref}" (at ' + b[:i+2] + f' (justify {rj})' + b[i+2:]
    if vj != 'center':
        s.items[-1] = s.items[-1].replace(f'(property "Value" "{val}" (at ', '__VAL__', 1)
        a, b = s.items[-1].split('__VAL__', 1)
        i = b.find(')))')
        s.items[-1] = a + f'(property "Value" "{val}" (at ' + b[:i+2] + f' (justify {vj})' + b[i+2:]

def vpart(kind, ref, val, x, ytop, side='right'):
    dx = 2.8 if side == 'right' else -2.8
    j = 'left' if side == 'right' else 'right'
    place_clean(kind, ref, val, x, ytop + 3.81, rot=0, rx=dx, ry=-1.1, vx=dx, vy=1.3, rj=j, vj=j)
    return top(ref), bot(ref)

def hpart(kind, ref, val, x, y, dy_ref=-2.6, dy_val=3.0):
    place_clean(kind, ref, val, x, y, rot=90, rx=0, ry=dy_ref, vx=0, vy=dy_val, rj='center', vj='center', ref_rot=90)
    return lft(ref), rgt(ref)

def gnd_below(pt, dy=2.54):
    s.wire(pt, (pt[0], pt[1] + dy))
    s.power(PG, pt[0], pt[1] + dy, show_value=True, val_at=(pt[0], pt[1] + dy + 3.6))

# ---------------- Main Layout ----------------
YRAIL = 35.56
UA = (116.84, 96.52)
UB = (302.26, 96.52)

place_clean('Custom:LMG2104R044', 'U1A', 'LMG2104R044', *UA, rx=-12.7, ry=-17.2, vx=12.7, vy=-17.2, rj='left', vj='right')
place_clean('Custom:LMG2104R044', 'U1B', 'LMG2104R044', *UB, mirror='y', rx=12.7, ry=-17.2, vx=-12.7, vy=-17.2, rj='right', vj='left')
YSW = P('U1A', 5)[1]  # 101.60

# +48V bus rail
s.wire((38.1, YRAIL), (381.0, YRAIL))
s.power(P48, 38.1, YRAIL, val_at=(38.1, YRAIL - 4.0))
for ref in ('U1A', 'U1B'):
    v = P(ref, 7)
    s.wire(v, (v[0], YRAIL))
    s.junction(v[0], YRAIL)

# Bus capacitors (widely spaced)
for ref, val, x, side in [
    ('C1_BUS',  '1uF 100V X7S',   53.34, 'right'),
    ('C1A_IN',  '100nF 100V X7R', 83.82, 'right'),
    ('C1B_IN',  '100nF 100V X7R', 335.28, 'left'),
    ('C1B_BUS', '1uF 100V X7S',   365.76, 'left'),
]:
    s.junction(x, YRAIL)
    t, b = vpart(C, ref, val, x, YRAIL + 5.08, side=side)
    s.wire((x, YRAIL), t)
    gnd_below(b, 2.54)

# PGND of drivers
for ref in ('U1A', 'U1B'):
    gnd_below(P(ref, 6), 3.81)

# Control pins on outer side (zero crossings, zero overlapping labels)
def ctrl(ref, sgn, side, prefix):
    flt = P(ref, 1); dt = P(ref, 2); en = P(ref, 12); inn = P(ref, 13); vdd = P(ref, 14)
    lab_rot = 0 if sgn > 0 else 180
    just = 'left' if sgn > 0 else 'right'

    # 1. FLT (top)
    xe = flt[0] + sgn * 17.78
    s.wire(flt, (xe, flt[1]))
    s.label(f'FLT_{side}', xe, flt[1], lab_rot, just)

    # 2. DT: jog up 2.54 mm, horizontal 20k resistor outward, then drop to PGND cleanly above EN
    ydt = dt[1] - 2.54
    x0 = dt[0] + sgn * 3.81
    cx = x0 + sgn * 10.16
    rl, rr = hpart(R, f'{prefix}_DT', '20k 1%', cx, ydt, dy_ref=-2.6, dy_val=2.8)
    near_r, far_r = (rr, rl) if sgn < 0 else (rl, rr)
    s.wire(dt, (x0, dt[1]), (x0, ydt), near_r)
    x_dt_gnd = far_r[0] + sgn * 3.81
    s.wire(far_r, (x_dt_gnd, ydt))
    gnd_below((x_dt_gnd, ydt), 2.54)

    # 3. EN: wire out 40.64 mm to label; pull-down at 12.70 mm out
    x_en_lab = en[0] + sgn * 40.64
    s.wire(en, (x_en_lab, en[1]))
    s.label(f'EN_{side}', x_en_lab, en[1], lab_rot, just)
    x_en_pd = en[0] + sgn * 12.70
    s.junction(x_en_pd, en[1])
    t, b = vpart(R, f'{prefix}_EN_PD', '10k 1%', x_en_pd, vdd[1] + 5.08, side='right' if sgn < 0 else 'left')
    s.wire((x_en_pd, en[1]), t)
    gnd_below(b, 2.54)

    # 4. PWM (IN): wire out 40.64 mm to label; pull-down at 30.48 mm out
    x_pw_lab = inn[0] + sgn * 40.64
    s.wire(inn, (x_pw_lab, inn[1]))
    s.label(f'PWM_{side}', x_pw_lab, inn[1], lab_rot, just)
    x_pw_pd = inn[0] + sgn * 30.48
    s.junction(x_pw_pd, inn[1])
    t2, b2 = vpart(R, f'{prefix}_PWM_PD', '10k 1%', x_pw_pd, vdd[1] + 5.08, side='left' if sgn < 0 else 'right')
    s.wire((x_pw_pd, inn[1]), t2)
    gnd_below(b2, 2.54)

    # 5. VDD: drop straight down at x = vdd[0]+sgn*3.81 to y = 137.16 (cleanly below EN/PWM pull-downs!)
    xv0 = vdd[0] + sgn * 3.81
    yv = 137.16
    xv_c1 = vdd[0] + sgn * 15.24
    xv_c2 = vdd[0] + sgn * 43.18
    xv_pwr = vdd[0] + sgn * 55.88
    s.wire(vdd, (xv0, vdd[1]), (xv0, yv), (xv_pwr, yv))
    s.wire((xv_pwr, yv), (xv_pwr, yv - 5.08))
    s.power('power:5V_GAN_VDD', xv_pwr, yv - 5.08, val_at=(xv_pwr, yv - 9.0))
    for xc, rr, val, cside in [
        (xv_c1, 'VDD1', '1uF 16V X7R',   'right' if sgn < 0 else 'left'),
        (xv_c2, 'VDD2', '100nF 16V X7R', 'left'  if sgn < 0 else 'right'),
    ]:
        s.junction(xc, yv)
        tc, bc = vpart(C, f'C1{side}_{rr}', val, xc, yv + 3.81, side=cside)
        s.wire((xc, yv), tc)
        gnd_below(bc, 2.54)

ctrl('U1A', -1, 'A', 'R1A')
ctrl('U1B', +1, 'B', 'R1B')

# Bootstrap (HB -> 10R -> 100nF -> HS)
def bootstrap(ref, sgn, side):
    hb = P(ref, 10); hs = P(ref, 11)
    cx = hb[0] + sgn * 8.89
    rl, rr = hpart(R, f'R1{side}_BS', '10R', cx, hb[1], dy_ref=-2.4, dy_val=-4.6)
    near_r, far_r = (rl, rr) if sgn > 0 else (rr, rl)
    s.wire(hb, near_r)
    xc = far_r[0] + sgn * 5.08
    s.wire(far_r, (xc, hb[1]))
    tc, bc = vpart(C, f'C1{side}_BS', '100nF 16V', xc, hb[1] + 1.27, side='right' if sgn > 0 else 'left')
    s.wire((xc, hb[1]), tc)
    s.wire(bc, (xc, hs[1]), hs)

bootstrap('U1A', +1, 'A')
bootstrap('U1B', -1, 'B')

# ---- Main Power Path: SWA -> L1 (118 uH 6L Coil) -> R1_SH (20 mOhm Kelvin) -> SWB ----
swa = P('U1A', 5); swb = P('U1B', 5)
LC = 190.50
cl, cr = hpart(L, 'L1', '118 uH 6L Coil', LC, YSW, dy_ref=-3.4, dy_val=4.0)
s.wire(swa, cl)

SHC = 231.14
shl, shr = hpart(R, 'R1_SH', '20mR 1% 1W', SHC, YSW, dy_ref=-2.8, dy_val=3.4)
s.wire(cr, shl)
s.wire(shr, swb)

# Switch-node snubbers (4.7R + 330pF C0G to PGND)
for x, side, tside in [(152.40, 'A', 'right'), (266.70, 'B', 'left')]:
    s.junction(x, YSW)
    t1, b1 = vpart(R, f'R1{side}_SN', '4.7R', x, YSW + 5.08, side=tside)
    s.wire((x, YSW), t1)
    t2, b2 = vpart(C, f'C1{side}_SN', '330pF C0G', x, b1[1] + 3.81, side=tside)
    s.wire(b1, t2)
    gnd_below(b2, 2.54)

# ---- INA241A2 Bidirectional Kelvin Current-Sense Stage ----
IC = (231.14, 157.48)
place_clean('Custom:INA241A2', 'U1_INA', 'INA241A2 (20 V/V)', *IC, rx=2.5, ry=-7.8, vx=2.5, vy=8.4, rj='left', vj='left')
ip = P('U1_INA', 8); im = P('U1_INA', 1)
XK1 = 213.36  # Kelvin + tap (coil side of R1_SH)
XK2 = 248.92  # Kelvin - tap (SWB side of R1_SH)
s.junction(XK1, YSW)
s.wire((XK1, YSW), (XK1, ip[1]), ip)

s.junction(XK2, YSW)
# Route Kelvin - cleanly below U1_INA and its VREF_2V5 symbol
s.wire((XK2, YSW), (XK2, 187.96), (208.28, 187.96), (208.28, im[1]), im)

# INA241A2 VS (+5V) + decoupling cap cleanly to upper-left of VS pin
vs = P('U1_INA', 6)  # (228.60, 147.32)
s.wire(vs, (vs[0], vs[1] - 17.78))
s.power(P5, vs[0], vs[1] - 17.78, val_at=(vs[0], vs[1] - 21.6))
y_vs_tap = vs[1] - 15.24  # 132.08
s.junction(vs[0], y_vs_tap)
x_vs_cap = 238.76
s.wire((vs[0], y_vs_tap), (x_vs_cap, y_vs_tap))
tc, bc = vpart(C, 'C1_INA_VS', '100nF 16V', x_vs_cap, y_vs_tap + 1.27, side='right')
s.wire((x_vs_cap, y_vs_tap), tc)
gnd_below(bc, 1.27)

# INA241A2 GND & VREF_2V5
gnd_below(P('U1_INA', 2), 3.81)
r1 = P('U1_INA', 3); r2 = P('U1_INA', 7)
s.wire(r1, (r1[0], r1[1] + 2.54))
s.wire(r2, (r2[0], r2[1] + 2.54))
s.wire((r1[0], r1[1] + 2.54), (r2[0], r2[1] + 2.54))
xm = (r1[0] + r2[0]) / 2
s.junction(xm, r1[1] + 2.54)
s.wire((xm, r1[1] + 2.54), (xm, r1[1] + 5.08))
s.power('power:VREF_2V5', xm, r1[1] + 5.08, rot=180, val_at=(xm, r1[1] + 9.4))

# Output 10 kHz anti-aliasing RC filter -> ADS7953
op = P('U1_INA', 5)  # (242.57, 157.48) -> crosses XK2=248.92 cleanly (perpendicular, no junction!)
cx = 264.16
rl, rr = hpart(R, 'R1_AA', '1.6k 1%', cx, op[1], dy_ref=-2.6, dy_val=3.0)
s.wire(op, rl)
xend = 294.64
s.wire(rr, (xend, op[1]))
xc = 276.86
s.junction(xc, op[1])
tc2, bc2 = vpart(C, 'C1_AA', '10nF C0G', xc, op[1] + 5.08, side='right')
s.wire((xc, op[1]), tc2)
gnd_below(bc2, 2.54)
s.label('ISNS_F', xend, op[1], 0, 'left')
s.text('10 kHz RC -> ADS7953', xend + 2.0, op[1] + 4.0, 1.35)

# ---- Clean Titles & Engineering Notes ----
s.text('COIL CELL TOPOLOGY -- ONE CHANNEL (CH01 SHOWN, IDENTICAL FOR CH01..CH16 ON EACH WALL)', 38.1, 16.51, 2.4, True)
s.text('Four-quadrant 3-level unipolar synchronous-buck H-bridge: independent PWM_A and PWM_B from RP2350B at 500 kHz (dI_pp = 0.21 A)', 38.1, 22.86, 1.55)
s.text('Phase A half-bridge', UA[0]-12.7, 69.85, 1.85, True)
s.text('Phase B half-bridge', UB[0]-12.7, 69.85, 1.85, True)
s.text('118 uH rounded-square 6L 2 oz planar coil', LC, 76.20, 1.45, True, 'bottom')
s.text('(60 turns, 1.221 ohm @ 25 C)', LC, 80.01, 1.35, False, 'bottom')
s.text('20 mOhm Kelvin shunt', SHC, 83.82, 1.40, True, 'bottom')
s.text('Kelvin sense', XK1 - 2.0, 129.54, 1.25, False, 'right bottom')
s.text('INA241A2 bidirectional current-sense amplifier (REF1 = REF2 = VREF_2V5 = 2.500 V midpoint)', 142.24, 198.12, 1.4)
s.text('FLT_A / FLT_B: open-drain fault outputs, each pulled up via 10k (RN_FLT) to +3V3 and read by TCA9535 I/O expanders.', 38.1, 208.28, 1.35)
s.text('PWM_A / PWM_B: independent 500 kHz PWM inputs from RP2350B (GPIO0..31); EN_A / EN_B: channel enables (10k safe-off pull-downs).', 38.1, 212.09, 1.35)
s.text('DT: 20k resistor sets ~20 ns dead time.  Bootstrap: 10R + 100nF (HB to HS).  Switch-node snubbers: 4.7R + 330pF C0G to PGND.', 38.1, 215.90, 1.35)
s.text('Local decoupling: 100nF 100V X7R at each VIN + 1uF 100V X7S bus caps; 1uF + 100nF 16V X7R on each 5V_GAN_VDD pin.', 38.1, 219.71, 1.35)

s.save('../../kicad/coil_cell_topology.kicad_sch')
print('saved ok')
