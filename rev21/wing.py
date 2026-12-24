import pcbnew
base = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
b = pcbnew.LoadBoard(base + "/kicad/steerable_null_consolidated_8l.kicad_pcb")
mm = lambda v: round(v/1e6, 3)
rows = []
for fp in b.GetFootprints():
    p = fp.GetPosition()
    if p.x/1e6 >= 228:
        rows.append((mm(p.y), mm(p.x), fp.GetReference(), str(fp.GetFPIDAsString()).split(":")[-1], fp.GetOrientationDegrees(), fp.GetValue()))
for r in sorted(rows): print(*r)
print(len(rows))
