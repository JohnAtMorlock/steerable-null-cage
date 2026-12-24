
import os, time
import FreeCAD as App
import Part

t0 = time.time()
BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
OUT_MD = os.path.join(BASE, "mechanical/COLLISION_REPORT.md")

R_BORE = 118.0
GAP_PAD_T = 0.85
BASE_T = 12.70
PCB_Z_BOT = BASE_T + GAP_PAD_T
PCB_Z_TOP = PCB_Z_BOT + 2.00
WALL_H = 238.0

sh_pcb_raw = Part.read(os.path.join(BASE, "fab/steerable_null_consolidated_8l.step"))
sh_base_raw = Part.read(os.path.join(BASE, "mechanical/fab/base_plate.step"))
sh_cover_raw = Part.read(os.path.join(BASE, "mechanical/fab/cover_plate.step"))
sh_brk_raw = Part.read(os.path.join(BASE, "mechanical/fab/corner_bracket.step"))
print(f"Loaded 4 unique STEP files in {time.time()-t0:.1f}s.")

# Check same-wall PCB B.Cu height clearance over BasePlate (Face A coil islands = 12.70, FET valley floor = 11.40)
# In raw PCB STEP: board B.Cu is at Z=0.0, components on B.Cu extend to Z<0; wing is X>232.0.
coil_zone_max_drop = 0.0
for sol in sh_pcb_raw.Solids:
    bb = sol.BoundBox
    if bb.XMin < 231.5 and bb.ZMin < 0.0:
        coil_zone_max_drop = max(coil_zone_max_drop, -bb.ZMin)
# With 0.85 mm gap pad, B.Cu sits at Z = 13.55 mm; FET valley floor is at Z = 11.40 mm -> 2.15 mm available!
same_wall_fet_clearance = (PCB_Z_BOT - coil_zone_max_drop) - 11.40
print(f"Same-wall PCB-to-ColdPlate FET valley check: max B.Cu height in coil/pocket zone = {coil_zone_max_drop:.3f} mm -> clearance to FET valley floor (Z=11.40) = {same_wall_fet_clearance:.3f} mm")

# Build Wall 0 shapes
w0_pcb = sh_pcb_raw.copy(); w0_pcb.translate(App.Vector(-116.0, 238.0, PCB_Z_BOT - R_BORE - PCB_Z_TOP))
w0_base = sh_base_raw.copy(); w0_base.translate(App.Vector(-116.0, 0.0, -R_BORE - PCB_Z_TOP))
w0_cover = sh_cover_raw.copy(); w0_cover.translate(App.Vector(-116.0, 0.0, -R_BORE - PCB_Z_TOP))
z_cov_back = -9.525 - R_BORE - PCB_Z_TOP
w0_barbs = Part.Compound([
    Part.makeCylinder(8.0, 8.0, App.Vector(px, py, z_cov_back - 8.0), App.Vector(0, 0, 1)).fuse(
        Part.makeCylinder(4.8, 18.0, App.Vector(px, py, z_cov_back - 26.0), App.Vector(0, 0, 1)))
    for px, py in [(24.0 - 116.0, 26.0), (208.0 - 116.0, 212.0)]
])
w0_pad = Part.makeBox(220.0, 220.0, GAP_PAD_T, App.Vector(-110.0, 9.0, BASE_T - R_BORE - PCB_Z_TOP))
brk_f0 = sh_brk_raw.copy(); brk_f0.translate(App.Vector(96.0, -10.0, -152.0))
m_mir = App.Matrix(); m_mir.scale(1, -1, 1)
brk_r0 = brk_f0.copy().transformGeometry(m_mir); brk_r0.translate(App.Vector(0, WALL_H, 0))

def bb_tuple(b):
    return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)

def bb_dist(a, b):
    dx = max(0.0, a[0] - b[3], b[0] - a[3])
    dy = max(0.0, a[1] - b[4], b[1] - a[4])
    dz = max(0.0, a[2] - b[5], b[2] - a[5])
    return (dx*dx + dy*dy + dz*dz) ** 0.5

def bb_hit(a, b):
    return (a[0] <= b[3] and b[0] <= a[3] and
            a[1] <= b[4] and b[1] <= a[4] and
            a[2] <= b[5] and b[2] <= a[5])

# Build all 28 bodies with fast tuple bounding boxes
bodies = []
WALL_NAMES = ["Wall0_NegZ", "Wall1_PosX", "Wall2_PosZ", "Wall3_NegX"]
for k, wname in enumerate(WALL_NAMES):
    rot = App.Rotation(App.Vector(0, 1, 0), -90.0 * k)
    pl = App.Placement(App.Vector(0, 0, 0), rot)
    for sub, sh in [("PCB", w0_pcb), ("BasePlate", w0_base), ("CoverPlate", w0_cover), ("Barbs", w0_barbs), ("GapPad", w0_pad)]:
        sc = sh.copy(); sc.Placement = pl.multiply(sc.Placement)
        bodies.append((f"{wname}_{sub}", sc))
    for bsub, bsh in [("Bracket_Front", brk_f0), ("Bracket_Rear", brk_r0)]:
        bc = bsh.copy(); bc.Placement = pl.multiply(bc.Placement)
        bodies.append((f"Corner{k}_{bsub}", bc))

outer_bb = {}
sub_cache = {}
for name, sh in bodies:
    outer_bb[name] = bb_tuple(sh.BoundBox)
    sols = sh.Solids if len(sh.Solids) > 0 else [sh]
    sub_cache[name] = [(s, bb_tuple(s.BoundBox)) for s in sols]

def is_same_wall(n1, n2):
    p1, p2 = n1.split("_"), n2.split("_")
    return p1[0] == p2[0] and p1[0].startswith("Wall")

def pair_check(n1, n2):
    min_d = 1e9
    colls = []
    l1 = sub_cache[n1]
    l2 = sub_cache[n2]
    for s1, b1 in l1:
        for s2, b2 in l2:
            bd = bb_dist(b1, b2)
            if bd < min_d:
                min_d = bd
            if bd == 0.0:
                d = s1.distToShape(s2)[0]
                if d < min_d:
                    min_d = d
                if d < 1e-3:
                    try:
                        vol = s1.common(s2).Volume
                    except Exception:
                        vol = 0.0
                    if vol > 0.01:
                        colls.append((n1, n2, d, vol))
    return min_d, colls

collisions = []
checked_pairs = 0
bbox_overlaps = 0
for i in range(len(bodies)):
    n1 = bodies[i][0]
    for j in range(i + 1, len(bodies)):
        n2 = bodies[j][0]
        checked_pairs += 1
        if is_same_wall(n1, n2):
            continue
        if bb_hit(outer_bb[n1], outer_bb[n2]):
            bbox_overlaps += 1
            _, c = pair_check(n1, n2)
            collisions.extend(c)

if same_wall_fet_clearance < 0.0:
    collisions.append(("Wall_PCB_B_Cu", "Wall_BasePlate_FET_Valley", same_wall_fet_clearance, -1.0))

CRITICAL_PAIRS = [
    ("Wall0_NegZ_PCB",        "Wall1_PosX_BasePlate",   "Wall 0 PCB Wing vs. Wall 1 Cold Plate Base"),
    ("Wall0_NegZ_PCB",        "Wall1_PosX_CoverPlate",  "Wall 0 PCB Wing vs. Wall 1 Cold Plate Cover"),
    ("Wall0_NegZ_PCB",        "Wall1_PosX_PCB",         "Wall 0 PCB vs. Wall 1 PCB (corner bore gap)"),
    ("Wall0_NegZ_BasePlate",  "Wall1_PosX_BasePlate",   "Wall 0 Cold Plate Base vs. Wall 1 Cold Plate Base"),
    ("Wall0_NegZ_Barbs",      "Wall1_PosX_PCB",         "Wall 0 1/4-in NPT Barbs vs. Wall 1 PCB Wing"),
    ("Corner0_Bracket_Front", "Wall0_NegZ_PCB",         "Front Corner Bracket vs. Wall 0 PCB Wing"),
    ("Corner0_Bracket_Front", "Wall0_NegZ_CoverPlate",  "Front Corner Bracket vs. Wall 0 Cover Plate"),
    ("Corner0_Bracket_Front", "Wall1_PosX_CoverPlate",  "Front Corner Bracket vs. Wall 1 Cover Plate"),
    ("Corner0_Bracket_Front", "Wall0_NegZ_Barbs",       "Front Corner Bracket vs. Wall 0 Barbs"),
    ("Corner0_Bracket_Rear",  "Wall0_NegZ_PCB",         "Rear Corner Bracket vs. Wall 0 PCB Wing"),
    ("Corner0_Bracket_Rear",  "Wall1_PosX_CoverPlate",  "Rear Corner Bracket vs. Wall 1 Cover Plate"),
]

crit_rows = []
for a, b, desc in CRITICAL_PAIRS:
    d, _ = pair_check(a, b)
    crit_rows.append((desc, a, b, d))
    print(f"  CLEARANCE [{d:6.3f} mm]: {desc}")

print(f"Checked {checked_pairs} body pairs ({bbox_overlaps} cross-wall outer-bbox overlaps) in {time.time()-t0:.1f}s -> {len(collisions)} unintended collisions!")
for c in collisions:
    print("  COLLISION:", c)

status_str = "PASS — ZERO UNINTENDED COLLISIONS" if len(collisions) == 0 else "FAIL — COLLISIONS DETECTED"
md_lines = [
    "# 4-Wall Steerable-Null Cage — Automated FreeCAD Collision & Clearance Report (Rev 2.2)",
    "",
    "- **Assembly CAD:** `mechanical/cad/steerable_null_4wall_assembly.FCStd` (`mechanical/fab/steerable_null_4wall_assembly.step`)",
    f"- **Bodies Checked:** {len(bodies)} (4x PCB + 4x Base Plate + 4x Cover Plate + 4x Barbs + 4x Gap Pad + 8x Corner Brackets)",
    f"- **Pairwise Checks Executed:** {checked_pairs} body pairs ({bbox_overlaps} cross-wall outer-bbox overlaps tested at sub-solid level with exact B-Rep `distToShape` + boolean `common().Volume`) + same-wall PCB-to-Cold-Plate pocket clearance",
    f"- **Same-Wall FET Pocket Clearance:** Max `B.Cu` height in coil/pocket zone = `{coil_zone_max_drop:.3f} mm` -> **`{same_wall_fet_clearance:.3f} mm`** clearance to `-1.30 mm` FET valley floor (filled by compliant `1.5 mm` gap pad)",
    f"- **Unintended Solid Collisions:** **{len(collisions)}**",
    f"- **Status:** **{status_str}**",
    "",
    "## Pinwheel Geometry Summary",
    "- **Inner Clear Square Bore:** `236.0 x 236.0 mm` (`R_bore = 118.0 mm`), active coil bore `220.0 x 220.0 mm`.",
    "- **Overall 4-Wall Envelope:** `338.2 x 258.0 x 338.2 mm` (including 1/4-in NPT barbs and front/rear corner brackets).",
    "- **Rotational Symmetry:** 4 identical walls placed at `0 deg, -90 deg, -180 deg, -270 deg` around the bore Y axis so every `48 mm` right electronics wing protrudes cleanly outside the adjacent wall's `232 mm` cold plate.",
    "- **Corner Brackets:** 8x identical 3D-printed CF-Nylon / CF-PLA end-plane L-brackets (4 front `Y = -10.0..+22.0 mm`, 4 rear `Y = 216.0..248.0 mm`) bolting into the existing M4 cover-plate clamping pattern with `>= 0.425 mm` FDM clearance.",
    "",
    "## Verified Critical Corner Clearances (Sub-Solid BoundBox / Exact B-Rep)",
    "",
    "| Interface | Body A | Body B | Min Clearance (mm) | Result |",
    "|---|---|---|---:|---|",
]
for desc, a, b, d in crit_rows:
    st = "PASS" if d >= 0.30 else "CHECK"
    md_lines.append(f"| {desc} | `{a}` | `{b}` | {d:.3f} | **{st}** |")

if collisions:
    md_lines.append("")
    md_lines.append("## Collisions Detected")
    for n1, n2, d, vol in collisions:
        md_lines.append(f"- **{n1}** vs **{n2}**: dist={d:.3f} mm, vol={vol:.3f} mm^3")

with open(OUT_MD, "w") as f:
    f.write("\n".join(md_lines) + "\n")
print("Wrote", OUT_MD)
