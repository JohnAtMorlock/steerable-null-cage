
import FreeCAD as App, Part
# Metallic outer shell: 16.4 mm long (lx: -1.8..14.6), 12.0 mm wide (ly: -7.25..7.25), 10.9 mm tall (lz: 0..10.9)
shell_box = Part.makeBox(16.4, 12.0, 10.9, App.Vector(-1.8, -7.25, 0.0))
# Front mating recess at lx = 14.6 face (8.5 mm wide x 7.8 mm tall x 7.5 mm deep)
cavity = Part.makeBox(7.8, 8.5, 7.8, App.Vector(7.0, -7.25 + 1.75, 1.55))
# Inner USB-B plastic tongue inside the cavity
tongue = Part.makeBox(6.5, 3.2, 3.4, App.Vector(7.2, -7.25 + 4.40, 3.75))
body = shell_box.cut(cavity).fuse(tongue)
body.exportStep("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/Custom_GaN.3dshapes/USB_B_OST_USB-B1HSxx_Horizontal.step")
print("Rebuilt aligned USB-B STEP, BB:", body.BoundBox)
