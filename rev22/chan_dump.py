
import pcbnew, re
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
for ch in (1,2,5):
    print("== CH", ch)
    for f in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
        for p in f.Pads():
            n=p.GetNetname()
            if n.startswith('CH%02d_'%ch) and re.search('PWM|FLT|ISNS|EN', n):
                print(n, f.GetReference(), p.GetNumber(), round(p.GetPosition().x/1e6,2), round(p.GetPosition().y/1e6,2), b.GetLayerName(f.GetLayer()))
    for t in b.GetTracks():
        n=t.GetNetname()
        if n.startswith('CH%02d_'%ch) and re.search('PWM|FLT|ISNS|EN', n):
            if t.Type()==pcbnew.PCB_VIA_T:
                print("  via", n, round(t.GetPosition().x/1e6,2), round(t.GetPosition().y/1e6,2))
            else:
                print("  trk", n, b.GetLayerName(t.GetLayer()), (round(t.GetStart().x/1e6,2), round(t.GetStart().y/1e6,2)), (round(t.GetEnd().x/1e6,2), round(t.GetEnd().y/1e6,2)))
