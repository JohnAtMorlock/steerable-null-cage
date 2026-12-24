
import re
from collections import Counter
t=open('/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/steerable_null_consolidated_8l.kicad_pcb').read()
vias=re.findall(r'\(via\s.*?\(size ([0-9.]+)\)\s*\(drill ([0-9.]+)\)', t, re.S)
print('vias', len(vias), Counter(vias))
w=[float(x) for x in re.findall(r'\(segment\s.*?\(width ([0-9.]+)\)', t, re.S)]
print('tracks', len(w), 'min', min(w), Counter(w))
