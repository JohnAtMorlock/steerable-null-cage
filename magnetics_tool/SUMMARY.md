# Steerable-Null Consolidated 8L 2 oz Wall+Driver — Planar Coil Optimization & Validation

**Generated with:** `kicad-pcb-magnetics` (`planar_engine`), `FastHenry 3.0.1`, `kicad-current-density` (2.5D FVM), and `kicad-cli 10.0.8`  
**Copper Standard:** IEC 60028 100% IACS (`rho_20 = 1.7241e-8 Ohm*m`, `sigma_20 = 5.8e7 S/m`, `alpha = 0.00393 /C`, `2 oz = 70.0 um`)  
**Thermal Standard:** `25 C` ambient, `<= 100 C` ceiling, `2x` safety factor (`6.0 A` check)

---

## 1. JLCPCB 8-Layer 2.0 mm 2 oz All-Layers Stackup

| Layer | Role | Copper [mm] | z_top [mm] | z_center [mm] | z_bottom [mm] | Dielectric Below [mm] |
|---|---|---:|---:|---:|---:|---:|
| `F.Cu` (L1) | Coil (CW inward + entry) | 0.070 | 0.000 | 0.035 | 0.070 | 0.180 (Prepreg) |
| `In1.Cu` (L2) | Coil (CW outward) | 0.070 | 0.250 | 0.285 | 0.320 | 0.220 (Core) |
| `In2.Cu` (L3) | Coil (CW inward) | 0.070 | 0.540 | 0.575 | 0.610 | 0.200 (Prepreg) |
| `In3.Cu` (L4) | Coil (CW outward) | 0.070 | 0.810 | 0.845 | 0.880 | 0.240 (Center Core) |
| `In4.Cu` (L5) | Coil (CW inward) | 0.070 | 1.120 | 1.155 | 1.190 | 0.200 (Prepreg) |
| `In5.Cu` (L6) | Coil (CW outward + exit) | 0.070 | 1.390 | 1.425 | 1.460 | **0.220 (Core, `d_L6_L7`)** |
| `In6.Cu` (L7) | Partitioned PGND (slotted) | 0.070 | 1.680 | 1.715 | 1.750 | 0.180 (Prepreg) |
| `B.Cu` (L8) | `LMG2100R044` GaN Half-Bridges | 0.070 | 1.930 | 1.965 | 2.000 | — |

- **Total Thickness:** `8 * 0.070 + 1.440 = 2.000 mm` (High-Tg FR-4 TG170, `er = 4.2`, `tan d = 0.018`, ENIG finish).
- **4x4 Active Array Centers (220 x 220 mm bore, 55.0 mm pitch):** `cx, cy in [35.5, 90.5, 145.5, 200.5] mm`.
- **L8 Terminal Hookups (matching `steerable_null_consolidated_8l.kicad_pcb`):** `p_in = (cx - 8.60, cy + 25.00) mm` (`U_A.SW`), `p_out = (cx + 0.00, cy + 25.00) mm` (`R_SH` left pad).

---

## 2. Pareto Optimization: Baseline vs. Top Candidates (`OD = 48.0 mm`, 1,208 Feasible Designs)

| Design | Shape | Turns (N_L x 6) | w [mm] | s [mm] | d_in [mm] | L [uH] | R_dc 25C [Ohm] | R_dc 100C [Ohm] | P_dc @ 3A 25C [W] | Bz(110mm) [uT/A] | eta_B(110mm) [uT/rtW] | dI_pp 500kHz [A] | SRF [MHz] |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline** | Rect | 11 x 6 = 66 | 1.20 | 0.40 | 13.6 | 145.4 | 1.701 | 2.193 | 15.31 | 9.648 | 7.397 | 0.165 | 1.88 |
| **Recommended Opt** | **Rect** | **10 x 6 = 60** | **1.50** | **0.25** | **13.5** | **120.4** | **1.235** | **1.592** | **11.12** | **8.735** | **7.860 (+6.3%)** | **0.199** | **1.97** |
| Max-Eff Corner | Rect | 8 x 6 = 48 | 1.85 | 0.25 | 14.9 | 82.3 | 0.819 | 1.056 | 7.37 | 7.215 | 7.972 (+7.8%) | 0.292 | 2.39 |
| High-L Option | Rect | 10 x 6 = 60 | 1.40 | 0.25 | 15.5 | 130.6 | 1.366 | 1.761 | 12.30 | 9.159 | 7.836 (+5.9%) | 0.184 | 1.92 |
| Conservative Gap | Rect | 10 x 6 = 60 | 1.45 | 0.30 | 13.6 | 125.4 | 1.298 | 1.674 | 11.69 | 8.944 | 7.849 (+6.1%) | 0.191 | 1.94 |

**Why `10T x 6L, w = 1.50 mm, s = 0.25 mm` is the recommended optimum:**
- Cuts DC resistance and copper power loss by **`27.4%`** (`1.235 Ohm` vs `1.701 Ohm`, saving `4.19 W/coil` = **`67.1 W` per 16-coil wall** at 3.0 A RMS).
- Boosts bore-center field efficiency `eta_B(110 mm)` by **`+6.3%`** (`-11.5%` power for identical magnetic field at bore center).
- Keeps 48 V / 500 kHz PWM ripple low at `dI_pp = 0.199 A` (`< 6.7%` of 3 A), raises SRF to `1.97 MHz`, cuts trace current density `J` by `20.0%`, and preserves a `13.5 mm` inner window for non-overlapping through-via banks while staying 25% above JLCPCB's 0.20 mm 2 oz etch minimum.

---

## 3. Multi-Physics Cross-Check (Analytical vs. FastHenry 3.0.1 vs. 2.5D FVM)

| Metric | `planar_engine` (Analytical) | FastHenry 3.0.1 (3D PEEC) | `kicad-current-density` (2.5D FVM) | Agreement / Notes |
|---|---:|---:|---:|---|
| `L` (DC / 3 kHz, free-space) | `120.41 uH` | `117.18 uH` | — | **`-2.7%`** |
| `R_dc` @ 25 C | `1.2350 Ohm` | `1.2617 Ohm` | **`1.2601 Ohm`** | **FVM vs FastHenry: `0.13%`** (incl. entry/exit leads & 21 vias) |
| `R_dc` @ 100 C | `1.5920 Ohm` | `1.6264 Ohm` | — | **`+2.2%`** |
| `R_ac` @ 3 kHz (25 C) | `1.2431 Ohm` (`F_R=1.007`) | `1.2638 Ohm` (`F_R=1.002`) | — | Virtually pure DC at 3 kHz |
| `R_ac` @ 500 kHz (25 C) | `3.0259 Ohm` (`F_R=2.45`) | `4.8752 Ohm` (`F_R=3.86`, `L=112.94 uH`) | — | FastHenry captures full 2D lateral+vertical proximity; ripple loss = `0.057^2 * 4.88 = 16 mW` (negligible) |
| `Q` @ 3 kHz / 500 kHz | `1.83` / `125.0` | `1.75` / `72.8` | — | — |
| `C_par` / `SRF` (free-space) | `54.39 pF` / `1.967 MHz` | — | — | `3.9x` above 500 kHz PWM |

### Critical L7 (`In6.Cu`) PGND Plane Finding (`d_L6_L7 = 0.220 mm`)
- An **unslotted** solid 2 oz copper plane on L7 at `d_L6_L7 = 0.220 mm` beneath the `48 mm` coil aperture creates a near-1:1 mirror image (`M_img = 120.40 uH`, `2h/OD = 0.009`), collapsing HF PWM inductance to `< 1 uH` and inducing severe 3 kHz eddy-current loss (`R_m = mu_0 * w * sigma * t * R ~ 2.3`).
- **Mandatory Layout Rule:** Keep L7 `PGND` strictly confined to the `24 x 18 mm` FET relief pocket + inter-row PGND spine (or radially comb-slotted with zero closed loops inside the `48 x 48 mm` coil bore).

---

## 4. 4x4 Mutual Inductance Matrix (55.0 mm Pitch, 3D Neumann)

- `L_self = 120.41 uH`
- `M_adj_x = -3.272 uH` (`k = -0.0272`), `M_adj_y = -4.040 uH` (`k = -0.0336`)
- `M_diag = -1.033 uH` (`k = -0.0086`), `M_2pitch = -0.272 uH` (`k = -0.0023`)
- Max off-diagonal coupling: `|k|_max = 3.36%`; 16x16 matrix eigenvalues: `[104.42, 129.53] uH` (strongly positive definite).
- Full matrices saved in `mutual_matrix_4x4.json` and `mutual_matrix_4x4.csv`.

---

## 5. 2.5D FVM Current-Density, Zero-Bypass-Short & Thermal Audit (`25 C` Ambient)

- **Zero Bypass Shorts Proven:**
  - Geometric audit: `0` violations across all 334 tracks & 21 through-vias; minimum clearance from any through-via pad (`0.60 mm`) to any non-connected layer's track is **`0.30 mm`** (`>= 0.20 mm` JLCPCB rule).
  - Electrical FVM audit: **All 6 coil layers carry identical median `J`** (`14.29 / 28.57 / 57.14 A/mm^2` at `1.5 / 3.0 / 6.0 A`), **all 7 via banks carry exactly `100.0%` of total current**, and `R_fvm = 1.2601 Ohm` matches FastHenry `1.2617 Ohm` within `0.13%`.
  - Visual FVM QA caught and fixed an innermost-turn pinch from `planar_engine`'s `-(ry - 0.5*p)` default stop (trimmed to `-(ry - p) = -5.75 mm` for full `0.25 mm` clearance), cutting peak corner `|J|` at 3 A from `101.5` to `75.5 A/mm^2`.
- **Thermal Margin (`<= 100 C` Ceiling, IPC-2152 Internal-Layer Brooks & Adam No-Plane Baseline):**
  - **1.5 A RMS:** Trace `J_med = 14.29 A/mm^2`, IPC-2152 internal `dT = 1.3 C` (`T_max = 26.3 C`); worst via `J = 42.7 A/mm^2`, `T_via = 28.4 C`.
  - **3.0 A RMS:** Trace `J_med = 28.57 A/mm^2`, IPC-2152 internal `dT = 5.3 C` (`T_max = 30.3 C`); worst via (`outer_L2_L3`, `0.30/0.60 mm`, `25 um` plating) `I = 1.85 A`, `J = 85.5 A/mm^2 < 100 A/mm^2`, `dT = 13.6 C` (`T_via = 38.6 C`); total via loss = `10.16 mW`.
  - **6.0 A (2x Safety Factor):** Trace `J_med = 57.14 A/mm^2`, IPC-2152 internal `dT = 21.2 C` (`T_max = 46.2 C < 100 C`); worst via `J = 170.9 A/mm^2`, `dT = 54.3 C` (`T_via = 79.3 C < 100 C`).

---

## 6. KiCad 10 DRC & Delivered Files

- `pcbnew.FootprintLoad("coil_6l_2oz_opt.kicad_mod")`: **PASS** (23 pads, 336 graphical items).
- `kicad-cli 10.0.8 pcb drc --severity-all`:
  - `test_single_coil.kicad_pcb`: **0 errors, 0 warnings, 0 unconnected**.
  - `test_4x4_array.kicad_pcb` (16 coils, `280 x 238 x 2.0 mm`): **0 errors, 0 warnings, 0 unconnected**.

### Output Files (`/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool/`)
- `coil_6l_2oz_opt.kicad_mod` — KiCad 10 footprint
- `coil_6l_2oz_opt_geometry.json` — Exact layer-by-layer tracks, non-overlapping via arrays, 8L stackup, L8 hookups, 4x4 centers
- `import_coil_to_pcb.py` — Standalone `pcbnew` + S-expression importer & `kicad-cli` DRC self-test
- `validation_results.json` — Complete analytical, FastHenry 3.0.1, mutual matrix, DRC, and 2.5D FVM JSON
- `mutual_matrix_4x4.json` & `mutual_matrix_4x4.csv` — Full 16x16 mutual inductance & coupling matrices
- `SUMMARY.md` — This engineering summary
- `coil_6l_pareto_and_comparison.png` — Pareto sweep + baseline vs. optimum comparison
- `coil_6l_layer_stack_and_vias.png` — Layer-by-layer CW winding & non-overlapping via array map
- `coil_6l_current_density_and_mutual.png` — 2.5D FVM current-density maps + 4x4 mutual inductance heatmap
