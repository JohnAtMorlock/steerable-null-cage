
import pcbnew, collections
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
tot=0; nonet=[]
byref=collections.Counter()
for f in b.GetFootprints():
    for p in f.Pads():
        tot+=1
        if p.GetNetname()=='' :
            nonet.append((f.GetReference(), p.GetNumber(), p.GetAttribute()))
            byref[f.GetReference()]+=1
print("pads", tot, "netless", len(nonet))
print(sorted(byref.items()))
# track layers used
lc=collections.Counter()
for t in b.GetTracks():
    lc[b.GetLayerName(t.GetLayer())]+=1
print(lc)
print("zones", [(z.GetNetname(), b.GetLayerName(z.GetLayer())) for z in b.Zones()])
# net count
print("nets", b.GetNetCount())
