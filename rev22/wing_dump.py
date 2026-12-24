
import pcbnew
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
for f in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
    p=f.GetPosition()
    if p.x/1e6 < 231: continue
    pads=[(q.GetNumber(), q.GetNetname() or '-', round(q.GetPosition().x/1e6,2), round(q.GetPosition().y/1e6,2)) for q in f.Pads()]
    print(f.GetReference(), f.GetValue(), round(p.x/1e6,2), round(p.y/1e6,2), b.GetLayerName(f.GetLayer()), round(f.GetOrientationDegrees()), pads)
