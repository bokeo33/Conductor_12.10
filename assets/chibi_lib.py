"""Shared modelling helpers for the chibi musicians / audience (run inside Blender).

All meshes are written in world coordinates (object transforms stay identity),
so they can later be joined and skinned without applying transforms.
Characters face -Y (toward the audience / conductor). Units: meters.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

V = Vector
COL = {"c": None}
MATS = {}


def set_collection(c):
    COL["c"] = c


def mat(name, rgb, rough=0.6, metal=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    MATS[name] = m
    return m


def _obj(name, bm, m, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    COL["c"].objects.link(o)
    return o


def basis(p1, p2, side=None):
    p1, p2 = V(p1), V(p2)
    z = p2 - p1
    L = z.length
    z.normalize()
    s = V(side) if side is not None else (V((0, 0, 1)) if abs(z.z) < 0.9 else V((1, 0, 0)))
    x = s - z * s.dot(z)
    if x.length < 1e-6:
        x = V((1, 0, 0)) - z * z.x
    x.normalize()
    y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, p1.x), (x.y, y.y, z.y, p1.y), (x.z, y.z, z.z, p1.z), (0, 0, 0, 1)))
    return M, L


def lathe(name, p1, p2, prof, m, seg=16, sx=1.0, sy=1.0, n=2.0, side=None, smooth=True):
    """Surface of revolution along p1->p2. prof: [(t, r)], t as a fraction of the length
    (may go outside 0..1). Rings are superellipses (n=2 round, larger = boxier),
    scaled by sx along `side` and sy along the third axis."""
    M, L = basis(p1, p2, side)
    bm = bmesh.new()
    rings = []
    for t, r in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new(M @ V((0, 0, t * L)))])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            c, s = math.cos(a), math.sin(a)
            x = math.copysign(abs(c) ** (2 / n), c)
            y = math.copysign(abs(s) ** (2 / n), s)
            ring.append(bm.verts.new(M @ V((r * x * sx, r * y * sy, t * L))))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1:
            continue
        if len(A) == 1:
            for i in range(seg):
                bm.faces.new((A[0], B[i], B[(i + 1) % seg]))
        elif len(B) == 1:
            for i in range(seg):
                bm.faces.new((A[(i + 1) % seg], A[i], B[0]))
        else:
            for i in range(seg):
                bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, m, smooth)


def capsule(name, p1, p2, r1, r2, m, seg=12, sx=1.0, sy=1.0, side=None, mid=3):
    L = (V(p2) - V(p1)).length
    prof = []
    for k in range(5):
        th = (math.pi / 2) * k / 4
        prof.append((-r1 * math.cos(th) / L, r1 * math.sin(th)))
    for k in range(1, mid + 1):
        f = k / (mid + 1)
        prof.append((f, r1 + (r2 - r1) * f))
    for k in range(4, -1, -1):
        th = (math.pi / 2) * k / 4
        prof.append((1 + r2 * math.cos(th) / L, r2 * math.sin(th)))
    return lathe(name, p1, p2, prof, m, seg=seg, sx=sx, sy=sy, side=side)


def sphere(name, c, r, m, scale=(1, 1, 1), seg=16, rings=10, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    T = Matrix.Translation(V(c)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    bmesh.ops.transform(bm, matrix=T, verts=bm.verts)
    return _obj(name, bm, m, smooth)


def box(name, c, size, m, rot=(0, 0, 0), bevel=0.008, R=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    Rm = R.to_4x4() if R is not None else Euler(rot).to_matrix().to_4x4()
    T = Matrix.Translation(V(c)) @ Rm @ Matrix.Diagonal((*size, 1))
    bmesh.ops.transform(bm, matrix=T, verts=bm.verts)
    o = _obj(name, bm, m, smooth=False)
    if bevel > 0:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
    return o


def tube(name, pts, r, m, seg=8, caps=True, smooth=True, closed=False):
    """Sweep a circle along a polyline; r is a float or one radius per point."""
    pts = [V(p) for p in pts]
    n = len(pts)
    rs = r if isinstance(r, (list, tuple)) else [r] * n
    T = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        T.append(t.normalized())
    ref = V((0, 0, 1)) if abs(T[0].z) < 0.9 else V((1, 0, 0))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(n):
        N = (N - T[i] * N.dot(T[i])).normalized()
        B = T[i].cross(N)
        rings.append([bm.verts.new(pts[i] + rs[i] * (math.cos(2 * math.pi * k / seg) * N + math.sin(2 * math.pi * k / seg) * B)) for k in range(seg)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for A, Bv in pairs:
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], Bv[(k + 1) % seg], Bv[k]))
    if caps and not closed:
        c0 = bm.verts.new(pts[0] - T[0] * rs[0] * 0.5)
        c1 = bm.verts.new(pts[-1] + T[-1] * rs[-1] * 0.5)
        for k in range(seg):
            bm.faces.new((c0, rings[0][(k + 1) % seg], rings[0][k]))
            bm.faces.new((c1, rings[-1][k], rings[-1][(k + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, m, smooth)


def bezier(p0, p1, p2, steps=8, p3=None):
    """Quadratic (or cubic with p3) bezier points."""
    p0, p1, p2 = V(p0), V(p1), V(p2)
    out = []
    for i in range(steps + 1):
        t = i / steps
        if p3 is None:
            out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2)
        else:
            q = V(p3)
            out.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * q)
    return out


def taper(n, r0, r1, pw=1.0):
    return [r0 + (r1 - r0) * (i / (n - 1)) ** pw for i in range(n)]


class Head:
    """Surface helper for a (slightly squashed) sphere head facing -Y."""

    def __init__(self, c, r, sz=0.96):
        self.c, self.r, self.sz = V(c), r, sz

    def dir(self, dx, dz):
        dy = -math.sqrt(max(0.0, 1 - dx * dx - dz * dz))
        return V((dx, dy, dz))

    def at(self, dx, dz, off=0.0, dy=None):
        d = self.dir(dx, dz) if dy is None else V((dx, dy, dz)).normalized()
        return self.c + V((d.x * (self.r + off), d.y * (self.r + off), d.z * (self.r + off) * self.sz))


def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    t = 0
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        o.evaluated_get(dg).to_mesh_clear()
    return t
