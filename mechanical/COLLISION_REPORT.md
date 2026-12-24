# 4-Wall Steerable-Null Cage — Automated FreeCAD Collision & Clearance Report (Rev 2.2, Rear-Tail Assembly)

- **Assembly CAD:** `mechanical/cad/steerable_null_4wall_assembly.FCStd` (`mechanical/fab/steerable_null_4wall_assembly.step`)
- **Bodies Checked:** 28 (4x PCB + 4x Base Plate + 4x Cover Plate + 4x McMaster-Carr 7397N307 90° Swivel Push-to-Connect Elbows + 4x Gap Pad + 8x Corner Brackets)
- **Pairwise Checks Executed:** 378 body pairs, exact OpenCASCADE B-Rep distToShape() + boolean common().Volume at sub-solid level for all non-intended pairs within 30 mm outer bounding-box distance
- **Unintended Solid Collisions:** **0**
- **Minimum Corner-Bracket to PCB Clearance:** **10.855 mm** (requirement >= 0.5 mm)
- **Minimum Corner-Bracket to McMaster-Carr 7397N307 90° Swivel Push-to-Connect Elbow Clearance:** **1.185 mm**
- **Status:** **PASS — 0 UNINTENDED COLLISIONS**

## Rear-Tail Geometry Summary
- **Orientation:** each unchanged Rev 2.2 280 x 238 mm wall PCB and its 232 x 238 mm cold plate is rotated 90 deg in-plane, so the 238 mm dimension spans the bore width and the 48 mm electronics tail (USB-B, 48 V input, J_SPI) of **all four walls** points straight out the rear (Y = 232..280 mm).
- **Inner Clear Square Bore:** 240.0 x 240.0 mm (bore faces at +/-120.0 mm), active coil bore 220.0 x 220.0 mm.
- **Overall Envelope:** 345.7 x 288.0 x 345.7 mm (X x Y x Z, including 7397N307 elbows and front corner brackets).
- **Symmetry:** 4 identical walls at 0, 90, 180, 270 deg about the bore Y axis; non-pinwheel square cross-section.
- **Coolant ports & fittings:** both 1/4-in NPT ports of each cold plate sit at Y = 31 mm (front end) after the 90 deg rotation and accept McMaster-Carr **7397N307** short 90° swivel push-to-connect elbows (10 mm Tube OD x 1/4-in Universal Male, nickel-plated brass, Buna-N O-ring, 290 psi @ 72 °F) oriented rearward (+Y) parallel to the cover plate toward the back manifold. The front corner brackets end at Y = 20 mm, leaving generous clearance. The cold-plate machining is unchanged.
- **Corner Brackets:** 8x identical 3D-printed CF-Nylon / CF-PLA outer-corner L-brackets (4 front Y = -8..20 mm, 4 rear Y = 212..240 mm, on the cold-plate section ahead of the rear tails), M4 clearance holes on the existing cover-plate M4 pattern, bracket faces standing 0.5 mm off the cover plates for FDM tolerance.

## Intended Same-Wall Contacts (excluded from collision count)

Within one wall the PCB, gap pad, base plate, cover plate and 7397N307 elbows are deliberately stacked or bolted together; overlaps between bottom-side PCB solids and cold-plate features are designed thermal-interface contacts.

- `Wall0_NegZ_PCB` <-> `Wall0_NegZ_BasePlate`: 336 overlapping solid pairs (designed stack)
- `Wall0_NegZ_PCB` <-> `Wall0_NegZ_GapPad`: 729 overlapping solid pairs (designed stack)
- `Wall0_NegZ_BasePlate` <-> `Wall0_NegZ_CoverPlate`: 1 overlapping solid pairs (designed stack)
- `Wall0_NegZ_BasePlate` <-> `Wall0_NegZ_GapPad`: 1 overlapping solid pairs (designed stack)
- `Wall0_NegZ_CoverPlate` <-> `Wall0_NegZ_Barbs`: 2 overlapping solid pairs (designed stack)
- `Wall1_PosX_PCB` <-> `Wall1_PosX_BasePlate`: 336 overlapping solid pairs (designed stack)
- `Wall1_PosX_PCB` <-> `Wall1_PosX_GapPad`: 729 overlapping solid pairs (designed stack)
- `Wall1_PosX_BasePlate` <-> `Wall1_PosX_CoverPlate`: 1 overlapping solid pairs (designed stack)
- `Wall1_PosX_BasePlate` <-> `Wall1_PosX_GapPad`: 1 overlapping solid pairs (designed stack)
- `Wall1_PosX_CoverPlate` <-> `Wall1_PosX_Barbs`: 2 overlapping solid pairs (designed stack)
- `Wall2_PosZ_PCB` <-> `Wall2_PosZ_BasePlate`: 336 overlapping solid pairs (designed stack)
- `Wall2_PosZ_PCB` <-> `Wall2_PosZ_GapPad`: 729 overlapping solid pairs (designed stack)
- `Wall2_PosZ_BasePlate` <-> `Wall2_PosZ_CoverPlate`: 1 overlapping solid pairs (designed stack)
- `Wall2_PosZ_BasePlate` <-> `Wall2_PosZ_GapPad`: 1 overlapping solid pairs (designed stack)
- `Wall2_PosZ_CoverPlate` <-> `Wall2_PosZ_Barbs`: 2 overlapping solid pairs (designed stack)
- `Wall3_NegX_PCB` <-> `Wall3_NegX_BasePlate`: 336 overlapping solid pairs (designed stack)
- `Wall3_NegX_PCB` <-> `Wall3_NegX_GapPad`: 729 overlapping solid pairs (designed stack)
- `Wall3_NegX_BasePlate` <-> `Wall3_NegX_CoverPlate`: 1 overlapping solid pairs (designed stack)
- `Wall3_NegX_BasePlate` <-> `Wall3_NegX_GapPad`: 1 overlapping solid pairs (designed stack)
- `Wall3_NegX_CoverPlate` <-> `Wall3_NegX_Barbs`: 2 overlapping solid pairs (designed stack)

## Corner Bracket to PCB Clearances

| Bracket | PCB | Clearance (mm) | Result |
|---|---|---:|---|
| `Corner0_Bracket_Rear` | `Wall1_PosX_PCB` | 10.855 | **PASS** |
| `Corner2_Bracket_Rear` | `Wall3_NegX_PCB` | 10.855 | **PASS** |
| `Corner1_Bracket_Rear` | `Wall2_PosZ_PCB` | 10.855 | **PASS** |
| `Corner3_Bracket_Rear` | `Wall0_NegZ_PCB` | 10.855 | **PASS** |
| `Corner1_Bracket_Rear` | `Wall1_PosX_PCB` | 22.656 | **PASS** |
| `Corner3_Bracket_Rear` | `Wall3_NegX_PCB` | 22.656 | **PASS** |
| `Corner2_Bracket_Rear` | `Wall2_PosZ_PCB` | 22.656 | **PASS** |
| `Corner0_Bracket_Rear` | `Wall0_NegZ_PCB` | 22.656 | **PASS** |
| `Corner1_Bracket_Front` | `Wall1_PosX_PCB` | 22.993 | **PASS** |
| `Corner3_Bracket_Front` | `Wall3_NegX_PCB` | 22.993 | **PASS** |
| `Corner2_Bracket_Front` | `Wall2_PosZ_PCB` | 22.993 | **PASS** |
| `Corner0_Bracket_Front` | `Wall0_NegZ_PCB` | 22.993 | **PASS** |
| `Corner0_Bracket_Front` | `Wall1_PosX_PCB` | 23.098 | **PASS** |
| `Corner2_Bracket_Front` | `Wall3_NegX_PCB` | 23.098 | **PASS** |
| `Corner1_Bracket_Front` | `Wall2_PosZ_PCB` | 23.098 | **PASS** |
| `Corner3_Bracket_Front` | `Wall0_NegZ_PCB` | 23.098 | **PASS** |

## Corner Bracket to 7397N307 90° Swivel Push-to-Connect Elbow Clearances

| Bracket | Elbows | Clearance (mm) | Result |
|---|---|---:|---|
| `Corner0_Bracket_Front` | `Wall0_NegZ_Barbs` | 1.185 | **PASS** |
| `Corner0_Bracket_Front` | `Wall1_PosX_Barbs` | 1.185 | **PASS** |
| `Corner1_Bracket_Front` | `Wall1_PosX_Barbs` | 1.185 | **PASS** |
| `Corner1_Bracket_Front` | `Wall2_PosZ_Barbs` | 1.185 | **PASS** |
| `Corner2_Bracket_Front` | `Wall2_PosZ_Barbs` | 1.185 | **PASS** |
| `Corner2_Bracket_Front` | `Wall3_NegX_Barbs` | 1.185 | **PASS** |
| `Corner3_Bracket_Front` | `Wall0_NegZ_Barbs` | 1.185 | **PASS** |
| `Corner3_Bracket_Front` | `Wall3_NegX_Barbs` | 1.185 | **PASS** |

## Wall-to-Wall Clearances (nearest 12 pairs)

| Body A | Body B | Clearance (mm) |
|---|---|---:|
| `Wall0_NegZ_PCB` | `Wall3_NegX_PCB` | 1.612 |
| `Wall1_PosX_PCB` | `Wall2_PosZ_PCB` | 1.612 |
| `Wall0_NegZ_PCB` | `Wall1_PosX_PCB` | 1.612 |
| `Wall2_PosZ_PCB` | `Wall3_NegX_PCB` | 1.612 |
| `Wall1_PosX_PCB` | `Wall2_PosZ_BasePlate` | 4.015 |
| `Wall0_NegZ_PCB` | `Wall3_NegX_BasePlate` | 4.015 |
| `Wall2_PosZ_PCB` | `Wall3_NegX_BasePlate` | 4.015 |
| `Wall1_PosX_BasePlate` | `Wall2_PosZ_PCB` | 4.015 |
| `Wall0_NegZ_BasePlate` | `Wall3_NegX_PCB` | 4.015 |
| `Wall0_NegZ_PCB` | `Wall1_PosX_BasePlate` | 4.015 |
| `Wall2_PosZ_BasePlate` | `Wall3_NegX_PCB` | 4.015 |
| `Wall0_NegZ_BasePlate` | `Wall1_PosX_PCB` | 4.015 |

## Unintended Collisions Detected

None.
