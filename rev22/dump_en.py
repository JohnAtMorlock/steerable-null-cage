
import pcbnew
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
for n in ['CH01_ENB','CH01_ENA','CH01_FLTA','CH01_FLTB','CH01_PWMA','CH01_PWMB','CH01_DTA']:
    items=[t for t in b.GetTracks() if t.GetNetname()==n]
    print(n, 'tracks', len(items), 'types', set(type(t).__name__ for t in items))
for z in b.Zones():
    pass
# pads with empty net
print([ (f.GetReference(),p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()=='' ][:20])
