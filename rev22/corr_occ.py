
import pcbnew, collections
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
# histogram of track x and y positions for inner layers, find gaps
for L in [pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.B_Cu, pcbnew.In6_Cu]:
    xs=collections.Counter(); ys=collections.Counter()
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()!=L: continue
        for p in (t.GetStart(), t.GetEnd()):
            xs[int(p.x/1e6)]+=1; ys[int(p.y/1e6)]+=1
    print(b.GetLayerName(L))
    print("  x empty:", [x for x in range(0,281) if xs[x]==0])
    print("  y empty:", [y for y in range(0,239) if ys[y]==0])
# zones on In6 outline bbox
for z in b.Zones():
    bb=z.GetBoundingBox()
    print("zone", z.GetNetname(), b.GetLayerName(z.GetLayer()), bb.GetLeft()/1e6, bb.GetTop()/1e6, bb.GetRight()/1e6, bb.GetBottom()/1e6)
