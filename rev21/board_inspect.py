import pcbnew
base = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
b = pcbnew.LoadBoard(base + "/kicad/steerable_null_consolidated_8l.kicad_pcb")
mm = lambda v: round(v/1e6, 3)
for fp in sorted(b.GetFootprints(), key=lambda f: (f.GetPosition().y, f.GetPosition().x)):
    p = fp.GetPosition()
    if p.x/1e6 >= 228:
        bb = fp.GetCourtyard(fp.GetLayer()).BBox()
        pads = [(pd.GetNumber(), mm(pd.GetPosition().x), mm(pd.GetPosition().y), str(pd.GetNetname()), pd.GetAttribute()) for pd in fp.Pads()]
        print(fp.GetReference(), str(fp.GetFPIDAsString()), mm(p.x), mm(p.y), fp.GetOrientationDegrees(), "cy", mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()), pads)
print("tracks near bulk")
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    xs = [s.x/1e6, e.x/1e6]; ys = [s.y/1e6, e.y/1e6]
    if max(xs) > 232 and min(ys) < 72:
        kind = "VIA" if t.GetClass() == "PCB_VIA" else "TRK"
        print(kind, mm(s.x), mm(s.y), mm(e.x), mm(e.y), b.GetLayerName(t.GetLayer()), mm(t.GetWidth()), t.GetNetname())
print("drawings wing top")
for d in b.GetDrawings():
    bb = d.GetBoundingBox()
    if bb.GetLeft()/1e6 > 230 and bb.GetTop()/1e6 < 75 and d.GetLayer() in (pcbnew.B_SilkS, pcbnew.B_CrtYd):
        print(d.GetClass(), b.GetLayerName(d.GetLayer()), getattr(d, "GetText", lambda: "")(), mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
