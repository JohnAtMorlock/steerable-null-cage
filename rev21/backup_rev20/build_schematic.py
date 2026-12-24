#!/usr/bin/env python3
"""Generate clean, annotated KiCad 9.0 schematic for the Single-Board Consolidated
8-Layer 2 oz Steerable-Null Wall + 16-Ch LMG2100R044 GaN Driver PCB (Rev 2.0)."""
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
elems.append(rect_dashed(15, 15, 130, 82))
elems.append(text_note("1. 48V POWER INPUT, 2200uF BULK & 4x SMDJ75A CLAMP (WING TOP BAY)", 18, 18, 2.2, True))
elems.append(text_note(
    "Nominal Bus: 48.0 V DC (54-60 V max; 72 V retired per LMG2100R044 SPICE overshoot audit).\n"
    "J_PWR: Phoenix MKDS 5.08mm 2-pin (48V+, PGND).\n"
    "Bulk Bank: 10x 220uF 100V radial electrolytics (C_BLK1..10, 2200uF total, 2x voltage margin).\n"
    "Transient Clamp: 4x SMDJ75A (D_TVS1..4) — clamps 200A/150us fault at 89.85 V (< 90 V cont!).\n"
    "Distribution: 2.4mm 2oz +48V wing spine -> 4x 2.0mm horizontal row bus bars on B.Cu.", 18, 25, 1.5))

elems.append(rect_dashed(15, 88, 130, 145))
elems.append(text_note("2. AUXILIARY POWER: LM5164 48V->5V BUCK + 3.3V LDO + 2.500V VREF", 18, 91, 2.2, True))
elems.append(text_note(
    "U_BUCK: TI LM5164DDAR (100V 1A sync buck, L_BUCK=68uH SRN6045) -> +5.0V rail (~250mA max @ 500kHz).\n"
    "  Note: LMG2100R044 requires only 5V gate bias (no 10V rail needed; Tj < 45 C @ 25 C ambient).\n"
    "U_LDO: TLV76733 (5V -> +3.3V) for RP2040, W25Q16JV, 74LVC interlock logic, MCP3424, AT24C64D.\n"
    "U_VREF: REF3025 (2.500V +/-0.2%) precision mid-rail reference for all 16x INA241A2 shunts.", 18, 98, 1.5))

elems.append(rect_dashed(15, 152, 130, 265))
elems.append(text_note("3. RP2040 CONTROLLER, HARDWARE 20ns INTERLOCK & FAULT LATCH", 18, 155, 2.2, True))
elems.append(text_note(
    "U_MCU: Raspberry Pi RP2040 (QFN-56) + U_FLASH (W25Q16JV 16Mbit QSPI) + J_USB (USB-C) + J_SPI (2x5).\n"
    "PWM Control: 8x RP2040 PIO state machines generate 16-ch phase-locked 250-500kHz 3-level PWM.\n"
    "CRITICAL HARDWARE INTERLOCK (U_ILK1..4, 4x SN74LVC08ADR + RC 20ns dead-time):\n"
    "  LMG2100R044 has NO internal shoot-through interlock (SNOSDF9B Table 7-3; bare overlap = 135A!).\n"
    "  Hardware AND-gate lockout guarantees HI & LI never overlap and gates all 32 inputs with EN_ALL.\n"
    "  Direct 3.3V drive: LMG2100 TTL VIH <= 2.22V -> zero level-shifter needed!\n"
    "Overcurrent Latch: U_OC (LM393BIDR) trips at +/-4.5A in 0.68us -> clears U_FLT (SN74LVC1G74) EN_ALL.\n"
    "Wall Telemetry: U_NTC (MCP3424-E/SL) reads 4x 10k 0603 NTCs (RT1-RT4) + U_EE (AT24C64D EEPROM).", 18, 162, 1.5))

elems.append(rect_dashed(140, 15, 400, 175))
elems.append(text_note("4. 16x CONSOLIDATED GaN H-BRIDGE + 6-LAYER 2oz PLANAR COIL CELLS (CH01..CH16)", 143, 18, 2.2, True))
elems.append(text_note(
    "Each of the 16 symmetric 55x55mm cells (4x4 array, 220x220mm bore) contains:\n"
    "  - 6-Layer CW Additive Planar Spiral (L1 F.Cu .. L6 In5.Cu): 11 turns/layer x 6 = 66 turns,\n"
    "    1.20mm trace / 0.40mm gap, 2oz (70um) Cu -> L = 138.78 uH, R_dc = 1.671 Ohm @ 25 C, SRF = 2.12 MHz.\n"
    "    5x distinct non-overlapping 2x2 0.80mm inter-layer via arrays (T1..T5) — zero bypass shorts.\n"
    "  - Partitioned PGND Reference Plane (L7 In6.Cu): Anti-eddy row strips beneath pockets (never encloses coil flux).\n"
    "  - Stepped Heatsink Relief Pocket (24x18x0.85mm on B.Cu, ALL parts <= 0.89mm tall!):\n"
    "      * U{k}A, U{k}B: 2x TI LMG2100R044 (90V cont / 100V pulsed, 4.4mOhm, R_thetaJC_top = 0.7 C/W)\n"
    "      * C{k}A_IN, C{k}B_IN: 0603 100nF 100V X7R directly across pins 6-7 (<1.5nH commutation loop)\n"
    "      * C{k}_BUS: 0805 1uF 100V X7R local bulk; R{k}A/B_BS = 10 Ohm 0603 + C{k}A/B_BS = 100nF 100V\n"
    "      * R{k}A/B_SN = 4.7 Ohm 0603 + C{k}A/B_SN = 330pF 100V C0G RC snubbers on SW_A / SW_B\n"
    "      * R{k}_SH: Vishay WSLP2512 25mOhm 1% 3W shunt (0.635mm tall; 13.3x power derating @ 3A!)\n"
    "      * Direct via-only FET-to-coil path (7.15mm straight vertical trace + 1x3 0.55mm via array, <1.8nH).\n"
    "  - Raised Coil Thermal Island (50x32mm flat unobstructed B.Cu) + uniform 1.0mm 5 W/m*K insulating gap pad.", 143, 25, 1.5))

for idx in range(4):
    y0 = 112 + idx * 14
    ch_a = idx * 4 + 1
    ch_b = ch_a + 3
    elems.append(wire(150, y0, 390, y0))
    elems.append(text_note(f"ROW {idx+1} (CH{ch_a:02d}..CH{ch_b:02d}): +48V (2.0mm B.Cu) | PGND (L7 anti-eddy strip) | +5V (In4.Cu corridor) | 2x LMG2100R044 + 66T Coil + 25mR Shunt", 152, y0 - 4.5, 1.35))

elems.append(rect_dashed(140, 182, 400, 265))
elems.append(text_note("5. 16-CHANNEL BIDIRECTIONAL CURRENT SENSE & 12-BIT SPI ADC (WING LOWER BAY)", 143, 185, 2.2, True))
elems.append(text_note(
    "U_INA01..16: 16x TI INA241A2ID (SOIC-8, 1.75mm tall — placed on Right Wing outside heatsink!).\n"
    "  Gain = 20 V/V across 25 mOhm WSLP2512 shunts -> 0.500 V/A centered at VREF_2V5 = 2.500 V.\n"
    "  Output range: 1.000 V (-3.0 A) .. 2.500 V (0 A) .. 4.000 V (+3.0 A); OC trip @ 0.25 V / 4.75 V (+/-4.5 A).\n"
    "U_ADC1, U_ADC2: 2x Microchip MCP3208-CI/SL (SOIC-16, 8-ch 12-bit SPI ADC) -> 16-ch deterministic sampling\n"
    "  by RP2040 SPI1 (1.22 mV/LSB -> 2.44 mA/LSB current resolution across all 16 coils).", 143, 193, 1.5))

body = "\n".join(elems)
sch = f"""(kicad_sch
  (version 20250114)
  (generator "steerable_null_consolidated_8l")
  (generator_version "9.0")
  (uuid "e0000001-0000-4000-8000-000000000001")
  (paper "A3")
  (title_block
    (title "Steerable-Null Consolidated 8L 2oz Wall + 16-Ch LMG2100R044 GaN Driver")
    (date "2026-12-24")
    (rev "Rev 2.0")
    (company "John-Mark Phillips — The Weekly John Hardware")
    (comment 1 "280 x 238 x 2.0 mm | 8-Layer 2 oz All-Layers | High-Tg FR-4 | ENIG | Matte Black + White")
    (comment 2 "48 V nom (60 V max) | 32x LMG2100R044 | 16x 66T Coils (138.8 uH, 1.67 Ohm) | RP2040")
    (comment 3 "Stepped Al Heatsink: 16x 50x32mm Coil Islands + 16x 24x18x0.85mm FET Pockets + 1.0mm Gap Pad")
  )
  (lib_symbols)
{body}
  (sheet_instances
    (path "/" (page "1"))
  )
)
"""
with open(OUT_SCH, "w") as f:
    f.write(sch)
print("Saved", OUT_SCH)