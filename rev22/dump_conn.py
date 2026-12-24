
import pcbnew
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
for n in ['CH01_PWMA','CH01_PWMB','CH01_ENA','CH01_ENB','CH01_FLTA','CH01_FLTB','CH01_ISNS_F']:
    pads=[(f.GetReference(),p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()==n]
    tr=[t for t in b.GetTracks() if t.GetNetname()==n]
    print(n, pads, 'tracks/vias', len(tr))
# any net with PWM in name
nets=sorted(n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values())
print([n for n in nets if 'PWM' in n or 'FLT' in n][:10], len([n for n in nets if 'PWM' in n]))
