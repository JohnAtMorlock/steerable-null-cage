
p='mechanical/cad/build_cage_assembly.py'
s=open(p).read()
old=s[s.index('def make_barbs_wall0'):s.index('def make_gappad_wall0')]
new='''def make_elbows_wall0():
    # McMaster 7397N307: short 90 deg elbow adapter, intermittent swivel, push-to-connect 10 mm tube OD
    # x 1/4 in universal male thread, nickel-plated brass. Modeled envelope (mm):
    #   - 1/4 NPT male thread stub engaged into the cover-plate port (8 mm into the plate)
    #   - hex base 17 mm across flats (corner radius 9.81), 7 mm tall, seated on the cover back face
    #   - swivel elbow body dia 17.5 mm continuing outward, elbow center 19 mm off the cover face
    #   - push-to-connect socket dia 16.5 mm running rearward (+Y), release ring dia 17.5 mm at its end
    # Cover ports after the 90 deg rotation: (X, Y) = (-92, 31), (+92, 31).
    import math
    elbows = []
    zb = Z_OUT
    for px in (-92.0, 92.0):
        py = 31.0
        thread = Part.makeCylinder(6.4, 8.0, App.Vector(px, py, zb), App.Vector(0, 0, 1))
        hexpts = []
        for i in range(6):
            a = math.radians(60 * i + 30)
            hexpts.append(App.Vector(px + 9.815 * math.cos(a), py + 9.815 * math.sin(a), zb))
        hexwire = Part.makePolygon(hexpts + [hexpts[0]])
        hexb = Part.Face(hexwire).extrude(App.Vector(0, 0, -7.0))
        body = Part.makeCylinder(8.75, 13.0, App.Vector(px, py, zb - 19.0), App.Vector(0, 0, 1))
        zc = zb - 19.0
        socket = Part.makeCylinder(8.25, 20.0, App.Vector(px, py, zc), App.Vector(0, 1, 0))
        ring = Part.makeCylinder(8.75, 4.0, App.Vector(px, py + 20.0, zc), App.Vector(0, 1, 0))
        tube = Part.makeCylinder(5.0, 12.0, App.Vector(px, py + 24.0, zc), App.Vector(0, 1, 0))
        e = thread.fuse(hexb).fuse(body).fuse(socket).fuse(ring).fuse(tube)
        elbows.append(e.removeSplitter())
    return Part.Compound(elbows)


'''
s=s.replace(old,new).replace('barbs = make_barbs_wall0()','barbs = make_elbows_wall0()')
open(p,'w').write(s)
print("patched")
