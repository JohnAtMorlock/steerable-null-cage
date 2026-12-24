# Rev 2.2 Electrical & Physical Sanity Check — Steerable-Null Consolidated 8-Layer Wall+GaN PCB

- **Revision:** Rev 2.2 (Rounded-Square 6L 2 oz Coils + `RP2350B` QFN-80 + 48 V Pi-Filter + USB-B + Hardware GaN Fail-Safe)
- **Board Outline:** 280.0 × 238.0 × 2.0 mm (8-layer, 2 oz copper all layers, matte-black soldermask, white silkscreen, ENIG)
- **Footprints Placed:** **562 total** (554 BOM footprints across 71 unique line items: 490 fitted in `fab/cpl.csv` + 64 `DNP` switch-node RC snubbers + 4 M3 mounting holes + 4 fiducials; 0 netless electrical pads)
- **Routing Completion:** **218 / 218** control-wing & channel-pocket signal pairs routed (0 failed)
- **KiCad 10.0.8 DRC (`kicad/drc.json`):** **0 errors, 0 warnings, 0 unconnected items** (6 ignored checks: `solder_mask_bridge` explicitly ignored for 0.4/0.5 mm QFN pad webs + 5 KiCad 10 default footprint/courtyard/tuning checks)
- **Silkscreen Audit (`rev22/audit_silkscreen.py`):** **0 orientation/mirroring issues, 0 silkscreen-over-pad hits, 0 silkscreen-over-silkscreen overlaps** across 158 text items and 1,816 pads (1,790 B-pads + 26 F-pads)

## Key Rev 2.2 Engineering Changes Verified
1. **Rounded-Square 6L 2 oz Coils (16× per wall, 64× per 4-wall cage):**
   - Geometry: 10 turns/layer × 6 layers = 60 total turns, 48.0 mm OD, concentric rounded corners (5.0 mm outer → 1.50 mm inner fillet), 1.50 mm trace width / 0.25 mm spacing on L1–L6.
   - Electrical: **118.39 µH** (Greenhouse) / **116.29 µH** (FastHenry @ 3 kHz), **1.1989 Ω** (analytical) / **1.2214 Ω** (FastHenry @ 25 °C), **4.4651 Ω** AC @ 500 kHz, SRF **2.013 MHz**, `|k|_max = 3.315%`, **+13.53% B/√W** (−22.4% heat) vs. true circular coils and **+0.71% B/√W** vs. Rev 2.1 sharp-corner square coils.
   - Layer 7 (`In6.Cu`) is a trimmed local `PGND` reference/return pour under the FET pockets, power spines, and control wing, intentionally pulled back from all 16 coil apertures to prevent eddy-current losses.
2. **`RP2350B` QFN-80 Controller & True 3-Level Unipolar Class-D Drive:**
   - 24 hardware PWM channels + 8 deterministic PIO PWM channels = **32 independent `PWMA`/`PWMB` lines** (zero external logic inverters), driving all 16 coils with 3-level unipolar modulation (`f_leg = 500 kHz`, `f_eff = 1.0 MHz`).
   - On-chip 1.1 V buck SMPS inductor `L_MCU_VREG` (`3.3 µH`, `AOTA-B201610S3R3MT`), `W25Q16JVSSIQ` (16 Mbit / 2 MB QSPI flash), `ADS7953` 16-ch 12-bit ADC (`2×VREF = 0–5.000 V` range), `REF3025` (`VREF_2V5 = 2.500 V` midpoint), 2× `TCA9535` (32-ch fault capture), and 4× `TMP1075` I²C temperature sensors.
3. **48 V Input Pi-Filter, Hardware Fail-Safe & SPICE Verification:**
   - `sim/04_rev22_input_pi_filter.cir`: `10× 100 µF / 80 V` (`80SXV100M`) polymer caps + `2.2 µH` `IHLP5050FDER2R2M01` (25 A RMS / 33 A sat) achieves **−61.8 dB** voltage and **−122.8 dB** current attenuation at 500 kHz, holding bus ripple to 88.5 mV p-p and 3 → 7 A load-step bus voltage within 47.38–47.66 V.
   - `sim/02_rev21_fault_clamp.cir`: 4× `SMDJ58A` TVS clamp under `200 A / 150 µs` external surge (`I_surge`) + `4.5 A` shorted-coil trip + 16-coil emergency shutdown holds bus voltage to **77.53 V nominal** / **82.66 V worst-case max** at +54 V high-line input (17.34 V below 100 V abs max).
   - `sim/03_rev21_corners_and_filter.cir`: 3-level unipolar coil ripple is **34.0 mA p-p nominal** / **123.1 mA p-p worst-case corner** at `V_bus = 50.4 V` (+5%) with `V_adc_avg = 3.848 V` at its 3.374 A nominal average (`3.700 V` at exact +3.00 A, `VREF_2V5 = 2.500 V`).
   - Hardware `Si2301CDS` P-channel load switch (`Q_VDD_EN`) gated by `3V3` + `RP2350B` `GAN_VDD_EN` prevents premature GaN bias during power-up, brownout, or MCU reset.
4. **Rear-Tail 4-Wall Mechanical Assembly & Coolant Plumbing (`mechanical/COLLISION_REPORT.md`):**
   - FreeCAD exact B-Rep audit across all **378 body pairs** confirms **PASS — 0 UNINTENDED COLLISIONS** (`240.0 × 240.0 mm` clear square bore, `345.7 × 288.0 × 345.7 mm` outer envelope).
   - Liquid-rated McMaster-Carr **`7397N307`** 90° swivel push-to-connect elbows (10 mm Tube OD × 1/4" NPT) + **`5648K`**-series 10 mm OD firm PU tubing clear the front corner brackets by **1.185 mm**, and all corner brackets clear the wall PCBs by **10.855–23.098 mm** (`0.500 mm` FDM stand-off to cover plate).
