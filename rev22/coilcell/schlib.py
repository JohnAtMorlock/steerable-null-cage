
import uuid
from sexpr import parse, dump, find, get_symbol

SYMDIR = '/usr/share/kicad/symbols/'

def U():
    return str(uuid.uuid4())

def fmt(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'

EFF = '(effects (font (size 1.27 1.27))%s)'

class Sch:
    def __init__(self, paper="A3", title="", rev="Rev 2.2"):
        self.paper = paper
        self.title = title
        self.rev = rev
        self.root = U()
        self.libs = {}
        self.items = []
        self.pins = {}   # (ref, pin) -> (x, y)
        self.pwr_n = 0

    # ---------- library symbols ----------
    def load(self, lib, name, newname=None):
        key = newname or f"{lib}:{name}"
        if key in self.libs:
            return key
        s = get_symbol(SYMDIR + lib + '.kicad_sym', name)
        ext = find(s, 'extends')
        if ext:
            base = get_symbol(SYMDIR + lib + '.kicad_sym', ext[0][1].strip('"'))
            # merge: base graphics + derived properties
            props = {p[1]: p for p in find(s, 'property')}
            merged = []
            for c in base:
                if isinstance(c, list) and c[0] == 'property' and c[1] in props:
                    merged.append(props[c[1]])
                else:
                    merged.append(c)
            s = merged
            # rename subunits
            for sub in find(s, 'symbol'):
                sub[1] = '"' + name + sub[1].strip('"')[len(ext[0][1].strip('"')):] + '"'
        s[1] = '"' + key + '"'
        self.libs[key] = s
        return key

    def add_custom(self, key, text):
        self.libs[key] = parse(text)
        self.libs[key][1] = '"' + key + '"'
        return key

    def lib_pins(self, key):
        out = {}
        def walk(n):
            if isinstance(n, list):
                if n and n[0] == 'pin':
                    num = find(n, 'number')[0][1].strip('"')
                    at = find(n, 'at')[0]
                    out[num] = (float(at[1]), float(at[2]))
                for c in n:
                    walk(c)
        walk(self.libs[key])
        return out

    # ---------- placement ----------
    def place(self, key, ref, value, x, y, rot=0, mirror=None, ref_at=None, val_at=None, hide_ref=False, hide_val=False, ref_rot=None):
        pins = self.lib_pins(key)
        for num, (px, py) in pins.items():
            if mirror == 'x':
                py = -py
            elif mirror == 'y':
                px = -px
            if rot == 0:
                rx, ry = px, -py
            elif rot == 90:
                rx, ry = -py, -px
            elif rot == 180:
                rx, ry = -px, py
            elif rot == 270:
                rx, ry = py, px
            self.pins[(ref, num)] = (round(x + rx, 4), round(y + ry, 4))
        mir = f'(mirror {mirror})' if mirror else ''
        ra = ref_at or (x, y - 5.08)
        va = val_at or (x, y + 5.08)
        rr = ref_rot if ref_rot is not None else 0
        hr = ' (hide yes)' if hide_ref else ''
        hv = ' (hide yes)' if hide_val else ''
        pinstr = ' '.join(f'(pin "{n}" (uuid "{U()}"))' for n in pins)
        self.items.append(f'''(symbol (lib_id "{key}") (at {fmt(x)} {fmt(y)} {rot}) {mir} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
  (property "Reference" "{ref}" (at {fmt(ra[0])} {fmt(ra[1])} {rr}) (effects (font (size 1.27 1.27)){hr}))
  (property "Value" "{value}" (at {fmt(va[0])} {fmt(va[1])} {rr}) (effects (font (size 1.27 1.27)){hv}))
  {pinstr}
  (instances (project "coil_cell_topology" (path "/{self.root}" (reference "{ref}") (unit 1)))))''')

    def pin(self, ref, num):
        return self.pins[(ref, str(num))]

    def power(self, key, x, y, rot=0, show_value=True, val_at=None):
        self.pwr_n += 1
        ref = f"#PWR{self.pwr_n:03d}"
        pins = self.lib_pins(key)
        for num, (px, py) in pins.items():
            self.pins[(ref, num)] = (x, y)
        va = val_at
        if va is None:
            va = (x, y - 3.556) if rot == 0 else (x, y + 3.81)
        hv = '' if show_value else ' (hide yes)'
        val = key.split(':')[1]
        self.items.append(f'''(symbol (lib_id "{key}") (at {fmt(x)} {fmt(y)} {rot}) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
  (property "Reference" "{ref}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Value" "{val}" (at {fmt(va[0])} {fmt(va[1])} 0) (effects (font (size 1.27 1.27)){hv}))
  (pin "1" (uuid "{U()}"))
  (instances (project "coil_cell_topology" (path "/{self.root}" (reference "{ref}") (unit 1)))))''')
        return ref

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if abs(a[0]-b[0]) < 1e-6 and abs(a[1]-b[1]) < 1e-6:
                continue
            self.items.append(f'(wire (pts (xy {fmt(a[0])} {fmt(a[1])}) (xy {fmt(b[0])} {fmt(b[1])})) (stroke (width 0) (type default)) (uuid "{U()}"))')

    def junction(self, x, y):
        self.items.append(f'(junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')

    def nc(self, x, y):
        self.items.append(f'(no_connect (at {fmt(x)} {fmt(y)}) (uuid "{U()}"))')

    def label(self, text, x, y, rot=0, justify='left'):
        self.items.append(f'(label "{text}" (at {fmt(x)} {fmt(y)} {rot}) (effects (font (size 1.27 1.27)) (justify {justify} bottom)) (uuid "{U()}"))')

    def glabel(self, text, x, y, rot=0, shape='input'):
        j = 'left' if rot in (0, 90) else 'right'
        self.items.append(f'(global_label "{text}" (shape {shape}) (at {fmt(x)} {fmt(y)} {rot}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid "{U()}"))')

    def text(self, text, x, y, size=1.27, bold=False, justify='left bottom', rot=0):
        b = ' (bold yes)' if bold else ''
        t = text.replace('\n', '\\n')
        self.items.append(f'(text "{t}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} {rot}) (effects (font (size {size} {size}){b}) (justify {justify})) (uuid "{U()}"))')

    def rect(self, x1, y1, x2, y2, dash=True):
        st = 'dash' if dash else 'solid'
        self.items.append(f'(rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)}) (stroke (width 0.15) (type {st})) (fill (type none)) (uuid "{U()}"))')

    def save(self, path):
        libs = '\n'.join(dump(s) for s in self.libs.values())
        sch = f'''(kicad_sch
  (version 20250114)
  (generator "eeschema")
  (generator_version "10.0")
  (uuid "{self.root}")
  (paper "{self.paper}")
  (title_block
    (title "{self.title}")
    (date "2026-12-24")
    (rev "{self.rev}")
    (company "John-Mark Phillips -- The Weekly John Hardware")
  )
  (lib_symbols
{libs}
  )
{chr(10).join(self.items)}
  (sheet_instances (path "/" (page "1")))
)
'''
        open(path, 'w').write(sch)
