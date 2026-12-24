
import pcbnew, re
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
for f in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
    ref=f.GetReference()
    if 'CH01' in ref or re.match(r'^[A-Z]+0?1[AB]?_', ref):
        pads=[(p.GetNumber(), p.GetName(), p.GetNetname()) for p in f.Pads()]
        print(ref, '|', f.GetValue(), '|', f.GetFPIDAsString().split(':')[-1])
        print('   ', pads)
nets=sorted(n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values())
print([n for n in nets if n.startswith('CH01') or n.startswith('CH1_')])
# nets of all pads on nets containing CH01
for f in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
    nn=[p.GetNetname() for p in f.Pads()]
    if any(n.startswith('CH01') for n in nn) and not ('01' in f.GetReference()):
        print('OTHER', f.GetReference(), f.GetValue(), [(p.GetNumber(),p.GetNetname()) for p in f.Pads()])
