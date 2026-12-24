
"""Rev 2.2 rear-tail 4-wall cage assembly (symmetric, non-pinwheel).

All four Rev 2.2 wall PCBs (unchanged) + 232 x 238 cold plates are rotated 90 deg in-plane so the
238 mm dimension spans the bore width and the 48 mm electronics tail (USB-B, 48 V input, J_SPI)
of every wall sticks straight out the rear (+Y = 232..280 mm).
"""
import os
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

R_BORE = 120.0        # clear square bore 240.0 x 240.0 mm
GAP_PAD_T = 0.85
BASE_T = 12.70
PCB_Z_BOT = BASE_T + GAP_PAD_T      # 13.55
PCB_T = 2.00
PCB_Z_TOP = PCB_Z_BOT + PCB_T       # 15.55 (bore face)
COVER_T = 9.525
HALF_W = 119.0        # 238 mm wall width / 2
COLD_L = 232.0        # cold plate length along bore axis
PCB_L = 280.0         # PCB length along bore axis (232 + 48 tail)
Z_SHIFT = -R_BORE - PCB_Z_TOP       # cold-plate local Z -> world
Z_OUT = -(R_BORE + PCB_Z_TOP + COVER_T)   # cover back face (outer) = -145.075

def rot90(shape):
    s = shape.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90.0)
    return s

def wall0_pcb(raw):
    # raw KiCad STEP: X 0..280 (tail X 232..280), Y -238..0, board Z 0..2
    s = rot90(raw)                      # -> X 0..238, Y 0..280 (tail Y 232..280)
    s.translate(App.Vector(-HALF_W, 0.0, PCB_Z_BOT + Z_SHIFT))
    return s

def wall0_plate(raw):
    # raw plate: X 0..232, Y 0..238 -> rotate -> X -238..0, Y 0..232
    s = rot90(raw)
    s.translate(App.Vector(HALF_W, 0.0, Z_SHIFT))
    return s

def make_elbows_wall0():
    # McMaster 7397N307: short 90 deg elbow adapter, intermittent swivel, push-to-connect 10 mm tube OD
    # x 1/4 in universal male thread, nickel-plated brass. Modeled envelope (mm):
    #   - 1/4 NPT male thread stub engaged into the cover-plate port (8 mm into the plate)
    #   - hex base 17 mm across flats (corner radius 9.81), 7 mm tall, seated on the cover back face
    #   - swivel elbow body dia 17.5 mm continuing outward, elbow center 19 mm off the cover face
    #   - push-to-connect socket dia 16.5 mm running rearward (+Y), release ring dia 17.5 mm at its end
    # Cover ports after the 90 deg rotation: (X, Y) = (-92, 31), (+92, 31).
    import math
    elbows = []
    zb = Z_OUT
    for px in (-92.0, 92.0):
        py = 31.0
        thread = Part.makeCylinder(6.4, 8.0, App.Vector(px, py, zb), App.Vector(0, 0, 1))
        hexpts = []
        for i in range(6):
            a = math.radians(60 * i + 30)
            hexpts.append(App.Vector(px + 9.815 * math.cos(a), py + 9.815 * math.sin(a), zb))
        hexwire = Part.makePolygon(hexpts + [hexpts[0]])
        hexb = Part.Face(hexwire).extrude(App.Vector(0, 0, -7.0))
        body = Part.makeCylinder(8.75, 13.0, App.Vector(px, py, zb - 19.0), App.Vector(0, 0, 1))
        zc = zb - 19.0
        socket = Part.makeCylinder(8.25, 20.0, App.Vector(px, py, zc), App.Vector(0, 1, 0))
        ring = Part.makeCylinder(8.75, 4.0, App.Vector(px, py + 20.0, zc), App.Vector(0, 1, 0))
        tube = Part.makeCylinder(5.0, 12.0, App.Vector(px, py + 24.0, zc), App.Vector(0, 1, 0))
        e = thread.fuse(hexb).fuse(body).fuse(socket).fuse(ring).fuse(tube)
        elbows.append(e.removeSplitter())
    return Part.Compound(elbows)


def make_gappad_wall0():
    # 220 x 220 active coil area: X -110..110, Y 6..226
    return Part.makeBox(220.0, 220.0, GAP_PAD_T, App.Vector(-110.0, 6.0, BASE_T + Z_SHIFT))

# ---------------- Corner bracket (front, corner +X/-Z) ----------------
# Outer corner block outside both cover-plate back faces, joined by a 45-degree chamfer web.
XA0, XA1 = 69.0, 154.0          # extent along wall-0 outer face
ZB1, ZB0 = -69.0, -154.0        # extent along wall-1 outer face
ZO = Z_OUT                      # -145.075
XI = -Z_OUT                     # +145.075
FL_T = 6.0
WEB_T = 8.0
GAP = 0.5                       # bracket inner faces stand 0.5 mm off the cover plates (>= 0.3 FDM)

# Styling (Rev 2.2 stylized corner bracket, Dec 24 2026):
#   flange thickness 6.0 -> 8.0 mm (outward only) so >= 5 mm of flange remains under the M4 countersink
#   outer L-corner fillet R 5.0, inner L-corner fillet R 3.0 (replaces the 2 x 2 mm inner relief chamfer)
#   1.75 x 45 deg chamfers on exposed outer edges; flange toes extended from X/|Z| = 72 to 69 so the
#   closed-hole countersink keeps a >= 1.0 mm flat rim inside the chamfer
#   end-hole (Y = 18) clipping fixed by R 7.5 mm rounded end lugs concentric with the Y = 18 holes,
#   reaching Y = 25.5, clear of the 7397N307 elbows (which start at Y = 21.19 near the flange toes)
#   ISO 10642 M4 countersink: dia 8.8 x 0.25 mm cylindrical lead-in + 90 deg cone down to the dia 4.5 bore
#   the 0.425 mm flange end strips (X 151.575..154 / Z -154..-151.575) are absorbed by the 8 mm flange
BRK_FL_T = 8.0
BRK_R_OUT = 5.0
BRK_R_IN = 3.0
BRK_CHAMFER = 1.75
BRK_LUG_R = 7.5
BRK_BORE_R = 2.25
BRK_CSK_R = 4.4
BRK_CSK_LEAD = 0.25

def _brk_profile_wire(y):
    import math
    zo = ZO - GAP
    xi = XI + GAP
    zf = zo - BRK_FL_T
    xf = xi + BRK_FL_T
    k = math.sqrt(0.5)
    Ro, Ri = BRK_R_OUT, BRK_R_IN
    P = lambda x, z: App.Vector(x, y, z)
    E = []
    E.append(Part.makeLine(P(XA0, zf), P(xf - Ro, zf)))
    E.append(Part.Arc(P(xf - Ro, zf), P(xf - Ro + Ro * k, zf + Ro - Ro * k), P(xf, zf + Ro)).toShape())
    E.append(Part.makeLine(P(xf, zf + Ro), P(xf, ZB1)))
    E.append(Part.makeLine(P(xf, ZB1), P(xi, ZB1)))
    E.append(Part.makeLine(P(xi, ZB1), P(xi, zo + Ri)))
    E.append(Part.Arc(P(xi, zo + Ri), P(xi - Ri + Ri * k, zo + Ri - Ri * k), P(xi - Ri, zo)).toShape())
    E.append(Part.makeLine(P(xi - Ri, zo), P(XA0, zo)))
    E.append(Part.makeLine(P(XA0, zo), P(XA0, zf)))
    return Part.Wire(E)

def _brk_edge_angle(sol, e):
    import math
    fs = sol.ancestorsOfType(e, Part.Face)
    if len(fs) != 2:
        return None
    m = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
    ns = []
    for f in fs:
        u, v = f.Surface.parameter(m)
        ns.append(f.normalAt(u, v))
    return math.degrees(ns[0].getAngle(ns[1]))

def _brk_on_plane(e, axis, val, tol=1e-4):
    g = lambda p: getattr(p, axis) if hasattr(p, axis) else getattr(p, axis.lower())
    m = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
    return all(abs(g(v) - val) < tol for v in e.Vertexes) and abs(g(m) - val) < tol

def make_corner_bracket_front():
    import math
    zo = ZO - GAP
    xi = XI + GAP
    zf = zo - BRK_FL_T
    xf = xi + BRK_FL_T
    y0, y1 = -WEB_T, 20.0
    body = Part.Face(_brk_profile_wire(y0)).extrude(App.Vector(0, y1 - y0, 0)).removeSplitter()
    sol = body.Solids[0]
    # 45 deg chamfers on exposed outer edges; wall-facing (mating) face boundaries stay sharp
    sel = []
    for e in sol.Edges:
        a = _brk_edge_angle(sol, e)
        if a is None or abs(a - 90.0) > 1.0:
            continue
        if _brk_on_plane(e, "Z", zo) or _brk_on_plane(e, "X", xi):
            continue
        sel.append(e)
    lugA = Part.makeCylinder(BRK_LUG_R, BRK_FL_T, App.Vector(111.0, 18.0, zf), App.Vector(0, 0, 1))
    lugB = Part.makeCylinder(BRK_LUG_R, BRK_FL_T, App.Vector(xi, 18.0, -111.0), App.Vector(1, 0, 0))
    sol = sol.fuse(lugA).fuse(lugB).removeSplitter()
    if sol.ShapeType != "Solid":
        sol = sol.Solids[0]
    sel = []
    for e in sol.Edges:
        a = _brk_edge_angle(sol, e)
        if a is None or abs(a - 90.0) > 1.0:
            continue
        if _brk_on_plane(e, "Z", zo) or _brk_on_plane(e, "X", xi):
            continue
        sel.append(e)
    brk = sol.makeChamfer(BRK_CHAMFER, sel)
    # M4 clearance bores (dia 4.5) on the existing cover-plate M4 pattern
    for hx in (77.0, 111.0):
        hy = 8.0 if hx == 77.0 else 18.0
        brk = brk.cut(Part.makeCylinder(BRK_BORE_R, BRK_FL_T + 4.0, App.Vector(hx, hy, zf - 2.0), App.Vector(0, 0, 1)))
    for hz in (-77.0, -111.0):
        hy = 8.0 if hz == -77.0 else 18.0
        brk = brk.cut(Part.makeCylinder(BRK_BORE_R, BRK_FL_T + 4.0, App.Vector(xi - 2.0, hy, hz), App.Vector(1, 0, 0)))
    # ISO 10642 / DIN 7991 M4 countersinks on the outer faces
    cone_h = BRK_CSK_R - BRK_BORE_R
    for hx in (77.0, 111.0):
        hy = 8.0 if hx == 77.0 else 18.0
        brk = brk.cut(Part.makeCylinder(BRK_CSK_R, BRK_CSK_LEAD + 0.01, App.Vector(hx, hy, zf - 0.01), App.Vector(0, 0, 1)))
        brk = brk.cut(Part.makeCone(BRK_CSK_R, BRK_BORE_R, cone_h, App.Vector(hx, hy, zf + BRK_CSK_LEAD), App.Vector(0, 0, 1)))
    for hz in (-77.0, -111.0):
        hy = 8.0 if hz == -77.0 else 18.0
        brk = brk.cut(Part.makeCylinder(BRK_CSK_R, BRK_CSK_LEAD + 0.01, App.Vector(xf + 0.01, hy, hz), App.Vector(-1, 0, 0)))
        brk = brk.cut(Part.makeCone(BRK_CSK_R, BRK_BORE_R, cone_h, App.Vector(xf - BRK_CSK_LEAD, hy, hz), App.Vector(-1, 0, 0)))
    try:
        brk = brk.removeSplitter()
    except Exception:
        pass
    if brk.ShapeType == "Compound" and len(brk.Solids) == 1:
        brk = brk.Solids[0]
    return brk

def make_corner_bracket_rear(brk_front):
    s = brk_front.copy()
    m = App.Matrix()
    m.scale(1, -1, 1)
    s = s.transformGeometry(m)
    s.translate(App.Vector(0, COLD_L, 0))
    return s

print("Loading STEP geometries...")
pcb = wall0_pcb(Part.read(PCB_STEP))
base = wall0_plate(Part.read(BASE_PLATE_STEP))
cover = wall0_plate(Part.read(COVER_PLATE_STEP))
barbs = make_elbows_wall0()
pad = make_gappad_wall0()
for n, s in [("pcb", pcb), ("base", base), ("cover", cover), ("barbs", barbs)]:
    b = s.BoundBox
    print(n, "X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))

brk_f = make_corner_bracket_front()
brk_r = make_corner_bracket_rear(brk_f)
b = brk_f.BoundBox
print("bracket front X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))
b = brk_r.BoundBox
print("bracket rear  X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax))

brk_export = brk_f.copy()
bb_b = brk_export.BoundBox
brk_export.translate(App.Vector(-bb_b.XMin, -bb_b.YMin, -bb_b.ZMin))
brk_export.exportStep(OUT_BRK_STEP)
Mesh.Mesh(brk_export.tessellate(0.05)).write(OUT_BRK_STL)

doc = App.newDocument("SteerableNull4WallCageRearTail")
all_shapes = []
WALL_NAMES = ["Wall0_NegZ", "Wall1_PosX", "Wall2_PosZ", "Wall3_NegX"]
for k, wname in enumerate(WALL_NAMES):
    pl = App.Placement(App.Vector(0, 0, 0), App.Rotation(App.Vector(0, 1, 0), -90.0 * k))
    for sub, sh in [("PCB", pcb), ("BasePlate", base), ("CoverPlate", cover), ("Barbs", barbs), ("GapPad", pad)]:
        sc = sh.copy(); sc.Placement = pl.multiply(sc.Placement)
        o = doc.addObject("Part::Feature", f"{wname}_{sub}"); o.Shape = sc
        all_shapes.append(sc)
    for bsub, bsh in [("Bracket_Front", brk_f), ("Bracket_Rear", brk_r)]:
        bc = bsh.copy(); bc.Placement = pl.multiply(bc.Placement)
        o = doc.addObject("Part::Feature", f"Corner{k}_{bsub}"); o.Shape = bc
        all_shapes.append(bc)
doc.recompute()
doc.saveAs(OUT_FCSTD)
comp = Part.Compound(all_shapes)
comp.exportStep(OUT_STEP)
b = comp.BoundBox
print("Envelope X %.1f..%.1f (%.1f) Y %.1f..%.1f (%.1f) Z %.1f..%.1f" % (b.XMin, b.XMax, b.XLength, b.YMin, b.YMax, b.YLength, b.ZMin, b.ZMax))
