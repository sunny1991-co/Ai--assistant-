"""Own 3D shot for the line '35+0' of the Balaji film (90 rupees a month, 32 crore years): one coin, then stacks of coins rising to the horizon while the camera draws back.
python coins3d.py NAME OUTDIR FRAMES W H SAMPLES K/N   (or K = one frame number with a ! for a test)"""
import bpy, math, random, sys
from pathlib import Path
_, name, out, F, W, H, S, part = sys.argv; F, W, H, S = int(F), int(W), int(H), int(S); Path(out).mkdir(parents=True, exist_ok=True); random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(n, col, metal, rough, bump=0, scale=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    if bump: k = t.nodes.new("ShaderNodeTexNoise"); k.inputs["Scale"].default_value = scale; u = t.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; t.links.new(k.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], b.inputs["Normal"])
    return m
GOLD, SILV, WOOD = mat("g", (.83, .56, .2), 1, .3, .08, 9), mat("s", (.62, .6, .57), 1, .34, .08, 9), mat("w", (.07, .032, .014), 0, .42, .25, 5)
def grain(m):                                         # long fibres of a dark table
    t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); c = t.nodes.new("ShaderNodeTexCoord"); p = t.nodes.new("ShaderNodeMapping"); p.inputs["Scale"].default_value = (.12, 2.6, 1); n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 9; r = t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .36, .66; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.018, .008, .004, 1), (.12, .055, .022, 1)
    t.links.new(c.outputs["Object"], p.inputs["Vector"]); t.links.new(p.outputs[0], n.inputs["Vector"]); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .55
grain(WOOD)
def profile(z0, r, h, dx, dy, V, P, N=40):            # one coin: rounded edge, raised rim, sunk face
    ring = [(0, h * .8), (r * .62, h * .8), (r * .64, h * .93), (r * .7, h * .93), (r * .72, h * .8), (r * .86, h * .8), (r * .9, h), (r * .97, h), (r, h * .9), (r, h * .1), (r * .97, 0)]; base = len(V)
    for q, z in ring:
        for i in range(N): a = 2 * math.pi * i / N; V.append((dx + q * math.cos(a), dy + q * math.sin(a), z0 + z))
    for j in range(len(ring) - 1):
        for i in range(N): P.append((base + j * N + i, base + (j + 1) * N + i, base + (j + 1) * N + (i + 1) % N, base + j * N + (i + 1) % N))
def stack(n, m):
    V, P = [], []
    for k in range(n): j = .05 if n > 1 else 0; profile(k * .2, 1, .19, random.uniform(-j, j), random.uniform(-j, j), V, P)
    e = bpy.data.meshes.new("c"); e.from_pydata(V, [], P); e.materials.append(m); e.polygons.foreach_set("use_smooth", [True] * len(P)); e.update(); bpy.ops.object.select_all(action="DESELECT"); return e
def put(e, x, y, z): o = bpy.data.objects.new("o", e); o.location = (x, y, z); o.rotation_euler[2] = random.uniform(0, 6.3); sc.collection.objects.link(o); return o
KIND = [(n, stack(n, m)) for n in (7, 10, 13, 16, 20) for m in (GOLD, GOLD, SILV)]; first = put(stack(1, GOLD), 0, 0, 0)
tx = bpy.data.curves.new("t", "FONT"); tx.body = "1"; tx.size = 1.05; tx.extrude = .02; tx.bevel_depth = .012; tx.align_x = tx.align_y = "CENTER"; to_ = bpy.data.objects.new("t", tx); to_.location = (0, 0, .165); to_.rotation_euler[2] = -.35; sc.collection.objects.link(to_); tx.materials.append(GOLD)
ease = lambda t: max(0, min(1, t)) ** 2 * (3 - 2 * max(0, min(1, t))); ST = []
for iy in range(-3, 60):
    for ix in range(-46, 47):
        if abs(ix) > 9 + iy * .75 or (ix == 0 and iy == 0): continue
        if iy <= 0 and abs(ix) < 2 + -iy: continue                        # free view on the first coin
        n, e = random.choice(KIND); x, y = ix * 2.7 + random.uniform(-.25, .25), iy * 2.7 + random.uniform(-.25, .25); ST.append((put(e, x, y, -9), n * .2, math.hypot(x, y * .8)))
bpy.ops.mesh.primitive_plane_add(size=600); bpy.context.object.data.materials.append(WOOD)
def light(loc, size, e, col, to):
    d = bpy.data.lights.new("l", "AREA"); d.size = size; d.energy = e; d.color = col; o = bpy.data.objects.new("l", d); o.location = loc; sc.collection.objects.link(o); v = o.location - __import__("mathutils").Vector(to); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
light((-9, 5, 12), 4, 2600, (1, .72, .4), (0, 0, 0)); light((30, 60, 40), 26, 42000, (1, .7, .38), (0, 45, 0)); light((-45, 95, 34), 26, 42000, (1, .62, .3), (0, 80, 0)); light((12, -10, 7), 6, 500, (.45, .6, 1), (0, 0, 0))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.012, .014, .02, 1)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 34; cd.dof.use_dof = True; cd.dof.aperture_fstop = .9
from mathutils import Vector
def pose(f):
    t = f / (F - 1); q = ease((t - .1) / .9); a = -.5 + .75 * t; r = 5.2 * (30 / 5.2) ** q; h = 1.7 * (13 / 1.7) ** q; to = Vector((0, 22 * q, .1 + .5 * q)); cam.location = (r * math.sin(a), -r * math.cos(a), h); cam.rotation_euler = (cam.location - to).to_track_quat("Z", "Y").to_euler(); cd.dof.focus_distance = (cam.location - Vector((0, 3 * q, 0))).length
    for o, z, d in ST: o.location[2] = -z - .1 + (z + .1) * ease((t - .1 - .0062 * d) / .16)
sc.render.engine = "CYCLES"; sc.cycles.samples = S; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .4; sc.render.use_persistent_data = True
if part.endswith("!"): L = [int(part[:-1])]
else: k, n = map(int, part.split("/")); L = range(k, F, n)
for f in L: pose(f); sc.render.filepath = f"{out}/f{f:03d}.png"; bpy.ops.render.render(write_still=True)
