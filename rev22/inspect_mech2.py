
import FreeCAD as App, Part
B="/workspace/weekly-john/hardware/steerable-null-consolidated-8l/"
for f in ["mechanical/fab/base_plate.step","mechanical/fab/cover_plate.step"]:
    s=Part.read(B+f)
    cyl=set()
    for fc in s.Faces:
        if isinstance(fc.Surface, Part.Cylinder):
            c=fc.Surface
            cyl.add((round(c.Radius,2), tuple(round(v,2) for v in c.Center), tuple(round(v,2) for v in c.Axis)))
    print(f)
    for c in sorted(cyl, key=lambda c:(c[0],c[1])):
        if c[0]!=1.5: print("   ", c)
# PCB mounting holes
pcb=Part.read(B+"fab/steerable_null_consolidated_8l.step")
holes=set()
for fc in pcb.Faces:
    if isinstance(fc.Surface, Part.Cylinder):
        c=fc.Surface
        if abs(abs(c.Axis.z)-1)<1e-3 and 1.0<c.Radius<2.5:
            holes.add((round(c.Radius,2), round(c.Center.x,2), round(c.Center.y,2)))
print("PCB holes", sorted(holes, key=lambda h:(h[1],h[2])))
