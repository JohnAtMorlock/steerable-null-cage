import pcbnew
base = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
b = pcbnew.LoadBoard(base + "/kicad/steerable_null_consolidated_8l.kicad_pcb")
b.BuildConnectivity()
cc = b.GetConnectivity()
print("unconnected", cc.GetUnconnectedCount(True))
tot = 0; nonet = 0
from collections import Counter
nets = Counter()
for fp in b.GetFootprints():
    for p in fp.Pads():
        tot += 1
        if p.GetNetname() == "": nonet += 1
        nets[p.GetNetname()] += 1
print("pads", tot, "no net", nonet)
# pads with net but isolated
iso = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() and len(cc.GetConnectedItems(p)) <= 1:
            iso.append((fp.GetReference(), p.GetNumber(), p.GetNetname()))
print("isolated pads", len(iso), iso[:40])
for fp in b.GetFootprints():
    if fp.GetReference() in ("U_INA01","U_ILK1","U_ADC1","U_MCU","C_BLK1","U_LDO","L_BUCK"):
        fp.BuildCourtyardCaches()
        lays = [pcbnew.B_CrtYd, pcbnew.F_CrtYd]
        for L in lays:
            bb = fp.GetCourtyard(L).BBox()
            if bb.GetWidth() > 0:
                print(fp.GetReference(), b.GetLayerName(L), "courtyard", round(bb.GetWidth()/1e6,2), "x", round(bb.GetHeight()/1e6,2), "center off", round((bb.GetCenter().x-fp.GetPosition().x)/1e6,2), round((bb.GetCenter().y-fp.GetPosition().y)/1e6,2))
