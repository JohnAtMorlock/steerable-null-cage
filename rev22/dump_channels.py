
import pcbnew, re
from collections import defaultdict
b=pcbnew.LoadBoard('steerable_null_consolidated_8l.kicad_pcb')
groups=defaultdict(list)
for f in b.GetFootprints():
    ref=f.GetReference()
    m=re.match(r'([A-Za-z_]+?)(\d+)([A-Za-z]?)$', ref)
    groups[m.group(1) if m else ref].append((ref,f.GetValue(),f.GetFPIDAsString().split(':')[-1]))
for k,v in sorted(groups.items()):
    v=sorted(v)
    print(k, len(v), v[:4])
print("NETS:")
nets=sorted(set(n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values()))
print([n for n in nets if re.search(r'(^|_)(0|00|01|1)($|_)', n) or 'SH' in n or 'INA' in n or 'ISENSE' in n or 'COIL' in n][:400])
