import FreeCAD, Part
from FreeCAD import Vector

# 1. L_Vishay_IHLP-5050 (12.9 x 13.5 x 6.5 mm shielded molded power inductor, centered at origin, z=0..6.5)
body = Part.makeBox(12.9, 13.5, 6.5, Vector(-6.45, -6.75, 0.0))
body = body.makeFillet(0.6, body.Edges)
# Side solder terminals
t1 = Part.makeBox(1.5, 5.0, 2.2, Vector(-6.75, -2.5, 0.0))
t2 = Part.makeBox(1.5, 5.0, 2.2, Vector(5.25, -2.5, 0.0))
ind = body.fuse([t1, t2])
ind.exportStep("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/Custom_GaN.3dshapes/L_Vishay_IHLP-5050.step")

# 2. USB_B_OST_USB-B1HSxx_Horizontal (12.0 x 16.0 x 10.9 mm rugged horizontal USB-B receptacle)
# Footprint origin is at pin 1; body extends in X/Y matching OST USB-B1HSxx (~12.0 W x 16.0 L x 10.9 H)
shell_box = Part.makeBox(12.0, 16.0, 10.9, Vector(-4.75, -10.5, 0.0))
# Cut front mating cavity (8.45 x 7.78 mm, depth 10 mm)
cavity = Part.makeBox(8.45, 10.0, 7.78, Vector(-4.75 + 1.775, -10.5, 1.56))
usb = shell_box.cut(cavity)
# Center insulator tongue inside cavity
tongue = Part.makeBox(3.2, 8.5, 2.2, Vector(-4.75 + 4.4, -9.5, 4.35))
usb = usb.fuse(tongue)
usb.exportStep("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/Custom_GaN.3dshapes/USB_B_OST_USB-B1HSxx_Horizontal.step")
print("Generated custom STEP 3D models successfully.")
