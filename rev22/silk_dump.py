
import pcbnew
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
for d in b.GetDrawings():
    if d.GetLayer() in (pcbnew.B_SilkS, pcbnew.F_SilkS) and d.Type()==pcbnew.PCB_TEXT_T:
        p=d.GetPosition()
        if p.x/1e6>232: print(b.GetLayerName(d.GetLayer()), repr(d.GetText()), round(p.x/1e6,1), round(p.y/1e6,1))
for f in b.GetFootprints():
    if f.GetReference() in ('J_SPI',):
        for fld in f.GetFields():
            pass
