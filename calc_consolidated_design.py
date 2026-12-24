#!/usr/bin/env python3
"""Exact electrical, parasitic, and coupled thermal solver for the
Single-Board Consolidated 8-Layer 2 oz Steerable-Null Wall + 16-Ch LMG2104R044 GaN Driver PCB (Rev 2.1).
Uses the validated 6L 2 oz optimum coil (10T x 6L = 60 turns, w=1.50mm, s=0.25mm, L=120.41uH, R_dc=1.235 Ohm @ 25C).
"""
import json, math, os

OUT_DIR = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Board & Stackup (JLCPCB 8-Layer 2 oz All-Layers)
BOARD_W = 280.0
BOARD_H = 238.0
BOARD_T = 2.0
LAYERS = 8
COIL_LAYERS = 6
CU_OZ = 2.0
CU_UM = 70.0  # 2 oz = 70 um

# 2. Validated 6L 2 oz Coil Geometry (from magnetics_tool/coil_6l_2oz_opt.kicad_mod)
R_OUT = 24.0          # 48.0 mm outer square
TRACE_W = 1.50        # mm
TRACE_GAP = 0.25      # mm
PITCH = TRACE_W + TRACE_GAP  # 1.75 mm
TURNS_PER_LAYER = 10
TOTAL_TURNS = TURNS_PER_LAYER * COIL_LAYERS  # 60 turns
D_IN_MM = 13.5
COILS_PER_WALL = 16

RHO_25 = 1.724e-8
ALPHA_CU = 0.00393
L_COIL_UH = 120.41
R_COIL_25 = 1.235     # Validated 25 C DC resistance (1.592 Ohm @ 100 C)
R_COIL_85 = R_COIL_25 * (1.0 + ALPHA_CU * (85.0 - 25.0))
R_COIL_100 = 1.592    # Validated 100 C DC resistance
C_PAR_PF = 44.8
SRF_MHZ = 1.0 / (2.0 * math.pi * math.sqrt(L_COIL_UH * 1e-6 * C_PAR_PF * 1e-12)) / 1e6

# Approximate trace length & copper mass per coil
r0 = R_OUT - TRACE_W / 2.0
len_1layer_mm = sum(8.0 * (r0 - k * PITCH) for k in range(TURNS_PER_LAYER))
len_total_m = (len_1layer_mm * COIL_LAYERS) / 1000.0
A_TRACE_M2 = (TRACE_W * 1e-3) * (CU_UM * 1e-6)
MASS_CU_COIL_G = len_total_m * A_TRACE_M2 * 8960.0 * 1000.0

# 3. Stepped Heatsink + Uniform 1.0 mm Gap Pad Geometry (1 mm metric grid)
# Per 55x55 mm cell:
# - Raised Coil Island: 50 x 32 mm = 1600 mm^2 (unobstructed flat B.Cu over L1-L6 coil)
# - FET Relief Pocket: 24 x 18 mm, 1.30 mm deep (clears 1.1 mm INA241A2 VSSOP-8) with 0.85 mm raised pad islands for 0.85 mm LMG2104R044 top pads
ISLAND_W_MM, ISLAND_H_MM = 50.0, 32.0
POCKET_W_MM, POCKET_H_MM, POCKET_DEPTH_MM = 24.0, 18.0, 1.30
A_ISLAND_M2 = (ISLAND_W_MM * ISLAND_H_MM) * 1e-6  # 1.60e-3 m^2

T_AMB = 25.0
Z_COIL_CENTROID = 1.20e-3
K_FR4_EFF = 0.385
R_COIL_FR4 = Z_COIL_CENTROID / (K_FR4_EFF * A_ISLAND_M2)  # 1.948 C/W
K_TIM = 5.0
T_TIM_COMP = 0.85e-3
R_COIL_TIM = T_TIM_COMP / (K_TIM * A_ISLAND_M2)           # 0.106 C/W
R_COIL_TO_SINK = R_COIL_FR4 + R_COIL_TIM                  # 2.054 C/W

# LMG2104R044 dual-cooled thermal path (top pad seated on 0.85 mm island via 0.85 mm compressed TIM)
A_IC_TOP_EFF = 18.9e-6
R_IC_TOP_TIM = T_TIM_COMP / (K_TIM * A_IC_TOP_EFF)        # 9.00 C/W
R_IC_TOP_TOTAL = 0.70 + R_IC_TOP_TIM                      # 9.70 C/W
R_IC_BOT_TOTAL = 14.0
R_IC_TO_SINK = (R_IC_TOP_TOTAL * R_IC_BOT_TOTAL) / (R_IC_TOP_TOTAL + R_IC_BOT_TOTAL)  # 5.73 C/W

def solve_operating_point(i_rms, f_khz, v_bus, r_theta_sa):
    # LMG2104R044 switching + gate + Coss losses (faster 20 ns prop delay, slew-rate controlled)
    p_sw_72_500 = 0.760
    p_sw_ic = p_sw_72_500 * (f_khz / 500.0) * ((v_bus / 72.0) ** 2)
    # RC snubber loss per IC (330 pF)
    p_snub_ic = 330e-12 * (v_bus ** 2) * (f_khz * 1e3)
    # Shunt loss per channel: 20 mOhm 1206 WSLP1206 (1.0 W rated)
    p_shunt_ch = (i_rms ** 2) * 0.020
    # Aux wing loss (RP2040 + LM5164 + TLV76733 + ADS7953 + 2x TCA9535 + 4x TMP1075 + 16x INA241A2): ~1.8 W
    p_wing = 1.8

    t_coil = 50.0
    t_j = 50.0
    for _ in range(30):
        r_coil_t = R_COIL_25 * (1.0 + ALPHA_CU * (t_coil - 25.0))
        r_ds_t = 0.0044 * (1.0 + 0.0053 * (t_j - 25.0))
        p_coil_ch = (i_rms ** 2) * r_coil_t
        p_ic = (i_rms ** 2) * r_ds_t + p_sw_ic
        p_driver_wall = 32.0 * (p_ic + p_snub_ic) + 16.0 * p_shunt_ch + p_wing
        p_coils_wall = 16.0 * p_coil_ch
        p_wall_total = p_coils_wall + p_driver_wall
        t_sink = T_AMB + p_wall_total * r_theta_sa
        t_coil = t_sink + p_coil_ch * R_COIL_TO_SINK
        t_j = t_sink + p_ic * R_IC_TO_SINK

    return {
        "I_rms_A": i_rms,
        "f_sw_kHz": f_khz,
        "V_bus_V": v_bus,
        "R_theta_SA": r_theta_sa,
        "R_coil_hot_ohm": round(r_coil_t, 3),
        "P_coil_per_ch_W": round(p_coil_ch, 2),
        "P_coils_wall_W": round(p_coils_wall, 1),
        "P_ic_W": round(p_ic, 3),
        "P_snub_per_ic_W": round(p_snub_ic, 3),
        "P_driver_wall_W": round(p_driver_wall, 1),
        "P_wall_total_W": round(p_wall_total, 1),
        "T_sink_C": round(t_sink, 1),
        "T_J_FET_C": round(t_j, 1),
        "T_coil_C": round(t_coil, 1),
        "dT_coil_to_sink_C": round(t_coil - t_sink, 1),
        "dT_FET_to_sink_C": round(t_j - t_sink, 1),
        "FET_pass_100C": t_j <= 100.0,
        "Coil_pass_130C": t_coil <= 130.0,
    }

matrix = []
for i_rms, lbl in [(1.5, "1.50 A RMS (2x derated)"), (2.11, "2.11 A RMS (Nominal FFP)"), (3.0, "3.00 A DC (Peak Rated)")]:
    for r_sa, cool in [(0.15, "Forced Air (0.15 C/W)"), (0.25, "Moderate Air (0.25 C/W)"), (0.05, "Liquid Cold Plate (0.05 C/W)")]:
        for f_khz in [500, 250]:
            row = solve_operating_point(i_rms, f_khz, 48.0, r_sa)
            row["label"] = lbl
            row["cooling"] = cool
            matrix.append(row)

dI_500 = (48.0 * 0.25) / (L_COIL_UH * 1e-6 * 500e3)
dI_250 = (48.0 * 0.25) / (L_COIL_UH * 1e-6 * 250e3)
slew_48 = 48.0 / (L_COIL_UH * 1e-6) / 1e3  # A/ms

specs = {
    "project": "Steerable-Null Consolidated 8-Layer 2 oz Wall + 16-Ch LMG2104R044 GaN Driver PCB",
    "revision": "Rev 2.1 (Single-Board Consolidated)",
    "board": {
        "width_mm": BOARD_W, "height_mm": BOARD_H, "thickness_mm": BOARD_T,
        "layers": LAYERS, "coil_layers": COIL_LAYERS,
        "copper_oz": CU_OZ, "copper_um": CU_UM,
        "substrate": "High-Tg FR-4 (Tg >= 170 C, Shengyi S1000-2M / Isola 370HR)",
        "finish": "ENIG", "soldermask": "Matte Black", "silkscreen": "White (Blackout Human-Readable)",
        "active_bore_mm": [220.0, 220.0],
        "wing_x_mm": [232.0, 280.0],
        "mounting_holes_mm": [[4,4],[120,4],[236,4],[276,4],[4,234],[120,234],[236,234],[276,234]],
    },
    "power_stage": {
        "V_bus_nom_V": 48.0, "V_bus_max_V": 54.0,
        "V_bus_abs_max_FET_V": "100 V (LMG2104R044, TI SLVSM49A)",
        "f_sw_target_kHz": [250, 500],
        "dI_pp_48V_500kHz_A": round(dI_500, 3),
        "dI_pp_48V_250kHz_A": round(dI_250, 3),
        "slew_48V_A_per_ms": round(slew_48, 1),
        "half_bridge_ic": "TI LMG2104R044 (32x, RAR-17 VQFN 5.5x4.5x0.85 mm, 4.4 mOhm, R_thetaJC_top=0.7 C/W, $3.31 1ku)",
        "pwm_mode": "Single-PWM mode with resistor-programmable dead time (R_DT = 20 ns), 32 MCU PWM lines (halved from 64)",
        "protection": "Die-level V_DS cycle-by-cycle SCP, built-in shoot-through interlock, OTP + open-drain FLT -> 2x TCA9535 (32-bit I2C) + INT# wire-OR to RP2040 nFAULT",
        "uvlo_ovlo": "RP2040 ADC0..ADC2 (0.1% dividers on 48V, 5V, 3.3V) -> firmware UVLO (<38V) / OVLO (>56V) gating global EN_ALL",
        "R_bst_ohm": 10.0,
        "rc_snubber": "4.7 Ohm 0603 + 330 pF 100 V C0G 0603",
        "bulk_caps": "10x Panasonic 80SXV100M SMD aluminum polymer (100 uF, 80 V cont / 92 V surge, 10x12.6 mm, 1000 uF total)",
        "tvs_clamp": "4x SMDJ58A (58 V V_RWM, clamps severe 15-coil dump < 80 V cont)",
        "mcu": "RP2040 (QFN-56) + W25Q16JV + USB-C + SPI sync + 1x ADS7953 (16-ch 12-bit 1 MSPS SPI ADC) + 2x TCA9535 + 4x TMP1075",
        "current_sense": "In-pocket 16x WSLP1206 20 mOhm 1% 1 W (5.6x derated @ 3 A) + 16x INA241A2IDGKR (VSSOP-8, 1.1 mm) + 10 kHz RC filter (< 3 mm Kelvin traces)",
        "temp_sensors": "4x TI TMP1075NDRLR (SOT-563, 0.60 mm tall, I2C 0x48-0x4B) spaced across 4 board quadrants",
        "indicator_leds": "4x 0603 LEDs clearly silk-labeled: DBG, 3V3, 5V, 48V",
    },
    "coil": {
        "source": "magnetics_tool/coil_6l_2oz_opt.kicad_mod (validated 2.5D FVM + PEEC)",
        "turns_per_layer": TURNS_PER_LAYER, "total_turns": TOTAL_TURNS,
        "trace_w_mm": TRACE_W, "trace_gap_mm": TRACE_GAP,
        "d_in_mm": D_IN_MM, "od_mm": 48.0,
        "trace_len_total_m": round(len_total_m, 3),
        "mass_cu_per_coil_g": round(MASS_CU_COIL_G, 2),
        "mass_cu_per_wall_g": round(MASS_CU_COIL_G * COILS_PER_WALL, 1),
        "L_uH": L_COIL_UH, "C_par_pF": C_PAR_PF, "SRF_MHz": round(SRF_MHZ, 2),
        "R_dc_25C_ohm": R_COIL_25, "R_dc_85C_ohm": round(R_COIL_85, 3), "R_dc_100C_ohm": R_COIL_100,
    },
    "stepped_heatsink": {
        "coil_island_mm": [ISLAND_W_MM, ISLAND_H_MM],
        "fet_pocket_mm": [POCKET_W_MM, POCKET_H_MM],
        "fet_pocket_depth_mm": POCKET_DEPTH_MM,
        "gan_pad_island_depth_mm": 0.85,
        "gap_pad_spec": "1.0 mm uniform electrically insulating compliant gap pad, k = 5.0 W/m*K (15% compression -> 0.85 mm)",
        "R_coil_to_sink_C_per_W": round(R_COIL_TO_SINK, 3),
        "R_ic_to_sink_C_per_W": round(R_IC_TO_SINK, 3),
    },
    "thermal_matrix": matrix,
}

with open(os.path.join(OUT_DIR, "design_specs.json"), "w") as f:
    json.dump(specs, f, indent=2)

print("Rev 2.1 specs written.")
for r in matrix:
    if r["f_sw_kHz"] == 500 and r["R_theta_SA"] in (0.15, 0.05):
        print(f"  {r['label']:24s} | {r['cooling']:28s} | P_wall={r['P_wall_total_W']:5.1f}W | Tsink={r['T_sink_C']:4.1f}C | Tj={r['T_J_FET_C']:4.1f}C | Tcoil={r['T_coil_C']:4.1f}C")
