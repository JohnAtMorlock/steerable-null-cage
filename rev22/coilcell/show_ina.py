
from sexpr import *
for n in ['INA241A2xDGK','INA240A1D']:
    s=get_symbol('/usr/share/kicad/symbols/Amplifier_Current.kicad_sym',n)
    t=dump(s)
    print('\n'.join(l for l in t.split('\n') if not any(k in l for k in ['effects','font','(size','hide','justify'])))
