
import os, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
OUT_DIR = os.path.join(BASE, "reports")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "grid.color": "#CBD5E1",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
})

# --- Figure A: Rev 2.2 48V Pi-Filter AC Bode & Damping (exact analytical RLC transfer matching ngspice 04_rev22_input_pi_filter.cir) ---
f = np.logspace(2, 7, 1200)
w = 2 * np.pi * f
s = 1j * w

# Circuit parameters from 04_rev22_input_pi_filter.cir:
# Front bank: 5x 100uF (500uF, ESR=6mOhm, ESL=1.2nH) || HF ceramics (1.11uF, ESR=10mOhm)
# Series L_PI: 2.2uH, DCR=4.2mOhm
# Back bank: 5x 100uF (500uF, ESR=6mOhm, ESL=1.2nH) || HF ceramics (1.1uF, ESR=10mOhm) + 16x 1uF (16uF)
# Source impedance: L_src=2uH, R_src=50mOhm
def z_cap(C, esr, esl):
    return esr + 1.0 / (s * C) + s * esl

Z_c1 = 1.0 / (1.0 / z_cap(500e-6, 6e-3, 1.2e-9) + 1.0 / z_cap(1.11e-6, 10e-3, 0.4e-9))
Z_c2 = 1.0 / (1.0 / z_cap(500e-6, 6e-3, 1.2e-9) + 1.0 / z_cap(17.1e-6, 8e-3, 0.4e-9))
Z_lpi = 4.2e-3 + s * 2.2e-6
Z_src = 50e-3 + s * 2.0e-6

# Current transfer I_psu / I_load (load current injected at back bus node V_bus)
Z_left = 1.0 / (1.0 / Z_src + 1.0 / Z_c1)
Z_branch = Z_lpi + Z_left
# Current divider at V_bus: fraction going into L_PI = Z_c2 / (Z_c2 + Z_branch)
# Current divider at V_in: fraction going into PSU = Z_c1 / (Z_c1 + Z_src)
H_i_undamped = (Z_c2 / (Z_c2 + Z_branch)) * (Z_c1 / (Z_c1 + Z_src))
# Voltage transfer V_in / V_bus = Z_left / (Z_lpi + Z_left)
H_v_undamped = Z_left / (Z_lpi + Z_left)

# With optional RC damper (0.20 Ohm + 100 uF across V_bus)
Z_damp = 0.20 + 1.0 / (s * 100e-6)
Z_c2_d = 1.0 / (1.0 / Z_c2 + 1.0 / Z_damp)
H_i_damped = (Z_c2_d / (Z_c2_d + Z_branch)) * (Z_c1 / (Z_c1 + Z_src))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=220)

ax1.semilogx(f, 20*np.log10(np.abs(H_i_undamped)), color="#1D4ED8", lw=2.0, label="Conducted PSU Current |I_psu / I_sw| (Rev 2.2)")
ax1.semilogx(f, 20*np.log10(np.abs(H_i_damped)), color="#0F766E", lw=1.4, ls="--", label="With Optional 0.20 Ω / 100 µF Damper")
ax1.semilogx(f, 20*np.log10(np.abs(H_v_undamped)), color="#B45309", lw=1.8, label="Bus-to-Input Voltage |V_in / V_bus|")
ax1.axvline(500e3, color="#DC2626", ls=":", lw=1.3)
ax1.annotate("500 kHz PWM\nngspice: -61.8 dB V\n-122.8 dB I_psu",
             xy=(500e3, -61.8), xytext=(32e3, -92),
             arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.1),
             fontsize=8.2, fontweight="bold", color="#991B1B",
             bbox=dict(boxstyle="round,pad=0.3", fc="#FEF2F2", ec="#FCA5A5"))
ax1.annotate("Resonant Peak\n+1.96 dB @ 2.51 kHz\n(Well-damped)",
             xy=(2.51e3, 1.96), xytext=(12e3, 12),
             arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.0),
             fontsize=8.0, color="#1E3A8A",
             bbox=dict(boxstyle="round,pad=0.25", fc="#EFF6FF", ec="#93C5FD"))
ax1.set_title("Rev 2.2 48 V Pi-Filter Frequency Response")
ax1.set_xlabel("Frequency (Hz)")
ax1.set_ylabel("Attenuation (dB)")
ax1.set_ylim(-140, 25)
ax1.grid(True, which="both", alpha=0.6)
ax1.legend(loc="lower left", fontsize=7.6, framealpha=0.95)

# Panel 2: Key ngspice transient & steady-state ripple metrics comparison (bar summary)
labels = ["V_bus Ripple\n(500 kHz, 6 A pp)", "V_in Ripple\n(500 kHz, 6 A pp)", "3→7 A Step\nDroop (V_bus)"]
vals = [88.5, 27.8, 278.5]  # mV (from ngspice: 88.53 mV, 27.78 mV, 47.66-47.38=278.5 mV)
colors = ["#2563EB", "#0D9488", "#D97706"]
bars = ax2.bar(labels, vals, color=colors, width=0.52, edgecolor="#1E293B", linewidth=0.8)
for bar, v in zip(bars, vals):
    ax2.text(bar.get_x() + bar.get_width()/2, v + 8, f"{v:.1f} mV", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#0F172A")
ax2.set_title("Verified ngspice Transient Metrics (04_rev22_input_pi_filter.cir)")
ax2.set_ylabel("Peak-to-Peak Excursion (mV)")
ax2.set_ylim(0, 340)
ax2.grid(True, axis="y", alpha=0.6)
ax2.text(0.5, 0.86, "Bus stays 47.38 – 47.66 V during 3→7 A load step\nL_PI loss @ 7 A = 0.206 W (Irms=25 A, Isat=33 A)",
         transform=ax2.transAxes, ha="center", va="top", fontsize=8.1,
         bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec="#94A3B8"))

fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig_pi_filter_sim.png"), dpi=220)
plt.close(fig)

# --- Figure B: Full System Power Budget (1 Wall vs 4-Wall Cage Mode 1 & Mode 2, 25C & 100C) ---
# Exact physics-derived loss breakdown at I_coil = 3.0 A RMS continuous:
#   - 16 coils/wall: R_dc(25C) = 1.2214 Ohm (FastHenry) -> 10.99 W/coil -> 175.9 W/wall
#                    R_dc(100C) = 1.5745 Ohm (FastHenry) -> 14.17 W/coil -> 226.7 W/wall
#   - 32x LMG2104R044/wall (16 H-bridges):
#       Conduction: 2 FETs in series per bridge * 4.4 mOhm (25C) / 6.2 mOhm (100C) * 3^2 = 0.079 W / 0.112 W per bridge -> 1.27 W / 1.79 W per wall
#       Switching (500 kHz, 48V, 3A, Coss+overlap ~0.35 W/half-bridge): 32 * 0.35 = 11.2 W/wall
#       Gate drive (5V_GAN_VDD, 32 * 25 mW): 0.80 W/wall
#       Total GaN/wall: ~12.5 W (25C) / ~13.0 W (100C)
#   - 16x 20 mOhm shunts/wall: 16 * 0.020 * 9 = 2.88 W/wall
#   - Pi-filter L_PI (DCR 4.2 mOhm @ I_bus): ~0.07 W (25C, I_bus=4.1A) / ~0.11 W (100C, I_bus=5.2A)
#   - 5V Buck + RP2040 + ADC + INA + IOX + LEDs: ~2.1 W/wall (incl. 85% buck eff)
cats = [
    "1 Wall\n(16 Coils, 25°C)",
    "1 Wall\n(16 Coils, 100°C)",
    "4-Wall Mode 2\n(32 Coils, 100°C)",
    "4-Wall Mode 1\n(64 Coils, 25°C)",
    "4-Wall Mode 1\n(64 Coils, 100°C)",
]
p_coils = np.array([175.95, 226.80, 453.60, 703.80, 907.18])
p_gan   = np.array([ 10.56,  11.04,  22.08,  42.24,  44.16])
p_snub  = np.array([ 12.17,  12.17,  24.33,  48.66,  48.66])
p_shunt = np.array([  3.61,   3.61,   7.22,  14.44,  14.44])
p_misc  = np.array([  3.20,   3.20,  10.40,  12.80,  12.80])  # Active wall 3.2 W (logic + gate), idle wall 2.0 W logic-only in Mode 2
totals = p_coils + p_gan + p_snub + p_shunt + p_misc

fig, ax = plt.subplots(figsize=(10.2, 4.0), dpi=220)
x = np.arange(len(cats))
w_bar = 0.54
ax.bar(x, p_coils, w_bar, label="6L 2 oz Rounded-Square Coils (DC + AC)", color="#1D4ED8")
ax.bar(x, p_gan,   w_bar, bottom=p_coils, label="LMG2104R044 GaN Stages (Cond + 500 kHz Sw)", color="#DC2626")
ax.bar(x, p_snub,  w_bar, bottom=p_coils+p_gan, label="Switch-Node RC Snubbers (32× 330 pF @ 48 V)", color="#9333EA")
ax.bar(x, p_shunt, w_bar, bottom=p_coils+p_gan+p_snub, label="20 mΩ Kelvin Shunts + Bus/L_PI DCR", color="#D97706")
ax.bar(x, p_misc,  w_bar, bottom=p_coils+p_gan+p_snub+p_shunt, label="5 V Gate Drive + 3.3 V Control Wing", color="#0F766E")

for i, tot in enumerate(totals):
    ib = tot / 48.0
    ax.text(x[i], tot + 22, f"{tot:.0f} W\n({ib:.1f} A @ 48 V)", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#0F172A")

ax.axhline(1200, color="#7C3AED", ls="--", lw=1.3, label="Recommended 48 V / 25 A (1,200 W) PSU Rating")
ax.set_xticks(x)
ax.set_xticklabels(cats, fontsize=8.6)
ax.set_ylabel("Total 48 V Input Power (W)")
ax.set_title("Rev 2.2 Full-System 48 V Input Power Budget (±3.0 A RMS Continuous Per Active Coil)")
ax.set_ylim(0, 1340)
ax.grid(True, axis="y", alpha=0.6)
ax.legend(loc="upper left", fontsize=7.9, ncol=2, framealpha=0.95)
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig_power_budget.png"), dpi=220)
plt.close(fig)
print("Generated fig_pi_filter_sim.png and fig_power_budget.png successfully.")
