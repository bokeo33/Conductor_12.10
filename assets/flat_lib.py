"""Flat 'maestro style' modelling helpers (run inside Blender).

Style lock: everything copies the conductor avatar (greenroom.blend, collection gr_avatar):
pill-shaped face, dot eyes, pink cheeks, thick brows, detached ball shoulders, capsule arms,
ball hands, matte Principled materials (roughness .6-.85, no metal except a touch on brass).

A Mesh collects many primitives into one bmesh with per-face material slots. Every primitive is
built in local coordinates and then moved by the current matrix (self.M), so whole people can be
placed, turned and tilted with push()/pop().
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

V = Vector
D2R = math.pi / 180


def lin(hexcol):
    h = hexcol.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def mat(name, hexcol, rough=.85, metal=0.0):
    """Get-or-create a plain Principled material (the conductor's matte look)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = lin(hexcol)
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Strength'].default_value = 0.0
    m.diffuse_color = (*c, 1)
    return m


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def frame(x, y, z):
    """3x3 matrix with the given column vectors."""
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def look(d, up=V((0, 0, 1))):
    """Rotation that sends +Z to d."""
    d = V(d).normalized()
    return V((0, 0, 1)).rotation_difference(d).to_matrix()


class Mesh:
    def __init__(self, lod=1.0):
        self.lod = lod
        self.bm = bmesh.new()
        self.mats = []
        self.M = Matrix.Identity(4)
        self.stack = []

    # ---- transform stack
    def push(self, M):
        self.stack.append(self.M)
        self.M = self.M @ M

    def pop(self):
        self.M = self.stack.pop()

    # ---- bookkeeping
    def q(self, n, lo=6):
        """Segment count scaled by the level of detail."""
        return max(lo, int(round(n * self.lod)))

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _end(self, verts, m, smooth=True, local=None):
        """Move the verts a primitive just made by the current matrix and give their faces material m."""
        T = self.M @ (local or Matrix.Identity(4))
        for v in verts:
            v.co = T @ v.co
        mi = self._mi(m)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi
            f.smooth = smooth

    # ---- primitives (local coordinates)
    def ell(self, c, r, m, seg=14, rings=9, R=None, smooth=True):
        """Ellipsoid, centre c, radii r = (rx, ry, rz), optional 3x3 rotation R."""
        n = bmesh.ops.create_uvsphere(self.bm, u_segments=self.q(seg), v_segments=self.q(rings, 4), radius=1.0)['verts']
        R4 = (R.to_4x4() if R is not None else Matrix.Identity(4))
        self._end(n, m, smooth, Matrix.Translation(V(c)) @ R4 @ Matrix.Diagonal((*r, 1)))

    def ball(self, c, r, m, seg=12, rings=8):
        self.ell(c, (r, r, r), m, seg, rings)

    def cyl(self, p1, p2, r1, r2, m, seg=12, caps=True, smooth=True, sx=1.0):
        p1, p2 = V(p1), V(p2)
        d = p2 - p1
        n = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=self.q(seg), radius1=r1, radius2=r2, depth=d.length)['verts']
        L = Matrix.Translation((p1 + p2) / 2) @ look(d).to_4x4() @ Matrix.Diagonal((sx, 1, 1, 1))
        self._end(n, m, smooth, L)

    def capsule(self, p1, p2, r1, r2, m, seg=10):
        self.cyl(p1, p2, r1, r2, m, seg, caps=False)
        self.ball(p1, r1, m, seg, max(6, seg * 2 // 3))
        self.ball(p2, r2, m, seg, max(6, seg * 2 // 3))

    def box(self, c, size, m, R=None):
        n = bmesh.ops.create_cube(self.bm, size=1.0)['verts']
        R4 = (R.to_4x4() if R is not None else Matrix.Identity(4))
        self._end(n, m, False, Matrix.Translation(V(c)) @ R4 @ Matrix.Diagonal((*size, 1)))

    def torus(self, c, R, r, m, normal=(0, 0, 1), seg=20, tseg=8):
        seg, tseg = self.q(seg, 8), self.q(tseg, 4)
        verts = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring = []
            for j in range(tseg):
                b = 2 * math.pi * j / tseg
                ring.append(self.bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
            verts.append(ring)
        for i in range(seg):
            A, B = verts[i], verts[(i + 1) % seg]
            for j in range(tseg):
                self.bm.faces.new((A[j], B[j], B[(j + 1) % tseg], A[(j + 1) % tseg]))
        self._end([v for r in verts for v in r], m, True, Matrix.Translation(V(c)) @ look(normal).to_4x4())

    def tube(self, pts, r, m, seg=8, caps=True, closed=False):
        """Sweep a circle along a polyline; r is a float or a list (one per point)."""
        pts = [V(p) for p in pts]
        seg = self.q(seg, 4)
        k = len(pts)
        rs = r if isinstance(r, (list, tuple)) else [r] * k
        T = []
        for i in range(k):
            t = (pts[(i + 1) % k] - pts[(i - 1) % k]) if closed else (pts[min(i + 1, k - 1)] - pts[max(i - 1, 0)])
            T.append(t.normalized())
        ref = V((0, 0, 1)) if abs(T[0].z) < .9 else V((1, 0, 0))
        N = (ref - T[0] * ref.dot(T[0])).normalized()
        rings = []
        for i in range(k):
            N = (N - T[i] * N.dot(T[i])).normalized()
            B = T[i].cross(N)
            rings.append([self.bm.verts.new(pts[i] + rs[i] * (math.cos(2 * math.pi * j / seg) * N + math.sin(2 * math.pi * j / seg) * B)) for j in range(seg)])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
        for A, Bv in pairs:
            for j in range(seg):
                self.bm.faces.new((A[j], A[(j + 1) % seg], Bv[(j + 1) % seg], Bv[j]))
        if caps and not closed:
            c0 = self.bm.verts.new(pts[0] - T[0] * rs[0] * .6)
            c1 = self.bm.verts.new(pts[-1] + T[-1] * rs[-1] * .6)
            for j in range(seg):
                self.bm.faces.new((c0, rings[0][(j + 1) % seg], rings[0][j]))
                self.bm.faces.new((c1, rings[-1][j], rings[-1][(j + 1) % seg]))
        n = [v for r in rings for v in r] + ([c0, c1] if caps and not closed else [])
        self._end(n, m, True)

    def poly(self, pts, m, thick=.004, normal=None):
        """Flat polygon plate (a thin prism) through 3D points pts, thickness along normal."""
        pts = [V(p) for p in pts]
        nrm = V(normal) if normal is not None else (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        A = [self.bm.verts.new(p + nrm * thick / 2) for p in pts]
        B = [self.bm.verts.new(p - nrm * thick / 2) for p in pts]
        self.bm.faces.new(A)
        self.bm.faces.new(list(reversed(B)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.bm.faces.new((A[j], A[i], B[i], B[j]))
        self._end(A + B, m, False)

    def copy(self, obj, m, offset=(0, 0, 0), scale=1.0, R=None, pivot=(0, 0, 0)):
        """Copy another object's mesh (in world space), shifted by offset, scaled/rotated about pivot."""
        pv = V(pivot)
        R4 = (R.to_4x4() if R is not None else Matrix.Identity(4))
        L = Matrix.Translation(pv + V(offset)) @ R4 @ Matrix.Diagonal((scale, scale, scale, 1)) @ Matrix.Translation(-pv)
        tmp = bmesh.new()
        tmp.from_mesh(obj.data)
        bmesh.ops.transform(tmp, matrix=self.M @ L @ obj.matrix_world, verts=tmp.verts)
        self.merge(tmp, {0: m})

    def merge(self, tmp, matmap):
        """Append a finished bmesh (already in place); matmap: its material index -> material."""
        for f in tmp.faces:
            f.material_index = self._mi(matmap.get(f.material_index) or next(iter(matmap.values())))
        me = bpy.data.meshes.new('_tmpcopy')
        tmp.to_mesh(me)
        tmp.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    # ---- output
    def empty(self):
        return len(self.bm.faces) == 0

    def obj(self, name, c):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        c.objects.link(o)
        return o


# ---------------------------------------------------------------- the pill face
class Pill:
    """The conductor's face: a capsule (radius r, depth ry) from z0 to z1 (axis ends), facing -Y."""

    def __init__(self, c=(0, 0, 0), r=.155, ry=.152, z0=1.055, z1=1.215):
        self.c, self.r, self.ry, self.z0, self.z1 = V(c), r, ry, z0, z1

    def at(self, x, z, off=0.0):
        dz = (z - self.z1) if z > self.z1 else ((self.z0 - z) if z < self.z0 else 0.0)
        k = 1 - (x / self.r) ** 2 - (dz / self.r) ** 2
        y = -self.ry * math.sqrt(max(k, .02)) - off
        return self.c + V((x, y, z))

    def nrm(self, x, z):
        dz = (z - self.z1) if z > self.z1 else ((z - self.z0) if z < self.z0 else 0.0)
        p = self.at(x, z) - self.c
        return V((x / self.r ** 2, p.y / self.ry ** 2, dz / self.r ** 2)).normalized()

    def dot(self, mesh, x, z, w, h, m, off=.002, rot=0.0, depth=.012, seg=12):
        """A flat oval stuck on the face (eyes, cheeks): an ellipsoid squashed along the surface normal."""
        p = self.at(x, z, -depth * .35 + off)
        nz = self.nrm(x, z)
        up = V((0, 0, 1))
        sx = up.cross(nz).normalized() if abs(nz.z) < .95 else V((1, 0, 0))
        sy = nz.cross(sx).normalized()
        R = frame(sx, nz, sy) @ Matrix.Rotation(rot * D2R, 3, 'Y')
        mesh.ell(p, (w / 2, depth / 2, h / 2), m, seg, max(6, seg // 2), R=R)

    def line(self, mesh, pts2d, r, m, off=.004, seg=6):
        """A tube lying on the face through (x, z) points (brows, smiles, closed eyes)."""
        pts = [self.at(x, z, off) for x, z in pts2d]
        mesh.tube(pts, r, m, seg)


def arc(cx, cz, w, h, n=7, a0=0.0, a1=math.pi):
    """Points on a half-ellipse arc: from angle a0 to a1 (0 = right, pi/2 = top)."""
    return [(cx + w / 2 * math.cos(a0 + (a1 - a0) * i / (n - 1)), cz + h * math.sin(a0 + (a1 - a0) * i / (n - 1))) for i in range(n)]


def bez(p0, p1, p2, steps=8):
    p0, p1, p2 = V(p0), V(p1), V(p2)
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / steps for i in range(steps + 1)]]
