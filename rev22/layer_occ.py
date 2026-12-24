
import pcbnew, collections
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
layers=[pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]
for L in layers:
    c=collections.Counter(); cw=collections.Counter()
    for t in b.GetTracks():
        if t.GetLayer()==L or (t.Type()==pcbnew.PCB_VIA_T):
            x=t.GetPosition().x/1e6 if t.Type()==pcbnew.PCB_VIA_T else t.GetStart().x/1e6
            key='wing' if x>232 else 'coil'
            if t.Type()==pcbnew.PCB_VIA_T:
                c['via_'+key]+=1
            else:
                c[key]+=1
    print(b.GetLayerName(L), dict(c))
# pads on wing layers
print("footprints", len(b.GetFootprints()))
print("drawings on copper", collections.Counter(b.GetLayerName(d.GetLayer()) for d in b.GetDrawings() if d.GetLayer() in layers))
