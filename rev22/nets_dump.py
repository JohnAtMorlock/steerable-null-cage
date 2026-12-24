
import pcbnew
b=pcbnew.LoadBoard('kicad/steerable_null_consolidated_8l.kicad_pcb')
nets=sorted(n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values())
print(nets)
for ref in ['U_TMP1','U_TMP2','J_USB','U_BUCK']:
    for f in b.GetFootprints():
        if f.GetReference()==ref:
            print(ref, [(p.GetNumber(), p.GetNetname()) for p in f.Pads()])
