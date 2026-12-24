
import uuid, subprocess
from sexpr import *
def U(): return str(uuid.uuid4())
s=get_symbol('/usr/share/kicad/symbols/Device.kicad_sym','R'); s[1]='"Device:R"'
lib=dump(s)
# candidates: offsets from center
cands={'N':(0,-3.81),'S':(0,3.81),'E':(3.81,0),'W':(-3.81,0)}
for i,(rot,mir) in enumerate([(0,''),(90,''),(180,''),(270,''),(0,'(mirror x)'),(0,'(mirror y)'),(90,'(mirror x)'),(90,'(mirror y)')]):
    body=[]; x=101.6; y=101.6
    body.append(f'''(symbol (lib_id "Device:R") (at {x} {y} {rot}) {mir} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
    (property "Reference" "R1" (at {x+8} {y-5} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "R" (at {x+8} {y+5} 0) (effects (font (size 1.27 1.27))))
    (pin "1" (uuid "{U()}")) (pin "2" (uuid "{U()}"))
    (instances (project "t" (path "/ROOT" (reference "R1") (unit 1)))))''')
    for k,(dx,dy) in cands.items():
        px,py=x+dx,y+dy
        # label at end of stub outward
        ex,ey=px+ (dx/3.81)*5.08, py+(dy/3.81)*5.08
        body.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{U()}"))')
        body.append(f'(label "{k}" (at {ex} {ey} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{U()}"))')
    sch=f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "ROOT") (paper "A4") (lib_symbols {lib}) {chr(10).join(body)} (sheet_instances (path "/" (page "1"))))'
    open('t2.kicad_sch','w').write(sch)
    subprocess.run(['/workspace/pcb-magnetics/bin/kicad-cli','sch','export','netlist','-o','t2.net','t2.kicad_sch'],capture_output=True)
    net=parse(open('t2.net').read())
    res=[]
    for n in find(find(net,'nets')[0],'net'):
        name=find(n,'name')[0][1]
        nodes=[(find(nd,'ref')[0][1],find(nd,'pin')[0][1]) for nd in find(n,'node')]
        res.append((name.strip('"'),nodes))
    print(rot,mir,res)
