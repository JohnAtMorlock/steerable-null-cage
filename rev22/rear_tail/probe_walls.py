
import FreeCAD as App, Part
B="/workspace/weekly-john/hardware/steerable-null-consolidated-8l/"
pcb=Part.read(B+"fab/steerable_null_consolidated_8l.step")
base=Part.read(B+"mechanical/fab/base_plate.step")
cov=Part.read(B+"mechanical/fab/cover_plate.step")
def rot(s):
    s=s.copy(); s.rotate(App.Vector(0,0,0), App.Vector(0,0,1), 90.0); return s
p=rot(pcb); b=rot(base); c=rot(cov)
for n,s in [("pcb",p),("base",b),("cov",c)]:
    bb=s.BoundBox; print(n, "X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f"%(bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax))
def holes(s, rmin, rmax):
    hs=set()
    for fc in s.Faces:
        if isinstance(fc.Surface, Part.Cylinder):
            cy=fc.Surface
            if abs(abs(cy.Axis.z)-1)<1e-3 and rmin<=cy.Radius<=rmax:
                hs.add((round(cy.Radius,2), round(cy.Center.x,2), round(cy.Center.y,2)))
    return sorted(hs, key=lambda h:(h[2],h[1]))
print("pcb M3", holes(p,1.55,1.65))
print("base M3", holes(b,1.2,1.3))
print("cov ports", holes(c,5.5,5.6))
# Z extents of pcb solids by region
zs_tail=[]; zs_coil=[]
for sol in pcb.Solids:
    pass
