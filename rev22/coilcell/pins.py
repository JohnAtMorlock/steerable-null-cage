
import sys
sys.path.insert(0,'.')
from sexpr import *
def pins_of(path, name):
    s=get_symbol(path,name)
    ext=find(s,'extends')
    out=[]
    src=s
    if ext:
        src=get_symbol(path, ext[0][1].strip('"'))
    def walk(n):
        if isinstance(n,list):
            if n and n[0]=='pin':
                nm=find(n,'name')[0][1]; num=find(n,'number')[0][1]
                out.append((num.strip('"'), nm.strip('"')))
            for c in n: walk(c)
    walk(src)
    return ext, out
S='/usr/share/kicad/symbols/'
import re
for lib,pat in [('Analog_ADC','ADS7953'),('Interface_Expansion','TCA9535'),('Sensor_Temperature','TMP1075'),('Regulator_Switching','LM5164'),('Memory_Flash','W25Q16JVSS'),('MCU_RaspberryPi','RP2040')]:
    try:
        txt=open(S+lib+'.kicad_sym').read()
    except Exception as e:
        print(lib,e); continue
    names=[n for n in re.findall(r'\(symbol "([^"]+)"', txt) if pat in n and not re.search(r'_\d_\d$', n)]
    print(lib, names[:6])
    if names:
        print(pins_of(S+lib+'.kicad_sym', names[0]))
