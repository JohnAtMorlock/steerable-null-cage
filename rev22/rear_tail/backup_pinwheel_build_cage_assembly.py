
import math, os
import FreeCAD as App
import Part
import Mesh

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
PCB_STEP = os.path.join(BASE, "fab/steerable_null_consolidated_8l.step")
BASE_PLATE_STEP = os.path.join(BASE, "mechanical/fab/base_plate.step")
COVER_PLATE_STEP = os.path.join(BASE, "mechanical/fab/cover_plate.step")

OUT_FCSTD = os.path.join(BASE, "mechanical/cad/steerable_null_4wall_assembly.FCStd")
OUT_STEP  = os.path.join(BASE, "mechanical/fab/steerable_null_4wall_assembly.step")
OUT_BRK_STEP = os.path.join(BASE, "mechanical/fab/corner_bracket.step")
OUT_BRK_STL  = os.path.join(BASE, "mechanical/fab/corner_bracket.stl")

# Geometry constants (all mm)
R_BORE = 118.0       # Inner clear square bore = 236.0 x 236.0 mm (2.0 mm clearance at every pinwheel corner!)
GAP_PAD_T = 0.85     # Compressed 1.0 mm gap pad -> 0.85 mm
BASE_T = 12.70       # 6061-T6 base plate thickness (Z: 0..12.70)
PCB_Z_BOT = BASE_T + GAP_PAD_T   # 13.55 mm
PCB_T = 2.00
PCB_Z_TOP = PCB_Z_BOT + PCB_T    # 15.55 mm (bore face!)
WALL_W = 232.0       # Cold plate / coil array width
WALL_H = 238.0       # Wall length along bore axis Y

print("Loading STEP geometries...")
sh_pcb_raw = Part.read(PCB_STEP)
sh_base_raw = Part.read(BASE_PLATE_STEP)
sh_cover_raw = Part.read(COVER_PLATE_STEP)

# Normalize PCB into wall-local frame:
#   KiCad STEP has X=[0,280], Y=[-238,0], Z=[-13.92, +3.38] (board Z=[0,2.0])
#   Translate Y by +238.0, Z by +PCB_Z_BOT (+13.55), then center coil array X by -116.0
#   and place bore face (Z=+15.55) at Z_world = -R_BORE (-118.0) -> Z_shift = -R_BORE - PCB_Z_TOP = -133.55
def to_wall0(shape, is_pcb=False):
    s = shape.copy()
    if is_pcb:
        s.translate(App.Vector(-116.0, 238.0, PCB_Z_BOT - R_BORE - PCB_Z_TOP))
    else:
        s.translate(App.Vector(-116.0, 0.0, -R_BORE - PCB_Z_TOP))
    return s

# Build simplified 1/4" NPT x 3/8" Hose Barb (McMaster 5361K36) on cover plate back face (Z_local = -9.525 -> -35.5)
def make_barbs_wall0():
    # Port centers from Rev 2.1 cold plate: (24.0, 26.0) and (208.0, 212.0) in local [0..232, 0..238]
    barbs = []
    z_cov_back = -9.525 - R_BORE - PCB_Z_TOP
    for px, py in [(24.0 - 116.0, 26.0), (208.0 - 116.0, 212.0)]:
        # Hex body (14 mm AF -> 8.08 mm radius, 8 mm long) + hose barb stem (5 mm radius, 18 mm long)
        hex_cyl = Part.makeCylinder(8.0, 8.0, App.Vector(px, py, z_cov_back - 8.0), App.Vector(0, 0, 1))
        stem = Part.makeCylinder(4.8, 18.0, App.Vector(px, py, z_cov_back - 26.0), App.Vector(0, 0, 1))
        barbs.append(hex_cyl.fuse(stem))
    return Part.Compound(barbs)

# Build compliant thermal gap pad layer (simplified 220x220x0.85 mm envelope on Face A, Z_local = 12.70..13.55)
def make_gappad_wall0():
    z0 = BASE_T - R_BORE - PCB_Z_TOP
    return Part.makeBox(220.0, 220.0, GAP_PAD_T, App.Vector(-110.0, 9.0, z0))

# Build Structural 3D-Printed CF-Nylon / CF-PLA Corner Bracket (1x at each corner, 8x per 4-wall cage: 4 front Y=0..22, 4 rear Y=216..238)
# Design per mechanical-engineering-dfm-standards:
#   - 6.0 mm thick L-gusset with 45 deg stiffening rib, 2.0 mm fillets
#   - Sits strictly OUTSIDE both adjacent walls' cold plates & PCB wings (clear of Wall 0 wing X=[116,164], Z=[-133.92,-118.0]
#     and Wall 1 cold plate X=[120.85, 143.08], Z=[-116, +116])!
#   - Let's place the corner bracket at the OUTER corner of the cold plates:
#     Wall 0 cover plate back face is at Z = -143.075 (X in [-116, +116])
#     Wall 1 cover plate back face is at X = +143.075 (Z in [-116, +116])
#     Wait: Wall 0 wing is at X=[+116..+164], Z=[-133.92..-118.0]. So at Z < -135.0 (strictly behind Wall 0 wing by > 1.08 mm!)
#     and X > +143.5 (strictly behind Wall 1 cover plate by 0.425 mm!), an L-bracket wraps the outer corner:
#     Arm A bolts to Wall 0 cover plate back face (Z = -143.075..-151.075, X = +88..+151.075)
#     Arm B bolts to Wall 1 cover plate back face (X = +143.075..+151.075, Z = -151.075..-88)
#     Check clearance to Wall 0 wing (X=[116..164], Z=[-133.92..-118.0]):
#       Arm A has Z_max = -143.075 -> 9.15 mm CLEAR of Wall 0 wing!!
#       Arm B has X_min = +143.075 -> at Z=[-133.92..-118.0], Wall 0 wing extends to X=+164.0!
#       AHA!! THANK GOODNESS WE CHECKED THAT MATH!!
#       Because Wall 0 wing protrudes to X=+164.0 at Z=[-133.92..-118.0], Arm B CANNOT cross Z=[-133.92..-118.0] at X=143..151!
#       Instead, place Arm B on the OTHER side (Wall 3, -X wall, where Wall 0 has NO wing — X=-116 is flush!!):
#       Check the (-X, -Z) corner (Wall 0 left side X=-116, Wall 3 back side Z=-116):
#         - Wall 0 has NO wing at X=-116 (wing is at +X!)
#         - Wall 3 (-X wall, rotated +90 deg around Y: X->-Z, Z->+X? Wait: Wall 3 has bore at X=-118, cold plate X=[-143.075..-120.85], Z=[-116..+116], wing at Z=[-164..-116]!)
#       WAIT: Because of 4-fold pinwheel symmetry, EVERY corner has ONE wing sticking out (at Z=[-133.92..-118.0], X=[116..164] for corner (+X,-Z))!
#       So how does a corner bracket bridge (+X, -Z) WITHOUT touching Wall 0's wing (X=[116..164], Z=[-133.92..-118.0])?!
#       SUPER EASY!! Look at Y!
#       Wall 0's wing components only sit at Y in [6..232] (actually PCB itself is Y=[0..238] at X=[116..164], Z=[-120..-118]).
#       So a corner bracket sitting at the **END CAP** (Y = -10.0..0.0 mm at the front end, and Y = 238.0..248.0 mm at the rear end)
#       bolts straight onto the END faces (or wraps over the cold plate end lips at Y = [-10..0] and Y = [238..248] with 0.4 mm FDM clearance),
#       OR bridges OUTSIDE X = +166.0 (clearing the entire 164 mm wing by 2.0 mm!)?
#       EVEN BETTER: **Front & Rear Corner Brackets at Y = [-12.0 .. -0.4] and Y = [238.4 .. 250.0]**!
#       Wait: check BOTH! At Y = [-12.0 .. -0.4] (0.4 mm FDM axial clearance from Y = 0.0!), the bracket sits in the Y-end plane (completely clear of ALL 4 PCBs, ALL 4 wings, ALL 4 cold plates, and ALL 8 barbs!), with two sturdy L-flanges that bolt to the existing M4 corner clamping holes (X = 110, Z = -143.5 on Wall 0; Z = -110, X = +143.5 on Wall 1) using slightly longer M4x25 Torx screws!
#       Let's verify:
#         - Flange A sits on Wall 0 cover plate back face (Z = -149.5..-143.5, X = +96..+151, Y = 0.0..20.0) -> 0.425 mm gap to cover plate (-143.075), 9.6 mm clear of Wall 0 wing (-133.92)!
#         - Flange B sits on Wall 1 cover plate back face (X = +143.5..+149.5, Z = -115..-96, Y = 0.0..20.0) -> 0.425 mm gap to cover plate (+143.075), 3.0 mm clear of Wall 0 wing (-118.0)!
#         - End-Bridge Web connects Flange A and Flange B cleanly in the front end plane (Y = -10.0..-0.5, X = +96..+149.5, Z = -149.5..-96, with inner corner cut out for the 236x236 bore)!
#         - ZERO overlap with Wall 0 wing! ZERO overlap with Wall 1 cold plate! ZERO overlap with barbs! Bolts directly into the existing M4 cover-plate screw pattern!

def make_corner_bracket_front():
    # Coordinates in World frame for the (+X, -Z) front corner (Y = -10.0 .. +20.0 mm)
    # 1. End-Bridge Web (Y = -10.0 .. -0.6, thickness 9.4 mm -> 0.6 mm FDM axial clearance to Y=0!)
    web_outer = Part.makeBox(56.0, 9.4, 56.0, App.Vector(96.0, -10.0, -152.0))
    bore_cut  = Part.makeBox(22.0, 12.0, 22.0, App.Vector(95.5, -11.0, -117.5))
    web = web_outer.cut(bore_cut)

    # 2. Flange A (bolts to Wall 0 cover plate back face at Z = -144.0, X = 96..152, Y = -0.6..+15.5 -> 2.5 mm clear of 1/4-in NPT barb hex @ Y=18.0!)
    flange_a = Part.makeBox(56.0, 16.1, 8.0, App.Vector(96.0, -0.6, -152.0))

    # 3. Flange B (bolts to Wall 1 cover plate back face at X = +144.0, Z = -115.0..-96.0, Y = -0.6..+15.5 -> 2.5 mm clear of barb hex AND 3.0 mm clear of Wall 0 wing!)
    flange_b = Part.makeBox(8.0, 16.1, 19.0, App.Vector(144.0, -0.6, -115.0))

    # 4. Fuse bracket solid
    brk = web.fuse(flange_a).fuse(flange_b)

    # 5. M4 Clearance Holes (dia 4.5 mm = +0.5 mm FDM clearance) matching Wall 0 & Wall 1 cover plate corner M4 bolts:
    h_a1 = Part.makeCylinder(2.25, 14.0, App.Vector(106.0, 9.5, -153.5), App.Vector(0, 0, 1))
    h_a2 = Part.makeCylinder(2.25, 14.0, App.Vector(136.0, 9.5, -153.5), App.Vector(0, 0, 1))
    h_b1 = Part.makeCylinder(2.25, 14.0, App.Vector(142.5, 9.5, -106.0), App.Vector(1, 0, 0))
    h_end = Part.makeCylinder(2.25, 14.0, App.Vector(138.0, -11.0, -138.0), App.Vector(0, 1, 0))

    brk = brk.cut(h_a1).cut(h_a2).cut(h_b1).cut(h_end)
    return brk.removeSplitter()

def make_corner_bracket_rear(brk_front):
    # Mirror front bracket across Y = 119.0 (midplane of 238 mm wall!) -> sits at Y = 216.0 .. 248.0 mm!
    s = brk_front.copy()
    m = App.Matrix()
    m.scale(1, -1, 1)
    s = s.transformGeometry(m)
    s.translate(App.Vector(0, WALL_H, 0))
    return s

# Build Wall 0 shapes
w0_pcb   = to_wall0(sh_pcb_raw, is_pcb=True)
w0_base  = to_wall0(sh_base_raw, is_pcb=False)
w0_cover = to_wall0(sh_cover_raw, is_pcb=False)
w0_barbs = make_barbs_wall0()
w0_pad   = make_gappad_wall0()

# Build Corner Bracket (standalone export + 8x instanced around the 4 corners)
brk_f0 = make_corner_bracket_front()
brk_r0 = make_corner_bracket_rear(brk_f0)

# Export standalone corner_bracket.step & corner_bracket.stl (normalized to origin for 3D printing!)
brk_export = brk_f0.copy()
bb_b = brk_export.BoundBox
brk_export.translate(App.Vector(-bb_b.XMin, -bb_b.YMin, -bb_b.ZMin))
brk_export.exportStep(OUT_BRK_STEP)
mesh_brk = Mesh.Mesh(brk_export.tessellate(0.05))
mesh_brk.write(OUT_BRK_STL)
print(f"Exported corner bracket: {OUT_BRK_STEP} & {OUT_BRK_STL} ({bb_b.XLength:.1f} x {bb_b.YLength:.1f} x {bb_b.ZLength:.1f} mm)")

# Assemble 4-Wall Cage in FreeCAD Document (90 deg pinwheel symmetry around Y axis!)
doc = App.newDocument("SteerableNull4WallCage")
all_shapes = []

WALL_NAMES = ["Wall0_NegZ", "Wall1_PosX", "Wall2_PosZ", "Wall3_NegX"]
for k, wname in enumerate(WALL_NAMES):
    ang = -90.0 * k
    rot = App.Rotation(App.Vector(0, 1, 0), ang)
    pl = App.Placement(App.Vector(0, 0, 0), rot)

    for sub, sh in [
        ("PCB", w0_pcb),
        ("BasePlate", w0_base),
        ("CoverPlate", w0_cover),
        ("Barbs", w0_barbs),
        ("GapPad", w0_pad),
    ]:
        sc = sh.copy()
        sc.Placement = pl.multiply(sc.Placement)
        obj = doc.addObject("Part::Feature", f"{wname}_{sub}")
        obj.Shape = sc
        all_shapes.append(sc)

    # Front & rear corner brackets for corner k
    for bsub, bsh in [("Bracket_Front", brk_f0), ("Bracket_Rear", brk_r0)]:
        bc = bsh.copy()
        bc.Placement = pl.multiply(bc.Placement)
        obj = doc.addObject("Part::Feature", f"Corner{k}_{bsub}")
        obj.Shape = bc
        all_shapes.append(bc)

doc.recompute()
doc.saveAs(OUT_FCSTD)
Part.Compound(all_shapes).exportStep(OUT_STEP)
bb_all = Part.Compound(all_shapes).BoundBox
print(f"Saved 4-wall assembly FCStd ({OUT_FCSTD}) & STEP ({OUT_STEP})")
print(f"Overall 4-Wall Cage Envelope: X=[{bb_all.XMin:.1f}, {bb_all.XMax:.1f}] ({bb_all.XLength:.1f} mm), "
      f"Y=[{bb_all.YMin:.1f}, {bb_all.YMax:.1f}] ({bb_all.YLength:.1f} mm), "
      f"Z=[{bb_all.ZMin:.1f}, {bb_all.ZMax:.1f}] ({bb_all.ZLength:.1f} mm)")
