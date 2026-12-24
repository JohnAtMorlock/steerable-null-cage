# Steerable-Null 64-Coil Magnetic Cage — Rev 2.2

The **Steerable-Null 64-Coil Magnetic Cage** is a hollow cube made of four flat circuit boards that creates a controllable magnetic field inside its empty center—including a movable "quiet spot" where the magnetic field drops to zero—without any moving parts. Each wall board has 16 flat copper spirals printed inside its copper layers, and a small computer on each wall continuously adjusts the electric current flowing through all 64 spirals to steer the magnetic field smoothly in three dimensions while water-cooled aluminum plates on the outside carry away the heat.

![Rev 2.2 Steerable-Null 64-Coil Cage — 4-Wall Rear-Tail Assembly Hero](renders/fig00_hero_4wall_cage.png)

*Rev 2.2 four-wall rear-tail cage, Color Engineering 3/4 view looking into the 240.0 × 240.0 mm clear bore: matte-black rounded-square coil walls, liquid-cooled 6061-T6 sandwich cold plates, rear-facing RP2350B control wings, McMaster-Carr 7397N307 90° swivel push-to-connect elbows, and stylized CF-Nylon corner brackets.*

### Steerable-Null Field Animations
| Orbiting Magnetic Null (Front View) | Inward-Spiraling Magnetic Null (Front View) |
| :---: | :---: |
| ![Null Orbit](renders/animations/null_orbit_front.gif) | ![Null Spiral](renders/animations/null_spiral_inward_front.gif) |

---

## Rev 2.2 Highlights (Rounded-Square Coil & `RP2350B` Release)

- **Rounded-Square 6-Layer 2 oz Coils (+13.53% B/√W vs. Circular, +0.71% vs. Rev 2.1 Sharp-Square):** Refined Rev 2.1's sharp-corner square spirals into concentric rounded-square spirals (10 turns × 6 layers = 60 turns, 48.0 mm OD, 1.50 mm trace / 0.25 mm gap, concentric 5.0 → 1.50 mm corner fillets), achieving `L = 118.39 µH` analytic / `116.29 µH` FastHenry @ 3 kHz, `R_dc = 1.221 Ω` @ 25 °C, `SRF = 2.013 MHz`, and `|k|_max = 3.315%` (−22.4% coil Joule heat vs. true circular coils at matched magnetic field).
- **48 V Input Pi-Filter (`sim/04_rev22_input_pi_filter.cir`):** Dedicated polymer + `2.2 µH` `IHLP5050FDER2R2M01` (25 A RMS / 33 A sat) + 10× `80SXV100M` (100 µF / 80 V) + 4× `SMDJ58A` TVS input filter achieves **−61.8 dB** voltage attenuation and **−122.8 dB** current attenuation at 500 kHz, holding supply-terminal ripple to **27.8 mV p-p** and 3 → 7 A load-step bus voltage within 47.38–47.66 V.
- **`RP2350B` QFN-80 (3-Level Unipolar Class-D) & Hardware Fail-Safe:** Upgraded to Raspberry Pi `RP2350B` (24 HW PWM + 8 PIO PWM = **32 independent `PWMA`/`PWMB` lines**, `f_eff = 1.0 MHz`, zero external inverters) with `Si2301CDS` P-channel `5V_GAN_VDD` fail-safe, `TLV76733` LDO, `W25Q16JVSSIQ` (16 Mbit / 2 MB flash), 4× `TMP1075`, 2× `TCA9535`, `REF3025` (`VREF_2V5 = 2.500 V` midpoint for `ADS7953` 0–5.000 V range), and full-size through-hole `USB-B`.
- **Zero-Defect Verification:** **0 KiCad 10.0.8 DRC errors / 0 warnings / 0 unconnected nets** (218/218 pairs routed; 6 ignored DRC rules documented in `reports/DFM_REPORT.pdf`); programmatic silkscreen audit across all 158 text items and 1,816 pads confirms **0 orientation/mirroring issues, 0 silkscreen-over-pad hits, and 0 text overlaps**; FreeCAD exact B-Rep rear-tail 4-wall assembly check confirms **0 unintended collisions** across 378 body pairs with McMaster-Carr `7397N307` 90° swivel push-to-connect elbows and `5648K` 10 mm OD PU tubing (`10.855 mm` min bracket-to-PCB, `1.185 mm` min bracket-to-elbow).

---

## Visual Overview

| Bore-Facing Top Side (Perimeter 1 mm Ruler, Matte Black) | Cold-Plate Bottom Side (16× GaN H-Bridges & Control Wing) |
| :---: | :---: |
| ![Top Bore Side](renders/fig00_top_bore.png) | ![Bottom GaN Heatsink Side](renders/fig01_bottom_gan_heatsink_side.png) |

### Complete 8-Layer Copper & Silkscreen Artwork
![All 8 Copper Layers and Silkscreen](renders/fig02_all_layers_art.png)

### Rounded-Square 6-Layer Coil Performance & Current-Density FVM
| Circular vs. Sharp-Square vs. Rounded-Square Comparison | 6-Layer Spiral Geometry & 2D FVM Current-Density Map |
| :---: | :---: |
| ![Coil Comparison](magnetics_tool/coil_6l_square_comparison.png) | ![Coil Layout and FVM](magnetics_tool/coil_6l_square_layout_and_fvm.png) |


### 3D Assembly & Mechanical Views

![Exploded 4-Wall Cage and Wall 1 Stack](renders/fig05_4wall_cage_exploded.png)

*Exploded 4-wall cage: Wall 1 (`+X`) is separated outward along its normal into the complete 5-layer thermal, mechanical, and electronics stack (6061-T6 base plate, 0.85 mm thermal gap pad, Rev 2.2 8-layer wall PCB, coolant cover plate, and McMaster-Carr 7397N307 swivel elbows), held by the stylized CF-Nylon corner brackets, while the other three walls remain assembled as the reference cage.*

![3/4 Rear-Tail Assembly Isometric](renders/fig03_4wall_cage_assembly_iso.png)

*Assembled 4-wall rear-tail cage in 3/4 view, with callouts for the four Rev 2.2 8-layer wall PCBs, the rear-facing 48 mm RP2350B control wings, the 6061-T6 sandwich cold plates, the 0.85 mm thermal gap pads, the eight McMaster-Carr 7397N307 swivel elbows, the eight stylized CF-Nylon corner brackets, and the 240.0 × 240.0 mm clear bore.*

---

## Key Specifications

| Parameter | Value |
| :--- | :--- |
| **Clear Working Bore / Active Aperture** | 240.0 × 240.0 mm clear bore (220.0 × 220.0 mm active coil array) |
| **Wall PCB Dimensions & Stackup** | 280.0 × 238.0 × 2.0 mm, 8-Layer 2 oz (70 µm) all layers, Matte-Black / ENIG |
| **Channels & Power Stages** | 16 coils/wall (64 total), 32× TI `LMG2104R044` 100 V (4.4 mΩ) GaN half-bridges/wall @ 500 kHz/leg (`f_eff = 1.0 MHz`) |
| **Mode 1: 4-Wall Quadrupole Cusp (±3 A)** | **1.58 mT/m** radial, **3.16 mT/m** axial gradient |
| **Mode 2: Opposing Push-Pull (±3 A)** | **0.263 mT** uniform bias, 14.6% pk-pk over Ø80 mm ROI |
| **Continuous Input Power (incl. 330 pF snubbers, 25 °C / 100 °C Cu)** | 1 Wall: **205.5 W / 256.8 W** • 4-Wall Mode 2: **517.6 W** • 4-Wall Mode 1: **821.9 W / 1,027.2 W** |
| **Recommended Bench Power Supply** | **48 V / 25 A (1,200 W)** for 4-wall Mode 1 • **48 V / 6 A (300 W)** for 1-wall bring-up |
| **Worst-Case GaN FET Junction Temp** | **42.9 °C** on 30.1 °C cold plate (<= 62.8 °C even with 50 °C local PCB pre-heating; >37 °C margin to 100 °C limit) |

---

## Documentation & Fabrication Package

- **Engineering Design Report (PDF, A4):** [`reports/DESIGN_REPORT.pdf`](reports/DESIGN_REPORT.pdf) — Full theory of operation, dedicated coil deep dive, SPICE verification, 1-wall/4-wall power budget (including RC snubbers), thermal model, V/I/P/T derating table, and staged bring-up procedure.
- **Design for Manufacturability Report (PDF, A4):** [`reports/DFM_REPORT.pdf`](reports/DFM_REPORT.pdf) — 8-layer 2.0 mm stackup table, heavy-copper PCB fab capability audit, assembly notes, cold-plate CNC DfM, 3D-printed bracket tolerances, and 4-wall collision clearance summary.
- **Schematics:** [`kicad/coil_cell_topology.kicad_sch`](kicad/coil_cell_topology.kicad_sch) (detailed single-channel H-bridge, Kelvin shunt, `INA241A2`, RC filter, and coil schematic, replicated 16× per wall; rendered as `renders/fig05_coil_cell_hbridge_schematic.png`). *Note: `kicad/steerable_null_consolidated_8l.kicad_sch` is a top-level architectural block placeholder (0 schematic symbols/wires); the authoritative full-board netlist and layout are generated programmatically by `build_pcb.py` + `rev22/control_wing_rp2350b.py`.*
- **Interactive HTML BOM & PCBA Files:** [`fab/steerable_null_consolidated_8l_ibom.html`](fab/steerable_null_consolidated_8l_ibom.html), [`fab/bom.csv`](fab/bom.csv), [`fab/cpl.csv`](fab/cpl.csv), [`fab/steerable_null_consolidated_8l.step`](fab/steerable_null_consolidated_8l.step)
- **Gerbers & Drill Archive:** [`fab/steerable_null_consolidated_8l_gerbers.zip`](fab/steerable_null_consolidated_8l_gerbers.zip)
- **KiCad 10 PCB & DRC Proof:** [`kicad/steerable_null_consolidated_8l.kicad_pcb`](kicad/steerable_null_consolidated_8l.kicad_pcb) & [`kicad/drc.json`](kicad/drc.json)
- **Mechanical CAD, Cold Plate & Collision Audit:** [`mechanical/`](mechanical/) & [`mechanical/COLLISION_REPORT.md`](mechanical/COLLISION_REPORT.md)
- **SPICE Simulations:** [`sim/`](sim/) (`04_rev22_input_pi_filter.cir`, `02_rev21_fault_clamp.cir`, `03_rev21_corners_and_filter.cir`)
