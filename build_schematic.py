#!/usr/bin/env python3
"""Generate clean, annotated KiCad schematic for the Single-Board Consolidated
8-Layer 2 oz Steerable-Null Wall + 16-Ch LMG2104R044 GaN Driver PCB (Rev 2.2)."""
import os, uuid

OUT_SCH = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/steerable_null_consolidated_8l.kicad_sch"

def u():
    return str(uuid.uuid4())

def rect_dashed(x1, y1, x2, y2):
    return f"""  (polyline (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}) (xy {x1:.2f} {y2:.2f}) (xy {x1:.2f} {y1:.2f}))
    (stroke (width 0.25) (type dash) (color 40 70 110 1))
    (uuid "{u()}")
  )"""

def text_note(txt, x, y, size=2.0, bold=False):
    b_str = "(bold yes)" if bold else ""
    safe = txt.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f"""  (text "{safe}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)
    (effects (font (size {size:.2f} {size:.2f}) {b_str}) (justify left top))
    (uuid "{u()}")
  )"""

def wire(x1, y1, x2, y2):
    return f"""  (polyline (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))
    (stroke (width 0.30) (type solid) (color 30 90 140 1))
    (uuid "{u()}")
  )"""

elems = []

# Block 1: 48V Input Pi-Filter (500uF front - 2.2uH IHLP5050 - 500uF back), HF EMI Ceramics & 4x SMDJ58A
elems.append(rect_dashed(15, 15, 138, 86))
elems.append(text_note("1. 48V INPUT PI-FILTER (500uF - 2.2uH - 500uF), EMI CERAMICS & 4x TVS", 18, 18, 1.95, True))
elems.append(text_note(
    "Nominal Bus: 48.0 V DC (54 V max; 38 V UVLO / 56 V OVLO via RP2040 ADC0).\n"
    "J_PWR: Phoenix MKDS 5.08mm 2-pin (48V+, PGND) + 4x SMDJ58A TVS (D_TVS1..4).\n"
    "Input HF EMI Decoupling right at J_PWR: 10nF + 100nF + 1uF 100V X7R/X7S ceramics.\n"
    "Pi-Filter Stage: 5x 80SXV100M (500uF front, +48V_IN) -> L_PI (Vishay IHLP5050FDER2R2M01,\n"
    "  2.2uH, 4.2mOhm max DCR, 25A Irms, 33A Isat, 0.21W @ 7A) -> 5x 80SXV100M (500uF back, +48V)\n"
    "  + 100nF + 1uF 100V X7R bus ceramics. ngspice: -61.8 dB V / -122.8 dB I @ 500kHz, +1.96 dB peak.", 18, 25, 1.38))

# Block 2: Auxiliary Power, Full Local Decoupling & Rail LEDs
elems.append(rect_dashed(15, 90, 138, 152))
elems.append(text_note("2. AUX POWER (LM5164 / TLV76733 / REF3025) + FULL DECOUPLING + LEDs", 18, 93, 1.95, True))
elems.append(text_note(
    "U_BUCK: TI LM5164DDAR (100V 1A) tight hot-loop: 100nF 0603 + 4.7uF 1206 100V X7R @ VIN,\n"
    "  L_BUCK (68uH) abutting SW, 100nF BST, 2x 10uF + 100nF out -> +5.0V (~220mA).\n"
    "GaN Fail-Safe Load Switch: Q_VDD_EN (Si2301CDS PMOS) + Q_VDD_DRV (2N7002 NMOS) + 10k\n"
    "  EN_ALL PD + 470R bleed -> gates 5V_GAN_VDD to all 32x LMG2104 VDD (Hi-Z if RP2040 off!).\n"
    "  2x 10uF 16V out, 100k/31.6k 1% FB divider -> +5.0V gate/analog rail (~220mA max).\n"
    "U_LDO: TLV76733 (5V -> +3.3V) + 1uF in / 10uF out ceramic decoupling right at pins.\n"
    "U_VREF: REF3025 (2.500V +/-0.2%) + 100nF in / 1uF out ceramic decoupling right at pins.\n"
    "Indicator LEDs (0603, knockout silkscreen): 48V (Red), 5V (Amber), 3V3 (Green), DBG (Blue).", 18, 100, 1.38))

# Block 3: RP2040 + 12MHz Crystal, USB-B, ADS7953, 2x TCA9535, 4x TMP1075, Pull-Ups/Downs
elems.append(rect_dashed(15, 156, 138, 272))
elems.append(text_note("3. RP2040 + 12MHz XTAL, USB-B, ADS7953, 2x TCA9535, 4x TMP1075 & PULL-UPS", 18, 159, 1.9, True))
elems.append(text_note(
    "U_MCU: RP2040 (QFN-56) + 12MHz XTAL (Y_MCU + 2x 15pF C0G + 1k) + 6x 100nF IOVDD/USB/ADC\n"
    "  + 1uF VREG_IN + 1uF + 2x 100nF DVDD (1.1V) + 10k RUN & QSPI_SS pull-ups.\n"
    "U_FLASH (W25Q16JV) + 100nF | U_EE (AT24C64D, A0..A2=GND 0x50) + 100nF.\n"
    "J_USB: Full-size rugged USB-B (OST USB-B1HSxx) + 2x 27 Ohm 1% D+/D- series termination.\n"
    "U_ADC: ADS7953 (16-ch SPI) + 1uF/100nF VA, 100nF VBD, 1uF/100nF REFP, 10k ADC_CS_N PU.\n"
    "U_IOX1/2: 2x TCA9535 (0x20 A0..2=GND, 0x21 A0=3V3) + 100nF each + 8x 4x10k (32x) FLT\n"
    "  open-drain pull-ups + 10k nFAULT PU + 2x 4.7k I2C SDA/SCL pull-ups.\n"
    "U_TMP1..4: 4x TMP1075 (0.60mm, 0x48..0x4B strapped) + 4x 100nF 0402 (0.55mm) bypass caps.", 18, 166, 1.35))

# Block 4: 16x Consolidated LMG2104R044 GaN H-Bridge + Rounded-Square 6L 2oz Coils
elems.append(rect_dashed(145, 15, 405, 182))
elems.append(text_note("4. 16x LMG2104R044 GaN H-BRIDGE + ROUNDED-SQUARE 6L 2oz COILS (CH01..CH16)", 148, 18, 2.0, True))
elems.append(text_note(
    "Each of the 16 symmetric 55x55mm cells (4x4 array, 220x220mm bore) contains:\n"
    "  - Validated Rounded-Square 6L 2oz Optimum Coil (coil_6l_2oz_square_opt, L1..L6):\n"
    "    10T/layer x 6L = 60T, w=1.50mm, s=0.25mm, r_out=5.0mm -> r_min=1.5mm, OD=48.0mm,\n"
    "    L=116.29uH (FH) / 118.39uH (GH), R_dc=1.221 Ohm @ 25C, SRF=2.013 MHz, eta_B=7.916 uT/sqrt(W).\n"
    "  - Full H-Bridge: 2x TI LMG2104R044 (0.85mm, 100V, 4.4mOhm, Single-PWM + 20ns R_DT):\n"
    "    * Local 2x 100nF 100V + 1uF 100V bus caps, 1uF + 100nF 0402 VDD caps per FET, 100nF BST,\n"
    "      4.7R + 330pF C0G snubber, and 10k 0402 PWM/EN safe-off pull-downs (all <= 1.10mm tall).\n"
    "  - In-Pocket Current Sensing: 20mOhm 1206 1W shunt (<3mm Kelvin) + INA241A2 (20V/V, 1.10mm)\n"
    "    + 100nF 0402 VS bypass cap + 10kHz RC anti-aliasing filter (1.6k + 10nF C0G) -> ADS7953.", 148, 25, 1.38))

# Clean orthogonal block diagram inside Block 4
elems.append(wire(160, 130, 195, 130))
elems.append(text_note("+48V", 150, 127, 1.5, True))
elems.append(rect_dashed(195, 120, 240, 146))
elems.append(text_note("U_A LMG2104\nSingle-PWM\n10k PD + VDD", 198, 123, 1.3, True))
elems.append(wire(240, 132, 265, 132))
elems.append(rect_dashed(265, 120, 315, 146))
elems.append(text_note("RND-SQ 6L\n60T 116.3uH\n1.221 Ohm", 268, 123, 1.3, True))
elems.append(wire(315, 132, 338, 132))
elems.append(rect_dashed(338, 120, 398, 146))
elems.append(text_note("20mOhm 1206\n+ INA241 + 100n\n+ 10kHz RC", 341, 123, 1.3, True))
elems.append(wire(368, 146, 368, 160))
elems.append(wire(368, 160, 218, 160))
elems.append(text_note("Clean DC ISNS_F -> ADS7953 (Wing)   |   U_B LMG2104 completes H-Bridge", 195, 163, 1.4))

# Block 5: Thermal, Heatsink, Silkscreen & L7 PGND Architecture
elems.append(rect_dashed(145, 188, 405, 272))
elems.append(text_note("5. STEPPED COLD PLATE (1.30mm POCKET), L7 PGND TRIM & METROLOGY SILK", 148, 191, 2.0, True))
elems.append(text_note(
    "Stackup: 8-Layer 2oz All-Layers (2.0mm, High-Tg FR-4 Tg>=170C, ENIG, Matte Black / White Silk).\n"
    "  L1..L6 (F.Cu..In5.Cu): 6-Layer CW rounded-square coils (zero ground pour in coil bores).\n"
    "  L7 (In6.Cu): PGND copper zone TRIMMED strictly to 16x 24x18mm FET pockets + inter-row spine\n"
    "    + right wing (ZERO copper under active coil bores; zone-filled prior to Gerber export).\n"
    "  L8 (B.Cu): 16x Raised Coil Islands (50x32mm) + 16x FET Pockets (1.30mm cold-plate depth,\n"
    "    max part height 1.10mm) + 4x TMP1075 (0.60mm) + 4x 100nF 0402 (0.55mm) in corridors.\n"
    "Silkscreen: F.SilkS 5mm metrology grid + 4-edge 1/5/10mm metric ruler; B.SilkS 16x 50x50mm\n"
    "  coil boxes + native KiCad 10 knockout IC badges + scannable GitHub QR code.", 148, 198, 1.38))

# Inter-block orthogonal arrows
elems.append(wire(138, 50, 145, 50))
elems.append(wire(138, 120, 145, 120))
elems.append(wire(138, 214, 145, 214))

sch = f"""(kicad_sch
  (version 20250114)
  (generator "steerable_null_consolidated_8l_rev22")
  (generator_version "2.2")
  (uuid "e0000001-0000-4000-8000-000000000001")
  (paper "A3")
  (title_block
    (title "Steerable-Null Consolidated 8L 2oz Wall + 16-Ch LMG2104R044 GaN Driver")
    (date "2026-12-24")
    (rev "Rev 2.2")
    (company "John-Mark Phillips -- The Weekly John Hardware")
    (comment 1 "Single-Board 280x238x2.0mm 8L 2oz | Rounded-Square 60T Coils + 48V Pi-Filter + USB-B")
    (comment 2 "Full IC Decoupling + 12MHz XTAL + Pull-Ups/Downs | 32x LMG2104R044 | ADS7953 | 2x TCA9535 | 4x TMP1075")
  )
  (lib_symbols)
{chr(10).join(elems)}
  (sheet_instances
    (path "/" (page "1"))
  )
)
"""

os.makedirs(os.path.dirname(OUT_SCH), exist_ok=True)
with open(OUT_SCH, "w") as f:
    f.write(sch)
print(f"Wrote {OUT_SCH}")
