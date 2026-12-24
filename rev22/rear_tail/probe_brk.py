
import FreeCAD as App, Part
doc=App.openDocument("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/mechanical/cad/steerable_null_4wall_assembly.FCStd")
objs={o.Name:o.Shape for o in doc.Objects}
for bn, pn in [("Corner0_Bracket_Rear","Wall0_NegZ_PCB"),("Corner0_Bracket_Front","Wall0_NegZ_PCB")]:
    brk=objs[bn]; pcb=objs[pn]
    best=[]
    for s in pcb.Solids:
        d, pts, _ = brk.distToShape(s)
        best.append((d, pts[0], s.BoundBox))
    best.sort(key=lambda x:x[0])
    print(bn, pn)
    for d, (p1,p2), bb in best[:6]:
        print("  ", round(d,3), "brk pt", tuple(round(v,2) for v in p1), "pcb pt", tuple(round(v,2) for v in p2), "solid bb X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f"%(bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin,bb.ZMax))
