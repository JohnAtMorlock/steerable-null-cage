
import pcbnew, re
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
for f in b.GetFootprints():
    if f.GetReference() in ('U1A','U1_INA'):
        print(f.GetReference(), [(p.GetNumber(), p.GetNetname(), round(p.GetPosition().x/1e6,2), round(p.GetPosition().y/1e6,2)) for p in f.Pads()])
for n in ('CH01_ENB','CH01_FLTA','CH01_FLTB','CH01_ENA','CH01_ISNS_F'):
    print(n, [(f.GetReference(), p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()==n])
for f in b.GetFootprints():
    if 'coil' in f.GetFPIDAsString().lower() or f.GetReference().startswith('L'):
        if f.GetReference() in ('L1','COIL1','L_C1') or '01' in f.GetReference():
            print('COIL', f.GetReference(), f.GetValue(), f.GetFPIDAsString(), [(p.GetNumber(),p.GetNetname()) for p in f.Pads()])
