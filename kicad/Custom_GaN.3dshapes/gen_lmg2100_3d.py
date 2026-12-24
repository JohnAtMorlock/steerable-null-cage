#!/usr/bin/env python3
"""Parametric 3D model for TI LMG2100R044 (RAR0017A VQFN, 5.5 x 4.5 mm dual-cooled)."""
import subprocess
S = 1 / 2.54
BX, BY = 5.5, 4.5
Z0, Z1 = 0.02, 0.85
boxes = []
boxes.append(("body", "mold", -BX/2, -BY/2, Z0, BX/2, BY/2, Z1))
for yc in (-1.625, -0.975, -0.325, 0.325, 0.975, 1.625):
    boxes.append(("padL", "tin", -BX/2 - 0.02, yc - 0.175, 0.0, -BX/2 + 0.45, yc + 0.175, 0.22))
for yc in (-1.45, 0.0, 1.45):
    boxes.append(("padR", "tin", BX/2 - 0.75, yc - 0.55, 0.0, BX/2 + 0.02, yc + 0.55, 0.22))
boxes.append(("topPGND", "silver", -1.00, -1.60, Z1, 1.00, 1.60, Z1 + 0.03))
boxes.append(("topVIN", "silver", 1.35, -0.55, Z1, 2.45, 0.55, Z1 + 0.03))
boxes.append(("topSW", "silver", 1.35, 0.90, Z1, 2.45, 2.00, Z1 + 0.03))
boxes.append(("topPGND2", "silver", 1.35, -2.00, Z1, 2.45, -0.90, Z1 + 0.03))
boxes.append(("pin1", "mark", -2.35, 1.55, Z1, -2.05, 1.85, Z1 + 0.02))
MAT = {
 "mold":   (0.20, 0.20, 0.21, 0.10),
 "tin":    (0.82, 0.82, 0.78, 0.55),
 "silver": (0.88, 0.89, 0.92, 0.85),
 "mark":   (0.75, 0.75, 0.75, 0.10),
}
def wrl_box(b):
    _, mat, x0, y0, z0, x1, y1, z1 = b
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    pts = ", ".join("%.4f %.4f %.4f" % (x*S, y*S, z*S) for x,y,z in v)
    idx = ", ".join(" ".join(str(i) for i in f) + " -1" for f in faces)
    d = MAT[mat][3]; s = MAT[mat][:3]
    return ("Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f specularColor %.2f %.2f %.2f ambientIntensity 0.3 shininess 0.4 } }\n"
            " geometry IndexedFaceSet { coord Coordinate { point [ %s ] } coordIndex [ %s ] solid TRUE } }\n") % (s[0], s[1], s[2], d, d, d, pts, idx)
with open("LMG2100R044_RAR17.wrl", "w") as f:
    f.write("#VRML V2.0 utf8\n# Parametric model: TI LMG2100R044 RAR0017A 5.5x4.5x0.85 mm dual-cooled GaN half-bridge\n")
    for b in boxes:
        f.write(wrl_box(b))
geo = ['SetFactory("OpenCASCADE");']
for i, b in enumerate(boxes, 1):
    _, _, x0, y0, z0, x1, y1, z1 = b
    geo.append("Box(%d) = {%s, %s, %s, %s, %s, %s};" % (i, x0, y0, z0, x1-x0, y1-y0, z1-z0))
open("LMG2100R044_RAR17.geo", "w").write("\n".join(geo) + "\n")
subprocess.check_call(["gmsh", "LMG2100R044_RAR17.geo", "-0", "-format", "step", "-o", "LMG2100R044_RAR17.step"])
print("ok", len(boxes))
