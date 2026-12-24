
import FreeCAD as App
doc=App.openDocument("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/mechanical/cad/steerable_null_4wall_assembly.FCStd")
for o in doc.Objects:
    b=o.Shape.BoundBox
    print(o.Name, o.Shape.isValid(), len(o.Shape.Solids), "X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f"%(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax))
