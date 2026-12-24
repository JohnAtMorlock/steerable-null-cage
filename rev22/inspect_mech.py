
import FreeCAD as App, Part
B="/workspace/weekly-john/hardware/steerable-null-consolidated-8l/"
for f in ["fab/steerable_null_consolidated_8l.step","mechanical/fab/base_plate.step","mechanical/fab/cover_plate.step","mechanical/fab/corner_bracket.step"]:
    s=Part.read(B+f); b=s.BoundBox
    print(f, "solids",len(s.Solids), "BB X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f"%(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax))
pcb=Part.read(B+"fab/steerable_null_consolidated_8l.step")
# solids in tail region X>232
for sol in pcb.Solids:
    b=sol.BoundBox
    if b.XMax>232.5:
        print("  tail solid X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f"%(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax))
for f in ["mechanical/fab/base_plate.step","mechanical/fab/cover_plate.step"]:
    s=Part.read(B+f)
    zs={}
    for sol in s.Solids:
        b=sol.BoundBox
    # list cylindrical faces axes for holes
    cyl=[]
    for fc in s.Faces:
        if isinstance(fc.Surface, Part.Cylinder):
            c=fc.Surface
            cyl.append((round(c.Radius,2), tuple(round(v,2) for v in c.Center), tuple(round(v,2) for v in c.Axis)))
    seen=sorted(set(cyl))
    print(f, "cyl faces", len(seen))
    for c in seen: print("   ", c)
