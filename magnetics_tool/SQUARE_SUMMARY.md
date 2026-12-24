# Steerable-Null Consolidated 8L 2 oz Wall+Driver — Rounded-Square 6L 2 oz Planar Coil Optimization & Validation

**Generated with:** `kicad-pcb-magnetics` (`planar_engine` v0.5.0), `FastHenry 3.0.1`, `kicad-current-density` (2.5D FVM), and `kicad-cli 10.0.8`
**Copper Standard:** IEC 60028 100% IACS (`rho_20 = 1.7241e-8 Ohm*m`, `sigma_20 = 5.8e7 S/m`, `alpha = 0.00393 /C`, `2 oz = 70.0 um`)
**Thermal Standard:** `25 C` ambient, `<= 100 C` ceiling, `2x` safety factor (`6.0 A` check)
**Note:** All existing sharp-square `coil_6l_2oz_opt*` files in this folder remain completely untouched for side-by-side comparison.

---

## 1. Important Clarification & Heatsink-Island Envelope Check

1. **Shape clarification on the previous `7.860 uT/sqrt(W)` reference:**
   - The earlier `coil_6l_2oz_opt` design (`10T x 6L = 60T`, `w = 1.50 mm`, `s = 0.25 mm`, `eta_B(110 mm) = 7.860 uT/sqrt(W)`) was a **sharp-corner rectangular (square) spiral**, **not** a circular spiral.
   - A **true circular** `6L 2 oz` coil of the same `OD = 48.0 mm` (`10T x 6L`, `w = 1.50 mm`, `s = 0.25 mm`) achieves `eta_B(110 mm) = 6.972 uT/sqrt(W)` (and even an unconstrained `8T` circular coil with `s = 0.20 mm` caps at `7.139 uT/sqrt(W)`).
   - Switching from **true circular** to our new **concentric rounded-square optimum** (`r_out = 5.0 mm`, `r_min = 1.50 mm`) delivers **`+13.53%` higher `B/sqrt(W)` efficiency (`-22.4%` copper heat at identical bore field)** — AND beats the existing sharp-corner square by an additional **`+0.71%` (`-1.4%` heat at equal field, `-2.9%` lower `R_dc`, `-8.4%` lower 500 kHz `R_ac`, and `-7.6%` lower peak corner `|J|`)**.

2. **How the `50 x 32 mm` heatsink-side coil island relates to the `48 x 48 mm` coil aperture:**
   - In `build_pcb.py` (lines 286–296), each `55 x 55 mm` cell on `B.Cu (L8)` is split into the **`24 x 18 mm` FET relief pocket** (`[cx-12.5, cx+11.5] x [cy+7.5, cy+25.5]`) and the **`50 x 32 mm` raised heatsink coil island** (`[cx-25.5, cx+24.5] x [cy-25.5, cy+6.5]`).
   - The 6 coil layers (`F.Cu–In5.Cu`, `L1–L6`) occupy the full `48.0 x 48.0 mm` aperture (`[cx-24, cx+24] x [cy-24, cy+24]`), with the upper ~2/3 directly beneath the `50 x 32 mm` heatsink island and the lower ~1/3 above the `B.Cu` FET pocket (separated by `In6.Cu` L7).
   - Restricting the `L1–L6` winding to a `50 x 32 mm` island-only rectangle (`7T x 6L, w = 1.30 mm, s = 0.25 mm, r = 5.0 mm`) drops bore efficiency to **`5.217 uT/sqrt(W)`** (`-34.1%` vs `48 x 48 mm`, **`+130%` more wall heat** for equal bore field). Keeping the full `48.0 x 48.0 mm` rounded-square on `L1–L6` is essential.

---

## 2. 3-Way Apples-to-Apples Comparison (`OD = 48.0 mm`, `10T x 6L = 60T`, `w = 1.50 mm`, `s = 0.25 mm`)

| Metric (IEC 60028 100% IACS, 8L 2.0 mm 2 oz) | True Circular (`10T x 6L`) | Existing Sharp-Square (`coil_6l_2oz_opt`) | **New Rounded-Square Opt (`coil_6l_2oz_square_opt`)** | Gain vs. Circular | Gain vs. Sharp-Square |
|---|---:|---:|---:|---:|---:|
| Outer Corner Radius `r_out` / Min Centerline `r_min` | `24.0 mm` (circle) | `0.0 mm` (90° sharp) | **`5.0 mm` / `1.50 mm` (concentric)** | — | Smooth corners |
| `L` (Greenhouse, free-space) | `104.87 uH` | `120.41 uH` | **`118.39 uH`** | `+12.9%` | `-1.7%` |
| `L` (FastHenry 3.0.1 @ 3 kHz / 500 kHz) | — | `117.18 / 112.94 uH` | **`116.28 / 112.44 uH`** | — | `-0.8% / -0.4%` |
| `R_dc` @ 25 °C (Analytical / FastHenry) | `0.9740 Ohm` / — | `1.2350 / 1.2617 Ohm` | **`1.1989 / 1.2214 Ohm`** | `+23.1%` | **`-2.9% / -3.2%`** |
| `R_dc` @ 100 °C (Analytical / FastHenry) | `1.2556 Ohm` / — | `1.5920 / 1.6264 Ohm` | **`1.5455 / 1.5745 Ohm`** | `+23.1%` | **`-2.9% / -3.2%`** |
| `R_ac` @ 3 kHz, 25 °C (Analytical / FastHenry) | `0.9803 Ohm` / — | `1.2431 / 1.2638 Ohm` | **`1.2067 / 1.2234 Ohm`** | — | **`-2.9% / -3.2%`** |
| `R_ac` @ 500 kHz, 25 °C (Analytical / FastHenry) | `2.3871 Ohm` / — | `3.0259 / 4.8752 Ohm` | **`2.9375 / 4.4651 Ohm`** | — | **`-2.9% / -8.4%`** |
| `Q` @ 3 kHz / 500 kHz (FastHenry 25 °C) | `2.02 / 138.0` (ana) | `1.75 / 72.8` | **`1.79 / 79.1`** | — | **`+2.4% / +8.7%`** |
| `C_par` / `SRF` (free-space) | `42.90 pF` / `2.373 MHz` | `54.39 pF` / `1.967 MHz` | **`52.84 pF` / `2.013 MHz`** | `4.03x` PWM | **`+2.3%` SRF** |
| `B_z(110 mm)` (exact 3D Biot-Savart) | `6.881 uT/A` | `8.735 uT/A` | **`8.667 uT/A`** | **`+26.0%`** | `-0.8%` |
| **`eta_B(110 mm) = B_z / sqrt(P_dc)`** | **`6.972 uT/sqrt(W)`** | **`7.860 uT/sqrt(W)`** | **`7.916 uT/sqrt(W)`** | **`+13.53%`** | **`+0.71%`** |
| **Wall Power (16 coils, equal `B_z = 26.2 uT`, 25 °C)** | `226.0 W` | `177.8 W` | **`175.3 W`** | **`-22.4% heat`** | **`-1.4% heat`** |
| `P_dc` @ 3.0 A RMS, 25 °C (per coil / 16-coil wall) | `8.77 W / 140.3 W` | `11.12 W / 177.8 W` | **`10.79 W / 172.6 W`** | — | **`-5.2 W/wall`** |
| `Delta I_pp` (48 V, 500 kHz) | `0.229 A` | `0.199 A` | **`0.203 A`** | — | `+1.7%` |
| 2.5D FVM Peak `|J|` @ 3 A (`h = 0.08 mm`, `J_max / J_med`) | — | `97.86 A/mm² (3.41x)` | **`90.41 A/mm² (3.15x)`** | — | **`-7.6%` peak `|J|`** |
| 2.5D FVM 0.5 mm Disc `J_disc` @ 3 A (`J_disc / J_med`) | — | `45.22 A/mm² (1.58x)` | **`44.34 A/mm² (1.54x)`** | — | **`-1.9%` disc `|J|`** |

---

## 3. Multi-Physics Cross-Check (Rounded-Square Optimum)

### A. FastHenry 3.0.1 (3D PEEC) vs. Analytical vs. 2.5D FVM
- **Inductance (`25 °C`, DC / 3 kHz):** Analytical Greenhouse `118.39 uH` vs. FastHenry 3.0.1 `116.29 uH` (**`-1.78%` agreement**).
- **DC Resistance (`25 °C`):** Analytical `1.1989 Ohm` (spiral only) vs. FastHenry `1.2214 Ohm` (3D spiral) vs. 2.5D FVM `1.2442 Ohm` (full KiCad PCB including L1/L6 entry/exit leads & 21 through-vias, `~0.023 Ohm` lead+via delta -> **0.0% bypass shorts**).
- **500 kHz PWM Ripple Loss:** FastHenry `R_ac(500 kHz, 25 °C) = 4.4651 Ohm` (`F_R = 3.66`, `L = 112.44 uH`, `Q = 79.11`). For `Delta I_pp = 0.203 A` (`I_ripple_rms = 0.0586 A`), HF ripple copper loss is `15.3 mW` (negligible).
- **L7 (`In6.Cu`) PGND Plane Rule (`d_L6_L7 = 0.220 mm`):** Unslotted solid copper on L7 beneath the `48 x 48 mm` aperture still produces `M_img = 118.38 uH` (collapsing HF inductance). Keep L7 `PGND` strictly in the `24 x 18 mm` FET pocket + inter-row PGND spine (or radially comb-slotted with zero closed loops inside the coil bore).

### B. 4x4 (16x16) 3D Neumann Mutual Inductance Matrix (`55.0 mm` Pitch)
- `L_self = 118.355 uH`
- `M_adj_x = -3.3093 uH` (`k = -0.02796`), `M_adj_y = -3.9237 uH` (`k = -0.03315`)
- `M_diag = -1.0094 uH` (`k = -0.00853`), `M_2pitch = -0.2794 uH` (`k = -0.00236`)
- **Max off-diagonal coupling:** `|k|_max = 3.315%` (slightly lower than sharp-square `3.36%`).
- **16x16 Matrix Eigenvalues:** `[102.557, 127.410] uH` (strongly positive definite).
- Full matrices saved in `square_mutual_matrix_4x4.json` and `square_mutual_matrix_4x4.csv`.

### C. 2.5D FVM Current-Density, Zero-Bypass-Short & Thermal Audit (`cell_mm = 0.08 mm`, `25 °C` Ambient)
- **Zero Bypass Shorts Proven:**
  - Exhaustive geometric audit: **`0` violations** across 1,474 tracks and 21 through-vias; minimum clearance from any through-via pad (`0.60 mm`) to any non-connected layer track is **`0.3922 mm`** (`>= 0.25 mm` rule), and minimum inter-bank via clearance is **`2.900 mm`**.
  - Electrical FVM audit: **All 6 coil layers carry identical median `|J|`** (`14.35 / 28.70 / 57.40 A/mm²` at `1.5 / 3.0 / 6.0 A`), with uniform per-layer dissipation (`1.80–1.92 W/layer` at 3 A) and `R_fvm = 1.2442 Ohm` matching FastHenry + leads.
  - Note: FVM was run at `cell_mm = 0.08 mm` to eliminate single-pixel diagonal raster aliasing across the `0.25 mm` curved corner gap, and an initial acute bend on the `In3.Cu` outer bridge was smoothed into a chamfered U-bend, cutting peak `|J|` at 3 A from `134.7` to `90.41 A/mm²`.
- **Thermal Margin (`<= 100 °C` Ceiling, IPC-2152 Internal No-Plane Baseline):**
  - **1.5 A RMS:** Trace `J_med = 14.35 A/mm²`, IPC-2152 internal `dT = 1.3 °C` (`T_max = 26.3 °C`); worst via `J = 42.1 A/mm²`, `T_via = 28.3 °C`.
  - **3.0 A RMS:** Trace `J_med = 28.70 A/mm²`, IPC-2152 internal `dT = 5.3 °C` (`T_max = 30.3 °C`); worst via (`0.30/0.60 mm`, `25 um` plating) `I = 1.82 A`, `J = 84.3 A/mm² < 100 A/mm²`, `dT = 13.2 °C` (`T_via = 38.2 °C`); total via loss = `10.10 mW`.
  - **6.0 A (2x Safety Factor):** Trace `J_med = 57.40 A/mm²`, IPC-2152 internal `dT = 21.2 °C` (`T_max = 46.2 °C << 100 °C`); worst via `J = 168.6 A/mm²`, `dT = 52.8 °C` (`T_via = 77.8 °C < 100 °C`).

---

## 4. KiCad 10 DRC & Delivered Files

- `pcbnew.FootprintLoad("coil_6l_2oz_square_opt.kicad_mod")`: **PASS** (23 pads, 1,476 graphical items).
- `kicad-cli 10.0.8 pcb drc --severity-all`:
  - `test_square_single_coil.kicad_pcb`: **0 errors, 0 warnings, 0 unconnected**.
  - `test_square_4x4_array.kicad_pcb` (16 coils, `280 x 238 x 2.0 mm`): **0 errors, 0 warnings, 0 unconnected**.
- **Drop-in integration with `build_pcb.py`:** Replace `import import_coil_to_pcb` with `import import_coil_square_to_pcb as import_coil_to_pcb` — identical API and identical L8 terminal hookups (`p_in = (cx - 8.60, cy + 25.00)`, `p_out = (cx + 0.00, cy + 25.00)`).

### Output Files (`/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool/`)
- `coil_6l_2oz_square_opt.kicad_mod` — Validated KiCad 10 rounded-square footprint
- `coil_6l_2oz_square_opt_geometry.json` — Exact layer-by-layer tracks, non-overlapping via arrays, 8L stackup, L8 hookups, 4x4 centers
- `import_coil_square_to_pcb.py` — Drop-in `pcbnew` + S-expression importer & `kicad-cli` DRC self-test
- `test_square_single_coil.kicad_pcb` & `test_square_single_coil_drc.json` — Single-coil DRC test board & 0-error report
- `test_square_4x4_array.kicad_pcb` & `test_square_4x4_array_drc.json` — Full 4x4 array DRC test board & 0-error report
- `square_pareto_sweep.json` — Full 3-way Pareto sweep & corner-radius curve data
- `square_validation_results.json` — Complete analytical, FastHenry 3.0.1, mutual matrix, 2.5D FVM, and DRC JSON
- `square_mutual_matrix_4x4.json` & `square_mutual_matrix_4x4.csv` — Full 16x16 mutual inductance & coupling matrices
- `SQUARE_SUMMARY.md` — This engineering summary
- `coil_6l_square_comparison.png` — 3-way Pareto, corner-radius sweep, metrics & equal-field wall heat comparison
- `coil_6l_square_layout_and_fvm.png` — Layer/via/heatsink-island map, 2.5D FVM current-density map & 4x4 mutual matrix heatmap
