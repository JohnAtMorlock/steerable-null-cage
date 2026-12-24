
import pcbnew, re
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
for f in sorted(b.GetFootprints(), key=lambda f:f.GetReference()):
    ref=f.GetReference()
    if re.match(r'^[A-Z]+0?1[AB]?_', ref) or ref.startswith('L0?1') or re.match(r'^(L|R|C|U|D)0?1', ref):
        pads=[(p.GetNumber(), p.GetName(), p.GetNetname()) for p in f.Pads()]
        print(ref, '|', f.GetValue(), '|', f.GetFPIDAsString().split(':')[-1])
        print('   ', pads)
