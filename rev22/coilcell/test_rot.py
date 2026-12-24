
import uuid
from sexpr import *
def U(): return str(uuid.uuid4())
libs=[]
for lib,n in [('Device','R'),('Device','C')]:
    s=get_symbol('/usr/share/kicad/symbols/%s.kicad_sym'%lib,n)
    s[1]='"%s:%s"'%(lib,n)
    libs.append(dump(s))
body=[]
for i,(rot,mir) in enumerate([(0,''),(90,''),(180,''),(270,''),(0,'(mirror x)'),(0,'(mirror y)')]):
    x=50.8+i*25.4; y=50.8
    body.append(f'''(symbol (lib_id "Device:R") (at {x} {y} {rot}) {mir} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
    (property "Reference" "R{i}r{rot}{mir.replace(' ','_').replace('(','').replace(')','')}" (at {x+8} {y-5} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "R" (at {x+8} {y+5} 0) (effects (font (size 1.27 1.27))))
    (pin "1" (uuid "{U()}")) (pin "2" (uuid "{U()}"))
    (instances (project "t" (path "/ROOT" (reference "R{i}") (unit 1)))))''')
    # marker circles at expected pin positions? use small wires
sch=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "ROOT") (paper "A4")
(lib_symbols {chr(10).join(libs)})
{chr(10).join(body)}
(sheet_instances (path "/" (page "1"))))'''
open('t.kicad_sch','w').write(sch)
