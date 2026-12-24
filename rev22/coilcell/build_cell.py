
import sys
sys.path.insert(0, '.')
from schlib import Sch

def pin(num, name, x, y, ang, length=2.54, etype='passive', hide_name=False):
    hn = '' 
    return f'''(pin {etype} line (at {x} {y} {ang}) (length {length})
      (name "{name}" (effects (font (size 1.0 1.0)){hn}))
      (number "{num}" (effects (font (size 0.9 0.9)))))'''

# ---------------- LMG2104R044 symbol ----------------
lmg_pins = []
# left side: control pins
for num, name, y in [("1","FLT",7.62),("2","DT",5.08),("12","EN",0.0),("13","IN",-2.54),("14","VDD",-7.62)]:
    lmg_pins.append(pin(num, name, -15.24, y, 0, etype='input' if num in ("12","13") else 'passive'))
# top: VIN
lmg_pins.append(pin("7", "VIN", 0, 15.24, 270, etype='power_in'))
# right: HB, HS, SW
for num, name, y in [("10","HB",7.62),("11","HS",2.54),("5","SW",-5.08)]:
    lmg_pins.append(pin(num, name, 15.24, y, 180))
# bottom: PGND (pins 6, 15, 17 share one pin position -> pin 6 drawn, others stacked hidden)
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
    (polyline (pts (xy 5.08 6.35) (xy 7.62 6.35)) (stroke (width 0.254) (type default)) (fill (type none)))
    (polyline (pts (xy 6.35 6.35) (xy 6.35 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
    (polyline (pts (xy 5.08 -6.35) (xy 7.62 -6.35)) (stroke (width 0.254) (type default)) (fill (type none)))
    (polyline (pts (xy 6.35 -1.27) (xy 6.35 -6.35)) (stroke (width 0.254) (type default)) (fill (type none)))
    (polyline (pts (xy 6.35 0) (xy 10.16 0)) (stroke (width 0.254) (type default)) (fill (type none)))
  )
  (symbol "LMG2104R044_1_1"
    {chr(10).join(lmg_pins)}
  )
)'''

# ---------------- INA241A2 symbol (pin 4 = NC, not drawn) ----------------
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
R = s.load('Device', 'R')
C = s.load('Device', 'C')
L = s.load('Device', 'L')
P48 = s.load('power', '+48V')
P5 = s.load('power', '+5V')
GND = s.load('power', 'GND')
s.add_custom('Custom:LMG2104R044', LMG)
s.add_custom('Custom:INA241A2', INA)
# PGND symbol from GND renamed, and 5V_GAN_VDD from +5V
from sexpr import dump
g = s.libs[GND]
gsrc = dump(g).replace('"power:GND"', '"power:PGND"').replace('"GND"', '"PGND"').replace('GND_0_1', 'PGND_0_1').replace('GND_1_1', 'PGND_1_1')
s.add_custom('power:PGND', gsrc)
v = dump(s.libs[P5]).replace('"+5V"', '"5V_GAN_VDD"').replace('+5V_0_1', '5V_GAN_VDD_0_1').replace('+5V_1_1', '5V_GAN_VDD_1_1')
s.add_custom('power:5V_GAN_VDD', v)
VR = dump(s.libs[P5]).replace('"+5V"', '"VREF_2V5"').replace('+5V_0_1', 'VREF_2V5_0_1').replace('+5V_1_1', 'VREF_2V5_1_1')
s.add_custom('power:VREF_2V5', VR)

# ---------------- geometry ----------------
YTOP = 38.1
UA = (101.6, 88.9)
UB = (254.0, 88.9)
YSW = 88.9 + 5.08   # SW pin y
YHB = 88.9 - 7.62
YHS = 88.9 - 2.54

s.place('Custom:LMG2104R044', 'U1A', 'LMG2104R044', *UA, ref_at=(UA[0]-12.7, UA[1]-14.2), val_at=(UA[0], UA[1]+19.0))
s.place('Custom:LMG2104R044', 'U1B', 'LMG2104R044', *UB, mirror='y', ref_at=(UB[0]+12.7, UB[1]-14.2), val_at=(UB[0], UB[1]+19.0))

def P(ref, n): return s.pin(ref, n)

# +48V rail
s.wire((50.8, YTOP), (304.8, YTOP))
s.power(P48, 50.8, YTOP)
for ref, xc_in, xc_bus in [('U1A', 88.9, 78.74), ('U1B', 266.7, 276.86)]:
    vin = P(ref, 7)
    s.wire(vin, (vin[0], YTOP))
    s.junction(vin[0], YTOP)
# local VIN decoupling 100nF per half bridge + 1uF bus
caps = [('C1A_IN', '100nF 100V', 78.74), ('C1_BUS', '1uF 100V X7S', 68.58),
        ('C1B_IN', '100nF 100V', 276.86), ('C1B_BUS', '1uF 100V X7S', 287.02)]
for ref, val, x in caps:
    s.wire((x, YTOP), (x, 44.45))
    s.junction(x, YTOP)
    s.place(C, ref, val, x, 48.26, ref_at=(x+2.0, 47.0), val_at=(x+2.0, 49.5))
    s.wire((x, 52.07), (x, 55.88))
    s.power('power:PGND', x, 55.88)
# label the 100nF caps as X7R via value text already

# ground pins
for ref in ('U1A', 'U1B'):
    g = P(ref, 6)
    s.wire(g, (g[0], g[1] + 2.54))
    s.power('power:PGND', g[0], g[1] + 2.54)

# VDD pins
for ref, sgn, xcaps in [('U1A', -1, [63.5, 71.12]), ('U1B', +1, [284.48, 292.1])]:
    vdd = P(ref, 14)
    x_far = xcaps[-1] + sgn * 5.08
    s.wire(vdd, (x_far, vdd[1]))
    s.power('power:5V_GAN_VDD', x_far, vdd[1] - 5.08)
    s.wire((x_far, vdd[1]), (x_far, vdd[1] - 5.08))
    for i, (x, val, rr) in enumerate([(xcaps[0], '1uF 16V', 'VDD1'), (xcaps[1], '100nF 16V', 'VDD2')]):
        s.junction(x, vdd[1])
        s.wire((x, vdd[1]), (x, vdd[1] + 2.54))
        cref = ('C1A_' if ref == 'U1A' else 'C1B_') + rr
        s.place(C, cref, val, x, vdd[1] + 6.35, ref_at=(x + 2.2, vdd[1] + 5.3), val_at=(x + 2.2, vdd[1] + 7.6))
        s.wire((x, vdd[1] + 10.16), (x, vdd[1] + 12.7))
        s.power('power:PGND', x, vdd[1] + 12.7)

# control pins
def ctrl(ref, sgn, side):
    # sgn = -1 for left-facing pins (U1A), +1 for right-facing (U1B)
    flt = P(ref, 1); dt = P(ref, 2); en = P(ref, 12); inn = P(ref, 13)
    # FLT -> pull-up to +3V3 -> TCA9535
    xe = flt[0] + sgn * 7.62
    s.wire(flt, (xe, flt[1]))
    s.label(f'FLT_{side}', xe, flt[1], 0 if sgn > 0 else 180, 'left' if sgn > 0 else 'right')
    # DT resistor to PGND
    xd = dt[0] + sgn * 5.08
    s.wire(dt, (xd, dt[1]))
    # resistor vertical below
    xr = xd + sgn * 0.0
    s.wire((xd, dt[1]), (xd, dt[1] + 2.54))
    s.place(R, f'R1{side}_DT', '20k 1%', xd, dt[1] + 6.35, ref_at=(xd + sgn*2.0 + (0 if sgn>0 else -0.0), dt[1] + 5.6), val_at=(xd + sgn*2.0, dt[1] + 7.4))
    s.wire((xd, dt[1] + 10.16), (xd, dt[1] + 12.7))
    s.power('power:PGND', xd, dt[1] + 12.7)
    # EN
    xen = en[0] + sgn * 10.16
    s.wire(en, (xen, en[1]))
    s.label(f'EN_{side}', xen, en[1], 0 if sgn > 0 else 180, 'left' if sgn > 0 else 'right')
    # EN pull-down
    xpd = en[0] + sgn * 5.08
    s.junction(xpd, en[1])
    s.wire((xpd, en[1]), (xpd, en[1] + 2.54))
    s.place(R, f'R1{side}_EN_PD', '10k 1%', xpd, en[1] + 6.35, ref_at=(xpd + 2.0*sgn, en[1] + 5.4), val_at=(xpd + 2.0*sgn, en[1] + 7.3))
    s.wire((xpd, en[1] + 10.16), (xpd, en[1] + 12.7))
    s.power('power:PGND', xpd, en[1] + 12.7)
    # PWM IN
    xin = inn[0] + sgn * 10.16
    s.wire(inn, (xin, inn[1]))
    s.label(f'PWM_{side}', xin, inn[1], 0 if sgn > 0 else 180, 'left' if sgn > 0 else 'right')
    xpd2 = inn[0] + sgn * 5.08
    s.junction(xpd2, inn[1])
    s.wire((xpd2, inn[1]), (xpd2, inn[1] + 2.54))
    s.place(R, f'R1{side}_PWM_PD', '10k 1%', xpd2, inn[1] + 6.35, ref_at=(xpd2 + 2.0*sgn, inn[1] + 5.4), val_at=(xpd2 + 2.0*sgn, inn[1] + 7.3))
    s.wire((xpd2, inn[1] + 10.16), (xpd2, inn[1] + 12.7))
    s.power('power:PGND', xpd2, inn[1] + 12.7)

ctrl('U1A', -1, 'A')
ctrl('U1B', +1, 'B')

# bootstrap: HB -> 10R -> BS node -> 100nF -> HS
def bootstrap(ref, sgn, side):
    hb = P(ref, 10); hs = P(ref, 11)
    x1 = hb[0] + sgn * 5.08
    x2 = hb[0] + sgn * 12.7   # BS node / cap column
    s.wire(hb, (x1, hb[1]))
    s.place(R, f'R1{side}_BS', '10R', (x1 + x2) / 2, hb[1], rot=90, ref_at=((x1+x2)/2, hb[1] - 2.3), val_at=((x1+x2)/2, hb[1] - 4.3))
    s.wire((x2, hb[1]), (x2, hb[1] + 1.27))
    s.place(C, f'C1{side}_BS', '100nF 16V', x2, hb[1] + 5.08, ref_at=(x2 + sgn*2.2, hb[1] + 4.3), val_at=(x2 + sgn*2.2, hb[1] + 6.3))
    s.wire((x2, hb[1] + 8.89), (x2, hs[1]))
    s.wire((x2, hs[1]), hs)
bootstrap('U1A', +1, 'A')
bootstrap('U1B', -1, 'B')

# switch nodes, coil, shunt
swa = P('U1A', 5)
swb = P('U1B', 5)
XA_SN = 137.16     # snubber A tap
XL1 = 147.32       # coil pin 1 (left)
XL2 = 160.02       # coil pin 2 (right)
XK1 = 170.18       # kelvin sense left
XSH1 = 179.07      # shunt left terminal (pin1 top)
# shunt horizontal: rot 90, pins left/right
XSHC = 182.88
XSH2 = 186.69
XK2 = 193.04
XB_SN = 215.9
s.wire(swa, (XL1, YSW))
s.place(L, 'L1', '118 uH 6L Coil', (XL1 + XL2) / 2, YSW, rot=90, ref_at=((XL1+XL2)/2, YSW - 3.2), val_at=((XL1+XL2)/2, YSW + 4.2))
s.wire((XL2, YSW), (XSHC - 3.81, YSW))
s.place(R, 'R1_SH', '20mR 1% 1W', XSHC, YSW, rot=90, ref_at=(XSHC, YSW - 2.6), val_at=(XSHC, YSW + 3.0))
s.wire((XSHC + 3.81, YSW), swb)

# snubbers
for x, side, swnet_x in [(XA_SN, 'A', None), (XB_SN, 'B', None)]:
    s.junction(x, YSW)
    s.wire((x, YSW), (x, YSW + 3.81))
    s.place(R, f'R1{side}_SN', '4.7R', x, YSW + 7.62, ref_at=(x + 2.0, YSW + 6.8), val_at=(x + 2.0, YSW + 8.8))
    s.wire((x, YSW + 11.43), (x, YSW + 13.97))
    s.place(C, f'C1{side}_SN', '330pF C0G', x, YSW + 17.78, ref_at=(x + 2.0, YSW + 17.0), val_at=(x + 2.0, YSW + 19.0))
    s.wire((x, YSW + 21.59), (x, YSW + 24.13))
    s.power('power:PGND', x, YSW + 24.13)

# Kelvin sense to INA
INA_C = (181.61, 139.7)
s.place('Custom:INA241A2', 'U1_INA', 'INA241A2 (20 V/V)', *INA_C, ref_at=(INA_C[0] - 1.0, INA_C[1] - 7.0), val_at=(INA_C[0], INA_C[1] + 12.0))
ip = s.pin('U1_INA', 8)  # +
im = s.pin('U1_INA', 1)  # -
# + input senses coil side (XK1), - senses SWB side (XK2)
s.junction(XK1, YSW)
s.wire((XK1, YSW), (XK1, ip[1]), (ip[0], ip[1]))
s.junction(XK2, YSW)
s.wire((XK2, YSW), (XK2, im[1] + 5.08), (im[0] - 3.81, im[1] + 5.08), (im[0] - 3.81, im[1]), (im[0], im[1]))
# VS
vs = s.pin('U1_INA', 6)
s.wire(vs, (vs[0], vs[1] - 3.81))
s.power('power:+5V', vs[0], vs[1] - 3.81)
# VS bypass cap
xcb = vs[0] - 7.62
s.junction(vs[0], vs[1] - 2.54)
s.wire((vs[0], vs[1] - 2.54), (xcb, vs[1] - 2.54), (xcb, vs[1] - 1.27))
s.place(C, 'C1_INA_VS', '100nF 16V', xcb, vs[1] + 2.54, ref_at=(xcb - 2.2, vs[1] + 1.8), val_at=(xcb - 2.2, vs[1] + 3.6))
s.wire((xcb, vs[1] + 6.35), (xcb, vs[1] + 8.89))
s.power('power:PGND', xcb, vs[1] + 8.89)
# GND
gp = s.pin('U1_INA', 2)
s.wire(gp, (gp[0], gp[1] + 2.54))
s.power('power:PGND', gp[0], gp[1] + 2.54)
# REF pins to VREF_2V5
r1 = s.pin('U1_INA', 3); r2 = s.pin('U1_INA', 7)
s.wire(r1, (r1[0], r1[1] + 2.54))
s.wire(r2, (r2[0], r2[1] + 2.54))
s.wire((r1[0], r1[1] + 2.54), (r2[0], r2[1] + 2.54))
s.wire(((r1[0]+r2[0])/2, r1[1] + 2.54), ((r1[0]+r2[0])/2, r1[1] + 5.08))
s.junction((r1[0]+r2[0])/2, r1[1] + 2.54)
s.power('power:VREF_2V5', (r1[0]+r2[0])/2, r1[1] + 5.08, rot=180, val_at=((r1[0]+r2[0])/2, r1[1] + 9.2))
# output -> RC filter -> ADS7953
op = s.pin('U1_INA', 5)
xr = op[0] + 6.35
s.wire(op, (xr, op[1]))
s.place(R, 'R1_AA', '1.6k 1%', xr + 3.81, op[1], rot=90, ref_at=(xr + 3.81, op[1] - 2.4), val_at=(xr + 3.81, op[1] + 2.8))
xf = xr + 7.62 + 5.08
s.wire((xr + 7.62, op[1]), (xf + 7.62, op[1]))
xc = xr + 7.62 + 2.54
s.junction(xc, op[1])
s.wire((xc, op[1]), (xc, op[1] + 2.54))
s.place(C, 'C1_AA', '10nF C0G', xc, op[1] + 6.35, ref_at=(xc + 2.2, op[1] + 5.6), val_at=(xc + 2.2, op[1] + 7.6))
s.wire((xc, op[1] + 10.16), (xc, op[1] + 12.7))
s.power('power:PGND', xc, op[1] + 12.7)
s.label('ISNS_F', xf + 7.62, op[1], 0, 'left')
s.text('10 kHz RC -> ADS7953', xf + 7.62, op[1] + 3.0, 1.27, False, 'left bottom')

# annotations
s.text('COIL CELL TOPOLOGY - ONE CHANNEL (CH01 SHOWN, IDENTICAL FOR CH01..CH16 ON EACH WALL)', 50.8, 22.86, 2.54, True)
s.text('4-quadrant synchronous-buck H-bridge: Phase A driven with duty D, Phase B with 1 - D at 500 kHz; V_coil = V_bus x (2D - 1)', 50.8, 27.94, 1.6)
s.text('Phase A half-bridge', UA[0]-12.7, 66.04, 1.8, True)
s.text('Phase B half-bridge', UB[0]-6.0, 66.04, 1.8, True)
s.text('118 uH rounded-square 6L 2 oz planar coil, 60 turns, 1.221 ohm @ 25 C', 128.0, YSW - 8.0, 1.4, True)
s.text('20 mOhm Kelvin shunt', 172.0, YSW - 6.0, 1.4, True)
s.text('Kelvin sense', 171.0, YSW + 9.0, 1.2)
s.text('Bidirectional current-sense amplifier, REF1 = REF2 = VREF_2V5 (2.500 V midpoint)', 150.0, 160.0, 1.4)
s.text('FLT_A / FLT_B: open-drain fault outputs, 10k pull-up to +3V3 at RN_FLT -> TCA9535', 50.8, 168.0, 1.4)
s.text('PWM_A / PWM_B: 500 kHz single-PWM inputs from RP2040; EN_A / EN_B: channel enables (10k safe-off pull-downs)', 50.8, 171.5, 1.4)
s.text('DT: 20k dead-time resistor sets ~20 ns. Bootstrap: 10R + 100nF from HB to HS. Snubbers: 4.7R + 330pF C0G on each switch node.', 50.8, 175.0, 1.4)

s.save('../../kicad/coil_cell_topology.kicad_sch')
print('saved')
