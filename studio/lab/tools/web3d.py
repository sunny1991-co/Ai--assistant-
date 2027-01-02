"""web3d.py SCENE OUTDIR FRAMES W H SAMPLES [only frame]: own 3D pictures of a spider's thread and leg (Blender as a python module, Cycles on the CPU).
drops: glue drops on the thread | hairs: the leg's hairs touch one drop | coat: a thin shining layer on the leg | wash: liquid runs over the leg | stick: the washed leg pulls the glue long"""
import bpy, sys, math, random
from mathutils import Vector
SC, OUT, N, W, H, SA = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); ONLY = sys.argv[7] if len(sys.argv) > 7 else None      # "60" or "3/10" = every tenth picture from the third
random.seed(7); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"
s.cycles.samples = SA; s.cycles.use_denoising = True; s.cycles.max_bounces = 10; s.cycles.transmission_bounces = 8; s.cycles.transparent_max_bounces = 12; s.cycles.caustics_refractive = False; s.cycles.caustics_reflective = False
s.render.resolution_x, s.render.resolution_y = W, H; s.render.image_settings.file_format = "PNG"; s.view_settings.view_transform = "AgX"; s.render.use_persistent_data = True; s.frame_end = N
def mat(name, col, rough=.5, trans=0, ior=1.45, coat=0, emit=None, power=0, sss=0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF"); I = b.inputs
    I["Base Color"].default_value = (*col, 1); I["Roughness"].default_value = rough; I["Transmission Weight"].default_value = trans; I["IOR"].default_value = ior; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .04; I["Specular IOR Level"].default_value = spec
    if sss: I["Subsurface Weight"].default_value = sss; I["Subsurface Radius"].default_value = (.06, .03, .015)
    if emit: I["Emission Color"].default_value = (*emit, 1); I["Emission Strength"].default_value = power
    return m
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def ball(p, r, m, sc=(1, 1, 1), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=p); o = bpy.context.object; o.scale = sc; o.data.materials.append(m); return smooth(o)
def tube(P, R, m, res=6):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1; c.bevel_resolution = res; c.resolution_u = 10; sp = c.splines.new("NURBS"); sp.points.add(len(P) - 1); sp.use_endpoint_u = True; sp.order_u = 3
    for q, p, r in zip(sp.points, P, R): q.co = (*p, 1); q.radius = r
    c.use_fill_caps = True; o = bpy.data.objects.new("t", c); s.collection.objects.link(o); c.materials.append(m); return o
silk = mat("silk", (.93, .95, 1), .18, trans=.35, coat=.6); glue = mat("glue", (.97, .985, 1), .015, trans=1, ior=1.42)
skin = mat("skin", (.20, .095, .04), .42, sss=.1); band = mat("band", (.55, .36, .17), .45, sss=.12); hair = mat("hair", (.30, .19, .10), .38)
# dark skin with soft lighter bands and fine grain
def leg_skin(coat=0.0):
    m = mat("leg", (.2, .1, .04), .4, coat=coat, sss=.08); n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 26; no.inputs["Detail"].default_value = 8; r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (.075, .032, .014, 1); r.color_ramp.elements[1].color = (.42, .23, .10, 1); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .72
    l.new(tc.outputs["Object"], no.inputs["Vector"]); l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .35; bu.inputs["Distance"].default_value = .02; l.new(no.outputs["Fac"], bu.inputs["Height"]); l.new(bu.outputs["Normal"], b.inputs["Normal"]); return m
def film(name, tint, base, bump=0.):                    # a clear wet layer: mostly see-through, shining at the edge and under the lamp
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; n.clear(); o = n.new("ShaderNodeOutputMaterial"); mx = n.new("ShaderNodeMixShader"); tr = n.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*tint, 1); g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .06; lw = n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = base
    lp = n.new("ShaderNodeLightPath"); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; iv = n.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; l.new(lp.outputs["Is Shadow Ray"], iv.inputs[1]); l.new(lw.outputs["Fresnel"], mu.inputs[0]); l.new(iv.outputs[0], mu.inputs[1]); l.new(mu.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    if bump: no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3.5; b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = .15; l.new(no.outputs["Fac"], b.inputs["Height"]); l.new(b.outputs[0], g.inputs["Normal"]); l.new(b.outputs[0], lw.inputs["Normal"])
    return m
def leg(tip, up, length=6, r0=.13, r1=.42, coat=0., hairs=900, long=.42):          # tip at the thread, thick end away; everything under one empty
    e = bpy.data.objects.new("leg", None); s.collection.objects.link(e); up = Vector(up).normalized(); side = up.cross(Vector((0, 1, 0))).normalized(); P = []; R = []
    for i in range(9): t = i / 8; P.append(tuple(Vector(tip) + up * (length * t) + side * (.55 * math.sin(t * 2.2)) )); R.append(r0 + (r1 - r0) * t ** .8)
    o = tube(P, R, leg_skin(coat), 10); o.parent = e
    def at(t):
        k = t * 8; i = min(7, int(k)); f = k - i; return Vector(P[i]).lerp(Vector(P[i + 1]), f), R[i] + (R[i + 1] - R[i]) * f
    V, F = [], []; fine = []
    for h in range(hairs):
        t = random.random() ** 1.25 * .93; c, r = at(t); a = random.uniform(0, 2 * math.pi); d = (side * math.cos(a) + up.cross(side) * math.sin(a)).normalized(); lean = -up * random.uniform(.55, 1.1); g = (d + lean).normalized(); L = long * random.uniform(.55, 1.15) * (.75 + .5 * t); w = .0085 * random.uniform(.8, 1.3); b0 = c + d * r * .93; bend = d * L * .10
        q = g.orthogonal().normalized(); q2 = g.cross(q); k0 = len(V)
        for f_ in (0, .5, 1): 
            m_ = b0 + g * L * f_ + bend * f_ * (1 - f_) * 2; ww = w * (1 - .85 * f_)
            for z in range(4): V.append(m_ + (q * math.cos(z * 1.571) + q2 * math.sin(z * 1.571)) * ww)
        for y in (0, 4):
            for z in range(4): F.append((k0 + y + z, k0 + y + (z + 1) % 4, k0 + y + 4 + (z + 1) % 4, k0 + y + 4 + z))
        for u in range(5):                      # each hair is branched
            f_ = random.uniform(.25, .9); m_ = b0 + g * L * f_ + bend * f_ * (1 - f_) * 2; bd = (g + (q * random.uniform(-1, 1) + q2 * random.uniform(-1, 1)) * .8).normalized() * L * .16; k1 = len(V); V += [m_ + q * w * .3, m_ - q * w * .3, m_ + bd]; F.append((k1, k1 + 1, k1 + 2))
    me = bpy.data.meshes.new("h"); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(hair); ho = bpy.data.objects.new("h", me); s.collection.objects.link(ho); ho.parent = e; smooth(ho)
    for k in (-1, 1):                            # two claws
        c0 = Vector(tip); tube([tuple(c0 + up * .05), tuple(c0 - up * .14 + side * .10 * k), tuple(c0 - up * .25 + side * .03 * k)], [.05, .035, .006], hair, 4).parent = e
    return e, side, at
def thread(y=0, z=0, sag=.0, r=.022, tilt=0): return tube([(x, y, z + tilt * x + sag * (x * x / 16)) for x in (-5, -2.5, 0, 2.5, 5)], [r] * 5, silk, 5)
def drops(y=0, z=0, r=.15, step=.62, tilt=0, skip=None, x0=-4.6, n=16): return [ball((x0 + i * step, y, z + tilt * (x0 + i * step)), r * random.uniform(.92, 1.06), glue, (1.22, 1, 1)) for i in range(n) if i != skip]
# soft background: far coloured lights out of focus
def back(cols, dark):
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*dark, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1
    for i in range(26): c = random.choice(cols); ball((random.uniform(-9, 9), random.uniform(11, 20), random.uniform(-13, 13)), random.uniform(.5, 1.7), mat("b", (0, 0, 0), 1, emit=c, power=random.uniform(.2, .9)), seg=64)
def light(p, size, power, col=(1, 1, 1), look=(0, 0, 0)):
    d = bpy.data.lights.new("a", "AREA"); d.size = size; d.energy = power; d.color = col; o = bpy.data.objects.new("a", d); s.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(look) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); return o
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 60; cam.data.sensor_fit = "VERTICAL"; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = .11
def look(p, t): cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); cam.data.dof.focus_distance = (Vector(t) - Vector(p)).length
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, x))); green = [(.10, .30, .06), (.25, .42, .08), (.05, .16, .05), (.5, .5, .18)]; blue = [(.10, .22, .36), (.2, .36, .5), (.05, .10, .2)]
light((-4, -5, 6), 3, 700, (1, .95, .85)); light((5, 3, 4), 2.5, 900, (.85, .93, 1)); light((0, -6, -5), 4, 120)
anim = []
if SC == "drops":
    back(green, (.012, .022, .012)); a = [thread(0, 0, .12)] + drops(r=.135, step=.46, n=21); b = thread(2.2, 1.5, 0, .02, .35); c = thread(2.6, -2.0, 0, .02, -.25)
    anim.append(lambda t: look((-1.3 + 2.4 * t, -8.6 + 1.6 * ease(t), .55), (-1.0 + 2.0 * t, 0, .12)))
    anim.append(lambda t: [setattr(o, "location", (o.location.x, o.location.y, z + .035 * math.sin(6.3 * t + x * .5))) for o, z, x in Z]); Z = [(o, o.location.z, o.location.x) for o in a]
if SC in ("hairs", "stick"):
    back(green if SC == "hairs" else [(.30, .12, .05), (.4, .22, .08), (.12, .05, .03)], (.012, .02, .012) if SC == "hairs" else (.022, .012, .008)); thread(0, 0, .05); D = drops(r=.24, step=.9, x0=-4.5, n=11, skip=5); mid = ball((0, 0, 0), .26, glue, (1.2, 1, 1))
    e, side, at = leg((0, 0, 0), (.42, .10, 1), hairs=1300, long=.36)
if SC == "hairs":
    anim.append(lambda t: (setattr(e, "location", (0, 0, .95 - .50 * ease(t / .5) + .02 * math.sin(9 * t))), look((-.6 + .5 * t, -8.8 + 2.4 * ease(t), .7), (.15, 0, .45))))
if SC == "stick":
    V0 = 28; seg = 28; me = bpy.data.meshes.new("s"); me.from_pydata([(0, 0, 0)] * ((V0 + 1) * seg), [], [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(V0) for j in range(seg)]); me.materials.append(glue); st = bpy.data.objects.new("s", me); s.collection.objects.link(st); smooth(st)
    def pull(t):
        up = .30 + 1.05 * ease(t / .85) + .02 * math.sin(20 * t); e.location = (0, 0, up); top = Vector((.05, .02, up + .02)); thin = .13 / (1 + 1.6 * (up - .3))
        for i in range(V0 + 1):
            f = i / V0; c = Vector((0, 0, .08)).lerp(top, f); r = thin + (.20 - thin) * (1 - f) ** 5 + (.17 - thin) * f ** 5
            for j in range(seg): a_ = 2 * math.pi * j / seg; st.data.vertices[i * seg + j].co = c + Vector((math.cos(a_) * r, math.sin(a_) * r, 0))
        st.data.update(); mid.scale = (1.2, 1, 1 + .25 * ease(t)); mid.location.z = .05 * ease(t); look((.5 - .4 * t, -8.4 + 1.0 * t, .8), (.1, 0, .75))
    anim.append(pull)
if SC in ("coat", "wash"):
    back(green if SC == "coat" else blue, (.012, .02, .014) if SC == "coat" else (.03, .05, .075)); e, side, at = leg((-2.0, 0, -2.6), (.62, .05, 1), length=7, r0=.2, r1=.62, coat=1. if SC == "coat" else .25, hairs=1500, long=.40)
if SC == "coat":
    sh = tube([tuple(at(i / 12)[0]) for i in range(12)], [at(i / 12)[1] * 1.08 for i in range(12)], film("film", (1, .985, .95), .40, .12), 12); L = light((-5, -4, 0), 1.6, 620, (1, .98, .92), (-1, 0, 0))
    anim.append(lambda t: (setattr(L, "location", (-6 + 9 * ease(t), -4.5, -4 + 8 * ease(t))), look((-.9 - .4 * t, -10.6 + 1.2 * t, .3), (-1.1, 0, .1))))
if SC == "wash":
    gl = mat("glass", (1, 1, 1), .01, trans=1, ior=1.47); T, TR = at(.60); X_ = T.x + .05; Y_ = -.30; tube([(X_, Y_, 7), (X_, Y_, 4.2), (X_, Y_, 3.3), (X_, Y_, T.z + 1.75)], [.42, .42, .20, .10], film("glass", (.86, .95, 1), .5), 12)
    tube([(X_, Y_, 7), (X_, Y_, 4.2), (X_, Y_, 3.3), (X_, Y_, T.z + 1.8)], [.33, .33, .14, .06], film("in", (.45, .75, .95), .25), 12); dr = [ball((0, 0, 0), .17, glue) for _ in range(4)]
    n_ = 24; w1 = tube([tuple(at(.62 - .60 * i / n_)[0]) for i in range(n_)], [at(.62 - .60 * i / n_)[1] * (1.13 + .07 * math.sin(i * 1.7)) for i in range(n_)], film("water", (.86, .96, 1), .22, .55), 12); w1.data.use_fill_caps = False; fall = [ball((0, 0, 0), .15, glue) for _ in range(3)]; tipz = at(.02)[0]
    def run(t):
        z0 = T.z + 1.62; zc = T.z + TR * .9
        for k, o in enumerate(dr):
            u = t * 2.6 - k * .62
            if u < 0: o.scale = (.001,) * 3
            elif u < .4: o.location = (X_, Y_, z0 - .10 * u); g_ = .35 + .65 * u / .4; o.scale = (g_, g_, g_ * 1.2)
            else: v = (u - .4) / .2; o.location = (X_, Y_, z0 + (zc - z0) * min(1, v) ** 2); o.scale = (.95, .95, 1.25) if v < 1 else (.001,) * 3
        w1.data.bevel_factor_end = max(.001, ease((t - .20) / .62)); w1.hide_render = t < .21
        for k, o in enumerate(fall):
            u = (t - .74 - k * .12) / .13; o.scale = (.001,) * 3 if not 0 < u else (1, 1, 1.2); o.location = tipz + Vector((0, 0, -.1 - 2.4 * max(0, u) ** 2))
        look((-.6, -16.4 + 1.2 * t, .75), (-.75, 0, .6))
    anim.append(run)
# ---- gecko foot (27 Dec): forest = the hairs of the pad | split = one hair and its fine ends | touch = the ends meet the wall | peel = the toe rolls off like tape
def mesh(name, V, F, m, sm=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(m); o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return smooth(o) if sm else o
def stick(V, F, P, R, n=6):                       # a thin round stick through the points P
    k0 = len(V)
    for i, (p, r) in enumerate(zip(P, R)):
        g = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); q = g.cross(Vector((.31, .9, .2))).normalized(); q2 = g.cross(q)
        for z in range(n): V.append(p + (q * math.cos(2 * math.pi * z / n) + q2 * math.sin(2 * math.pi * z / n)) * r)
    for i in range(len(P) - 1):
        for z in range(n): F.append((k0 + i * n + z, k0 + i * n + (z + 1) % n, k0 + (i + 1) * n + (z + 1) % n, k0 + (i + 1) * n + z))
def seta(h, r, twigs, spread, plate, bend=.35, rnd=random):      # one hair: a bent stem that splits into fine twigs, each with a flat little plate
    V, F = [], []; st = lambda t: Vector((bend * h * t * t, 0, h * t)); stick(V, F, [st(i / 10) for i in range(11)], [r * (1 - .35 * i / 10) for i in range(11)], 9); ends = []
    for k in range(twigs):
        t0 = rnd.uniform(.62, 1); b = st(t0); a = rnd.uniform(0, 6.283); q = math.sqrt(rnd.random()) * spread; top = Vector((st(1).x + bend * h * .18 + q * math.cos(a), q * math.sin(a), h * 1.17 + rnd.uniform(-.03, .03) * h)); mid_ = b.lerp(top, .5) + Vector((-(top.x - b.x) * .22, -(top.y - b.y) * .22, .02 * h)); w = r * .22
        stick(V, F, [b, mid_, top], [w, w * .7, w * .45], 5); d = Vector((1, .25 * math.sin(a), .55)).normalized(); e_ = Vector((0, 1, 0)); k1 = len(V); V += [top - e_ * plate * .12, top + e_ * plate * .12, top + d * plate + e_ * plate * .5, top + d * plate - e_ * plate * .5]; F.append((k1, k1 + 1, k1 + 2, k1 + 3)); ends.append(top + d * plate * .6)
    return V, F, ends
if SC in ("forest", "split", "touch", "peel"):
    warm = [(.42, .20, .08), (.30, .12, .05), (.16, .07, .10), (.5, .32, .14)]; back(warm, (.020, .012, .012)); horn = mat("horn", (.80, .52, .30), .33, trans=.18, sss=.35, coat=.25); base = mat("base", (.42, .20, .13), .55, sss=.2)
if SC == "forest":
    kinds = []
    for k in range(7): V, F, _ = seta(2.0, .055, 26, .20, .07, bend=random.uniform(.28, .42)); o = mesh("k", V, F, horn); o.location = (0, 0, -99); kinds.append(o.data)
    for i in range(-15, 16):
        for j in range(0, 46):
            if j % 9 == 8: continue
            o = bpy.data.objects.new("i", random.choice(kinds)); s.collection.objects.link(o); o.location = (i * .42 + random.uniform(-.1, .1), j * .42 - 3 + random.uniform(-.1, .1), -.25 * ((j % 9) / 9)); o.rotation_euler = (random.uniform(-.07, .07), random.uniform(-.07, .07), 1.57 + random.uniform(-.25, .25)); c_ = random.uniform(.9, 1.1); o.scale = (c_,) * 3
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, -.1)); bpy.context.object.data.materials.append(base); cam.data.dof.aperture_fstop = .5
    anim.append(lambda t: look((-1.0 + 1.3 * t, -9.0 + 2.6 * ease(t), 6.0 - 1.0 * ease(t)), (-.2 + .3 * t, .6 + 1.2 * t, 1.3)))
if SC == "split":
    V, F, ends = seta(3.4, .13, 170, .62, .15); mesh("one", V, F, horn); cam.data.dof.aperture_fstop = .16
    for x, y in ((-3.2, 2.6), (-1.6, 3.6), (1.9, 3.0), (3.4, 4.2), (.2, 5.2), (-4.6, 5.0), (5.0, 6.0)): V, F, _ = seta(3.4, .13, 60, .6, .15); o = mesh("far", V, F, horn); o.location = (x, y, random.uniform(-.3, .2))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, .02)); bpy.context.object.data.materials.append(base)
    anim.append(lambda t: look((.8 - 1.2 * ease(t), -14.0 + 7.4 * ease(t), 2.8 + 1.7 * ease(t)), (.85 + .75 * ease(t), 0, 1.7 + 1.45 * ease(t))))
if SC == "touch":
    wall = mat("wall", (.78, .74, .66), .8); n_ = 90; V = [Vector((-6 + 12 * i / n_, -3 + 9 * j / n_, 0)) for i in range(n_ + 1) for j in range(n_ + 1)]
    for v in V: v.z = .05 * math.sin(v.x * 2.1 + v.y) + .035 * math.sin(v.x * 5.3 - v.y * 3.1) + random.uniform(-.006, .006)
    mesh("wall", V + [v + Vector((0, 0, 3)) for v in V[:1]], [(i * (n_ + 1) + j, (i + 1) * (n_ + 1) + j, (i + 1) * (n_ + 1) + j + 1, i * (n_ + 1) + j + 1) for i in range(n_) for j in range(n_)], wall); hz = lambda x, y: .05 * math.sin(x * 2.1 + y) + .035 * math.sin(x * 5.3 - y * 3.1)
    tw = []; glow = mat("glow", (1, .6, .2), .4, emit=(1, .55, .16), power=7); G = []
    for k in range(120):
        x, y = random.uniform(-3.6, 3.6), random.uniform(-1.6, 3.6); V, F = [], []; L = random.uniform(3.2, 3.8); P = [Vector((-.9 * (1 - q) ** 1.6, .1 * math.sin(k + q * 3), -L * (1 - q))) for q in (0, .25, .5, .75, .92, 1)]; stick(V, F, P, [.05, .046, .04, .034, .03, .035], 8)
        k1 = len(V); V += [Vector((0, -.05, 0)), Vector((0, .05, 0)), Vector((.12, .17, .012)), Vector((.36, .20, .02)), Vector((.36, -.20, .02)), Vector((.12, -.17, .012))]; F.append(tuple(range(k1, k1 + 6))); o = mesh("t", V, F, horn); tw.append((o, x, y, random.uniform(0, .35)))
        g = ball((x + .2, y, 0), .10, glow, (1.5, 1.1, .22), 12); G.append(g)
    lp_ = light((0, -4, -1.2), 2.5, 260, (1, .85, .7), (0, 0, 0)); cam.data.dof.aperture_fstop = .2
    def meet(t):
        for (o, x, y, d), g in zip(tw, G):
            u = ease((t - .06 - d) / .38); o.location = (x, y, hz(x + .2, y) - .035 - 1.15 * (1 - u)); w_ = ease((t - .46 - d * .8) / .12); g.location.z = hz(x + .2, y) - .03; g.scale = (1.5 * w_ + .001, 1.1 * w_ + .001, .22 * w_ + .001)
        look((-1.2 + 1.3 * t, -9.2 + 2.0 * ease(t), -2.1), (0, 0, -.75))
    anim.append(meet)
if SC == "peel":
    wm = mat("plaster", (.80, .74, .60), .85); bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.27)); w_ = bpy.context.object; w_.data.materials.append(wm); nd = wm.node_tree.nodes; no = nd.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3; no.inputs["Detail"].default_value = 9; bu = nd.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .06; wm.node_tree.links.new(no.outputs["Fac"], bu.inputs["Height"]); wm.node_tree.links.new(bu.outputs["Normal"], nd["Principled BSDF"].inputs["Normal"])
    sk = mat("gecko", (.50, .27, .15), .5, sss=.12); nd = sk.node_tree.nodes; vo = nd.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 7; bu = nd.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 1; bu.inputs["Distance"].default_value = .12; bu.invert = True; sk.node_tree.links.new(vo.outputs["Distance"], bu.inputs["Height"]); sk.node_tree.links.new(bu.outputs["Normal"], nd["Principled BSDF"].inputs["Normal"])
    Ln, NS, NA = 7.0, 90, 20; half = lambda q: .50 + .55 * math.exp(-((q - .72) / .24) ** 2) if q < .93 else (.50 + .55 * math.exp(-((q - .72) / .24) ** 2)) * max(.02, math.sqrt(max(0, 1 - ((q - .93) / .07) ** 2)))
    toe = mesh("toe", [(0, 0, 0)] * ((NS + 1) * NA), [(i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j) for i in range(NS) for j in range(NA)], sk); FR = []; rows = 20; hv, hf, hs = [], [], []
    for a_ in range(rows):
        q = .40 + .53 * a_ / rows
        for b_ in range(54):
            y = (b_ / 53 - .5) * 2 * half(q) * .9; k0 = len(hs); jx = random.uniform(-.02, .02); hs += [(q * Ln + jx, y - .011, 0), (q * Ln + jx, y + .011, 0), (q * Ln + jx + .10, y + .006, .20), (q * Ln + jx + .10, y - .006, .20)]; hf.append((k0, k0 + 1, k0 + 2, k0 + 3))
            hs += [(q * Ln + jx - .03, y, 0), (q * Ln + jx + .03, y, 0), (q * Ln + jx + .13, y, .20), (q * Ln + jx + .08, y, .20)]; hf.append((k0 + 4, k0 + 5, k0 + 6, k0 + 7))
    hairs_ = mesh("hairs", [(0, 0, 0)] * len(hs), hf, mat("pale", (.86, .62, .46), .4, sss=.2)); claw = tube([(0, 0, 0), (.2, 0, .1), (.35, 0, 0)], [.07, .05, .006], mat("claw", (.12, .06, .04), .25, coat=.6), 5)
    def frame_(x, s0, Rr):                        # place, along and outward direction of the toe's middle line
        if x <= s0: return Vector((x, 0, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))
        a_ = min((x - s0) / Rr, 2.5); rest = (x - s0) - a_ * Rr; d = Vector((math.cos(a_), 0, math.sin(a_))); return Vector((s0 + Rr * math.sin(a_), 0, Rr * (1 - math.cos(a_)))) + d * rest, d, Vector((-math.sin(a_), 0, math.cos(a_)))
    def roll(t):
        u = ease((t - .12) / .74); s0 = Ln * (1.0 - .56 * u); Rr = 1.9 - .75 * u; lift = .0
        for i in range(NS + 1):
            q = i / NS; p, d, n = frame_(q * Ln, s0, Rr); w = half(q); th = (.36 - .16 * q) * (1 if q < .93 else max(.05, math.sqrt(max(0, 1 - ((q - .93) / .07) ** 2))))
            for j in range(NA): b_ = 2 * math.pi * j / NA; toe.data.vertices[i * NA + j].co = p + Vector((0, math.cos(b_) * w, 0)) + n * (math.sin(b_) * th * (1 if math.sin(b_) > 0 else .30) + .0)
        toe.data.update()
        for k, (x, y, dn) in enumerate(hs): p, d, n = frame_(x, s0, Rr); hairs_.data.vertices[k].co = p + Vector((0, y, 0)) - n * (.07 + dn)
        hairs_.data.update(); p, d, n = frame_(Ln * .985, s0, Rr); claw.matrix_world = __import__("mathutils").Matrix.Translation(p) @ __import__("mathutils").Matrix((d, (0, 1, 0), n)).transposed().to_4x4(); look((3.6 - .5 * t, -15.0 + 1.4 * t, 2.2), (3.5 - .5 * t, 0, 1.3)); cam.rotation_euler.rotate_axis("Z", -1.5708)
    light((8, -5, 2.5), 2.5, 520, (1, .9, .78), (4, 0, 0)); cam.data.dof.aperture_fstop = .5; anim.append(roll)
for f in range(N):
    if ONLY and (f % int(ONLY.split("/")[1]) != int(ONLY.split("/")[0]) if "/" in ONLY else f != int(ONLY)): continue
    for a in anim: a(f / max(1, N - 1))
    s.render.filepath = f"{OUT}/f{f:03d}.png"; bpy.ops.render.render(write_still=True)
