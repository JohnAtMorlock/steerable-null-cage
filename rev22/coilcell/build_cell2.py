
import sys
sys.path.insert(0, '.')
from schlib import Sch
from sexpr import dump

def pin(num, name, x, y, ang, length=2.54, etype='passive'):
    return f'''(pin {etype} line (at {x} {y} {ang}) (length {length})
      (name "{name}" (effects (font (size 1.0 1.0))))
      (number "{num}" (effects (font (size 0.9 0.9)))))'''

lmg_pins = []
for num, name, y in [("1","FLT",7.62),("2","DT",5.08),("12","EN",0.0),("13","IN",-2.54),("14","VDD",-7.62)]:
    lmg_pins.append(pin(num, name, -15.24, y, 0, etype='input' if num in ("12","13") else 'passive'))
lmg_pins.append(pin("7", "VIN", 0, 15.24, 270, etype='power_in'))
for num, name, y in [("10","HB",7.62),("11","HS",2.54),("5","SW",-5.08)]:
    lmg_pins.append(pin(num, name, 15.24, y, 180))
lmg_pins.append(pin("6", "PGND", 0, -15.24, 90, etype='power_in'))
lmg_pins.append(pin("15", "PGND", 0, -15.24, 90, etype='passive'))
lmg_pins.append(pin("17", "PGND", 0, -15.24, 90, etype='passive'))
LMG = f'''(symbol "Custom:LMG2104R044"
  (pin_names (offset 0.508))
  (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -12.7 13.97 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" "LMG2104R044" (at 0 -18.5 0) (effects (font (size 1.27 1.27))))
  (symbol "LMG2104R044_0_1"
    (rectangle (start -12.7 12.7) (end 12.7 -12.7) (stroke (width 0.254) (type default)) (fill (type background)))
    (polyline (pts (xy 3.81 7.62) (xy 3.81 2.54) (xy 6.35 5.08) (xy 3.81 7.62)) (stroke (width 0.2) (type default)) (fill (type none)))
    (polyline (pts (xy 6.35 2.54) (xy 6.35 7.62)) (stroke (width 0.2) (type default)) (fill (type none)))
    (polyline (pts (xy 3.81 -2.54) (xy 3.81 -7.62) (xy 6.35 -5.08) (xy 3.81 -2.54)) (stroke (width 0.2) (type default)) (fill (type none)))
    (polyline (pts (xy 6.35 -7.62) (xy 6.35 -2.54)) (stroke (width 0.2) (type default)) (fill (type none)))
    (polyline (pts (xy 5.08 2.54) (xy 5.08 -2.54) (xy 8.89 0)) (stroke (width 0.2) (type default)) (fill (type none)))
  )
  (symbol "LMG2104R044_1_1"
    {chr(10).join(lmg_pins)}
  )
)'''
ina_pins = [
    pin("8", "+", -10.16, 2.54, 0, etype='input'),
    pin("1", "-", -10.16, -2.54, 0, etype='input'),
    pin("6", "VS", -2.54, 8.89, 270, etype='power_in'),
    pin("2", "GND", -2.54, -8.89, 90, etype='power_in'),
    pin("3", "REF2", 1.27, -8.89, 90),
    pin("7", "REF1", 3.81, -8.89, 90),
    pin("5", "OUT", 10.16, 0, 180, etype='output'),
]
INA = f'''(symbol "Custom:INA241A2"
  (pin_names (offset 0.508))
  (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
  (property "Value" "INA241A2" (at 0 -6.35 0) (effects (font (size 1.27 1.27))))
  (symbol "INA241A2_0_1"
    (polyline (pts (xy -7.62 5.08) (xy 7.62 0) (xy -7.62 -5.08) (xy -7.62 5.08)) (stroke (width 0.254) (type default)) (fill (type background)))
  )
  (symbol "INA241A2_1_1"
    {chr(10).join(ina_pins)}
  )
)'''

s = Sch("A3", "Steerable-Null Coil Cell Topology - One 4-Quadrant H-Bridge Channel (CH01, typical of CH01..CH16)")
R = s.load('Device', 'R'); C = s.load('Device', 'C'); L = s.load('Device', 'L')
P48 = s.load('power', '+48V'); P5 = s.load('power', '+5V'); GND = s.load('power', 'GND')
FLG = s.load('power', 'PWR_FLAG')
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

def vpart(kind, ref, val, x, ytop, tx=2.0):
    """vertical 2-pin part whose top pin is at (x, ytop); text to the side offset tx"""
    s.place(kind, ref, val, x, ytop + 3.81, ref_at=(x + tx, ytop + 3.0) if tx > 0 else (x + tx, ytop + 3.0),
            val_at=(x + tx, ytop + 4.9))
    return top(ref), bot(ref)

def gnd_below(pt, dy=2.54):
    s.wire(pt, (pt[0], pt[1] + dy)); s.power(PG, pt[0], pt[1] + dy)

# ---------------- coordinates ----------------
YRAIL = 35.56
UA = (127.0, 101.6)
UB = (279.4, 101.6)
s.place('Custom:LMG2104R044', 'U1A', 'LMG2104R044', *UA, ref_at=(UA[0]-12.7, UA[1]-14.5), val_at=(UA[0]+12.7, UA[1]-14.5))
s.place('Custom:LMG2104R044', 'U1B', 'LMG2104R044', *UB, mirror='y', ref_at=(UB[0]+12.7, UB[1]-14.5), val_at=(UB[0]-12.7, UB[1]-14.5))
YSW = P('U1A', 5)[1]

# +48V rail
s.wire((45.72, YRAIL), (360.68, YRAIL))
s.power(P48, 45.72, YRAIL)
s.power(FLG, 50.8, YRAIL, rot=180)
for ref in ('U1A', 'U1B'):
    v = P(ref, 7); s.wire(v, (v[0], YRAIL)); s.junction(v[0], YRAIL)

# bus capacitors
for ref, val, x, tx in [('C1_BUS', '1uF 100V X7S', 63.5, 1.8), ('C1A_IN', '100nF 100V X7R', 73.66, 1.8),
                        ('C1B_IN', '100nF 100V X7R', 332.74, -1.8), ('C1B_BUS', '1uF 100V X7S', 342.9, -1.8)]:
    s.junction(x, YRAIL)
    t, b = vpart(C, ref, val, x, YRAIL + 5.08, tx)
    s.wire((x, YRAIL), t)
    gnd_below(b)

# PGND of drivers
for ref in ('U1A', 'U1B'):
    gnd_below(P(ref, 6), 3.81)

# VDD decoupling
def vdd(ref, sgn, xs, prefix):
    v = P(ref, 14)
    xrail = xs[-1] + sgn * 6.35
    s.wire(v, (xrail, v[1]))
    s.wire((xrail, v[1]), (xrail, v[1] - 5.08))
    s.power('power:5V_GAN_VDD', xrail, v[1] - 5.08)
    s.power(FLG, xrail + sgn * 5.08, v[1], rot=90 if sgn < 0 else 270)
    s.wire((xrail, v[1]), (xrail + sgn * 5.08, v[1]))
    for x, rr, val in [(xs[0], 'VDD1', '1uF 16V X7R'), (xs[1], 'VDD2', '100nF 16V X7R')]:
        s.junction(x, v[1])
        t, b = vpart(C, f'{prefix}_{rr}', val, x, v[1] + 3.81, sgn * 1.8 if False else 1.8)
        s.wire((x, v[1]), t)
        gnd_below(b)
vdd('U1A', -1, [86.36, 96.52], 'C1A')
vdd('U1B', +1, [309.88, 320.04], 'C1B')

# control pins on outer side
def ctrl(ref, sgn, side, prefix):
    flt = P(ref, 1); dt = P(ref, 2); en = P(ref, 12); inn = P(ref, 13)
    lab_rot = 0 if sgn > 0 else 180
    just = 'left' if sgn > 0 else 'right'
    # FLT
    xe = flt[0] + sgn * 8.89
    s.wire(flt, (xe, flt[1]))
    s.label(f'FLT_{side}', xe, flt[1], lab_rot, just)
    # DT: horizontal resistor outward then down to PGND
    x1 = dt[0] + sgn * 3.81
    s.wire(dt, (x1, dt[1]))
    cx = x1 + sgn * 3.81
    s.place(R, f'{prefix}_DT', '20k 1%', cx, dt[1], rot=90, ref_at=(cx, dt[1] - 2.2), val_at=(cx, dt[1] + 2.6))
    xo = cx + sgn * 3.81
    s.wire((cx + sgn * 3.81, dt[1]), (xo + sgn * 3.81, dt[1]), (xo + sgn * 3.81, dt[1] + 2.54))
    s.power(PG, xo + sgn * 3.81, dt[1] + 2.54)
    # EN and IN with pull-downs
    for pin_pt, nm, rr in [(en, f'EN_{side}', f'{prefix}_EN_PD'), (inn, f'PWM_{side}', f'{prefix}_PWM_PD')]:
        xl = pin_pt[0] + sgn * 17.78
        s.wire(pin_pt, (xl, pin_pt[1]))
        s.label(nm, xl, pin_pt[1], lab_rot, just)
        xpd = pin_pt[0] + sgn * 11.43
        s.junction(xpd, pin_pt[1])
        t, b = vpart(R, rr, '10k 1%', xpd, pin_pt[1] + 3.81, 1.8)
        s.wire((xpd, pin_pt[1]), t)
        gnd_below(b)
ctrl('U1A', -1, 'A', 'R1A')
ctrl('U1B', +1, 'B', 'R1B')

# bootstrap
def bootstrap(ref, sgn, prefix):
    hb = P(ref, 10); hs = P(ref, 11)
    x1 = hb[0] + sgn * 3.81
    s.wire(hb, (x1, hb[1]))
    cx = x1 + sgn * 3.81
    s.place(R, f'{prefix}_BS', '10R', cx, hb[1], rot=90, ref_at=(cx, hb[1] - 2.2), val_at=(cx, hb[1] - 4.2))
    x2 = cx + sgn * 3.81
    xc = x2 + sgn * 5.08
    s.wire((x2, hb[1]), (xc, hb[1]))
    t, b = vpart(C, f'{prefix}_BS', '100nF 16V', xc, hb[1] + 2.54, sgn * 1.8)
    s.wire((xc, hb[1]), t)
    s.wire(b, (xc, hs[1]), hs)
bootstrap('U1A', +1, 'C1A')
bootstrap('U1B', -1, 'C1B')

# ---- power path: SWA -> coil -> shunt -> SWB ----
swa = P('U1A', 5); swb = P('U1B', 5)
LC = 190.5
s.place(L, 'L1', '118 uH 6L Coil', LC, YSW, rot=90, ref_at=(LC, YSW - 3.0), val_at=(LC, YSW + 3.6))
cl, cr = lft('L1'), rgt('L1')
s.wire(swa, cl)
SHC = 218.44
s.place(R, 'R1_SH', '20mR 1% 1W', SHC, YSW, rot=90, ref_at=(SHC, YSW - 2.6), val_at=(SHC, YSW + 3.0))
shl, shr = lft('R1_SH'), rgt('R1_SH')
s.wire(cr, shl)
s.wire(shr, swb)

# snubbers
for x, prefix in [((swa[0] + cl[0]) / 2, 'A'), ((shr[0] + swb[0]) / 2, 'B')]:
    x = round(x / 1.27) * 1.27
    s.junction(x, YSW)
    t, b = vpart(R, f'R1{prefix}_SN', '4.7R', x, YSW + 5.08, 1.8)
    s.wire((x, YSW), t)
    t2, b2 = vpart(C, f'C1{prefix}_SN', '330pF C0G', x, b[1] + 3.81, 1.8)
    s.wire(b, t2)
    gnd_below(b2)

# ---- INA241A2 Kelvin sensing ----
IC = (218.44, 152.4)
s.place('Custom:INA241A2', 'U1_INA', 'INA241A2 (20 V/V)', *IC, ref_at=(IC[0]-4.0, IC[1]-6.6), val_at=(IC[0]+3.0, IC[1]+6.6))
ip = P('U1_INA', 8); im = P('U1_INA', 1)
XK1 = round(((cr[0] + shl[0]) / 2) / 1.27) * 1.27
XK2 = round(((shr[0] + swb[0]) / 2 + 8.89) / 1.27) * 1.27
s.junction(XK1, YSW)
s.wire((XK1, YSW), (XK1, ip[1]), ip)
s.junction(XK2, YSW)
yb = im[1] + 5.08
s.wire((XK2, YSW), (XK2, yb), (im[0] - 3.81, yb), (im[0] - 3.81, im[1]), im)
# VS
vs = P('U1_INA', 6)
s.wire(vs, (vs[0], vs[1] - 5.08))
s.power(P5, vs[0], vs[1] - 5.08)
s.power(FLG, vs[0] + 5.08, vs[1] - 2.54, rot=270)
s.wire((vs[0], vs[1] - 2.54), (vs[0] + 5.08, vs[1] - 2.54))
xcb = vs[0] - 8.89
s.junction(vs[0], vs[1] - 2.54)
t, b = vpart(C, 'C1_INA_VS', '100nF 16V X7R', xcb, vs[1] + 1.27, -1.8)
s.wire((vs[0], vs[1] - 2.54), (xcb, vs[1] - 2.54), t)
gnd_below(b)
gnd_below(P('U1_INA', 2), 3.81)
r1 = P('U1_INA', 3); r2 = P('U1_INA', 7)
s.wire(r1, (r1[0], r1[1] + 2.54)); s.wire(r2, (r2[0], r2[1] + 2.54))
s.wire((r1[0], r1[1] + 2.54), (r2[0], r2[1] + 2.54))
xm = (r1[0] + r2[0]) / 2
s.junction(xm, r1[1] + 2.54)
s.wire((xm, r1[1] + 2.54), (xm, r1[1] + 5.08))
s.power('power:VREF_2V5', xm, r1[1] + 5.08, rot=180, val_at=(xm, r1[1] + 9.4))
s.power(FLG, xm + 6.35, r1[1] + 2.54, rot=270)
s.wire((xm, r1[1] + 2.54), (xm + 6.35, r1[1] + 2.54))
# output RC
op = P('U1_INA', 5)
cx = op[0] + 7.62
s.wire(op, (cx - 3.81, op[1]))
s.place(R, 'R1_AA', '1.6k 1%', cx, op[1], rot=90, ref_at=(cx, op[1] - 2.3), val_at=(cx, op[1] + 2.8))
xe = cx + 3.81
xend = xe + 17.78
s.wire((xe, op[1]), (xend, op[1]))
xc = xe + 6.35
s.junction(xc, op[1])
t, b = vpart(C, 'C1_AA', '10nF C0G', xc, op[1] + 3.81, 1.8)
s.wire((xc, op[1]), t)
gnd_below(b)
s.label('ISNS_F', xend, op[1], 0, 'left')
s.text('10 kHz RC -> ADS7953', xend + 1.0, op[1] + 3.6, 1.27)

# annotations
s.text('COIL CELL TOPOLOGY - ONE CHANNEL (CH01 SHOWN, IDENTICAL FOR CH01..CH16 ON EACH WALL)', 45.72, 17.78, 2.54, True)
s.text('Four-quadrant synchronous-buck H-bridge: Phase A is driven with duty D and Phase B with 1 - D at 500 kHz, so V_coil = V_bus x (2D - 1)', 45.72, 22.86, 1.6)
s.text('Phase A half-bridge', UA[0]-10.16, 78.74, 1.8, True)
s.text('Phase B half-bridge', UB[0]-10.16, 78.74, 1.8, True)
s.text('118 uH rounded-square 6L 2 oz planar coil (60 turns, 1.221 ohm @ 25 C)', LC, YSW - 7.62, 1.5, True, 'bottom')
s.text('20 mOhm Kelvin', SHC, YSW - 6.6, 1.5, True, 'bottom')
s.text('Kelvin sense taps', XK1 - 1.27, YSW + 20.32, 1.2, False, 'right bottom')
s.text('INA241A2 bidirectional current-sense amplifier (REF1 = REF2 = VREF_2V5 = 2.500 V midpoint)', 160.02, 181.61, 1.4)
s.text('FLT_A / FLT_B: open-drain fault outputs, each with a 10k pull-up to +3V3 (RN_FLT) read by the TCA9535 expanders.', 45.72, 196.85, 1.4)
s.text('PWM_A / PWM_B: 500 kHz single-PWM inputs from the RP2040.  EN_A / EN_B: channel enables.  All four have 10k safe-off pull-downs to PGND.', 45.72, 200.66, 1.4)
s.text('DT: 20k resistor sets ~20 ns dead time.  Bootstrap supply: 10R + 100nF between HB and HS.  Switch-node snubbers: 4.7R + 330pF C0G.', 45.72, 204.47, 1.4)
s.text('Local decoupling: 100nF 100V X7R at each VIN plus 1uF 100V X7S bus capacitors; 1uF + 100nF 16V X7R on each 5V_GAN_VDD pin.', 45.72, 208.28, 1.4)

s.save('../../kicad/coil_cell_topology.kicad_sch')
print('saved', YSW, cl, cr, shl, shr, swa, swb)
