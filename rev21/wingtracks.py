import pcbnew
b = pcbnew.LoadBoard("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/steerable_null_consolidated_8l.kicad_pcb")
mm = lambda v: round(v/1e6, 2)
rows = []
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    if max(s.x, e.x)/1e6 > 230:
        via = t.GetClass() == "PCB_VIA"
        rows.append((b.GetLayerName(t.GetLayer()) if not via else "VIA", mm(s.x), mm(s.y), mm(e.x), mm(e.y), t.GetNetname(), mm(t.GetWidth(pcbnew.F_Cu) if via else t.GetWidth())))
for r in sorted(rows, key=lambda r: (r[0], r[2], r[1])): print(*r)
print(len(rows))
for d in b.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetPosition().x/1e6 > 230:
        print("TEXT", d.GetText(), mm(d.GetPosition().x), mm(d.GetPosition().y), b.GetLayerName(d.GetLayer()))
