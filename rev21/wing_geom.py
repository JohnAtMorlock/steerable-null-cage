import pcbnew
b = pcbnew.LoadBoard("../kicad/steerable_null_consolidated_8l.kicad_pcb")
mm = lambda v: round(v/1e6, 2)
for fp in sorted(b.GetFootprints(), key=lambda f: (f.GetPosition().y, f.GetPosition().x)):
    p = fp.GetPosition()
    if p.x/1e6 < 228: continue
    fp.BuildCourtyardCaches()
    bb = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
    if bb.GetWidth() == 0: bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0: bb = fp.GetBoundingBox(False)
    print(fp.GetReference().ljust(8), mm(p.x), mm(p.y), "crt", mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
# passives on wing
