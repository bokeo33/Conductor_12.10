"""Pilot: rebuilt chibi musicians (violin, cello), static pose, no rig yet.

Run inside Blender:  exec(open(".../assets/build_musicians.py").read())
Needs chibi_lib.py next to this file.
"""
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(globals().get("__file__", "")) or "/Users/hongjaehyeong/Desktop/미디어스튜디오 기말/github-upload/assets"
exec(open(os.path.join(HERE, "chibi_lib.py")).read())

V = Vector


# ------------------------------------------------------------------ materials
def palette():
    return dict(
        skin=mat("skin", (0.80, 0.55, 0.42), 0.55),
        hair=mat("hair", (0.10, 0.055, 0.03), 0.45),
        suit=mat("suit", (0.022, 0.022, 0.03), 0.55),
        satin=mat("black", (0.004, 0.004, 0.006), 0.2),
        shirt=mat("shirt", (0.88, 0.88, 0.86), 0.6),
        shoe=mat("shoe", (0.006, 0.006, 0.006), 0.15),
        eye=mat("eyedark", (0.025, 0.015, 0.012), 0.08),
        white=mat("eyewhite", (0.97, 0.97, 0.97), 0.2),
        brow=mat("brow", (0.07, 0.04, 0.025), 0.6),
        cheek=mat("cheek", (0.95, 0.42, 0.40), 0.7),
        lip=mat("lip", (0.55, 0.16, 0.14), 0.4),
        lipstick=mat("lipstick", (0.62, 0.05, 0.08), 0.3),
        varnish=mat("wood", (0.42, 0.11, 0.025), 0.25),
        ebony=mat("darkwood", (0.018, 0.012, 0.01), 0.3),
        maple=mat("maple", (0.75, 0.52, 0.28), 0.5),
        silver=mat("silver", (0.85, 0.85, 0.85), 0.25, 1.0),
        gold=mat("brass", (0.85, 0.6, 0.2), 0.3, 1.0),
        bowhair=mat("paper", (0.93, 0.91, 0.84), 0.7),
        chairwood=mat("chairwood", (0.16, 0.08, 0.035), 0.45),
        felt=mat("felt", (0.03, 0.03, 0.035), 0.9),
        stand=mat("stand", (0.02, 0.02, 0.022), 0.35, 0.6),
    )


# ------------------------------------------------------------------ props
def chair(p, P, x0=0.0):
    o = []
    o.append(box(f"{p}_chair_seat", (x0, 0.03, 0.425), (0.46, 0.44, 0.04), P["chairwood"], bevel=0.012))
    o.append(box(f"{p}_chair_cushion", (x0, 0.02, 0.458), (0.42, 0.40, 0.035), P["felt"], bevel=0.015))
    for sx in (-1, 1):
        for y in (-0.16, 0.22):
            o.append(lathe(f"{p}_chair_leg", (x0 + sx * 0.2, y, 0.0), (x0 + sx * 0.2, y, 0.41), [(0, 0.016), (1, 0.019)], P["chairwood"], seg=8))
        o.append(lathe(f"{p}_chair_post", (x0 + sx * 0.2, 0.235, 0.42), (x0 + sx * 0.205, 0.27, 0.96), [(0, 0.017), (1, 0.015)], P["chairwood"], seg=8))
    o.append(box(f"{p}_chair_back", (x0, 0.26, 0.84), (0.40, 0.025, 0.2), P["chairwood"], rot=(-0.08, 0, 0), bevel=0.01))
    return o


def music_stand(p, P, c):
    c = V(c)
    o = [lathe(f"{p}_stand_pole", c, c + V((0, 0, 0.8)), [(0, 0.011), (1, 0.009)], P["stand"], seg=8)]
    for k in range(3):
        a = k * 2 * math.pi / 3 + math.pi / 2
        o.append(tube(f"{p}_stand_foot", [c + V((0, 0, 0.12)), c + V((math.cos(a) * 0.22, math.sin(a) * 0.22, 0.005))], 0.006, P["stand"], seg=6))
    desk = c + V((0, 0.02, 0.9))
    o.append(box(f"{p}_stand_desk", desk, (0.44, 0.012, 0.28), P["stand"], rot=(math.radians(-30), 0, 0), bevel=0.004))
    o.append(box(f"{p}_stand_lip", desk + V((0, -0.06, -0.125)), (0.44, 0.04, 0.012), P["stand"], rot=(math.radians(-30), 0, 0), bevel=0.003))
    o.append(box(f"{p}_stand_paper", desk + V((0, 0.008, 0.012)), (0.40, 0.004, 0.24), P["bowhair"], rot=(math.radians(-30), 0, 0), bevel=0.0))
    return o


# ------------------------------------------------------------------ string instruments
def string_instrument(p, P, O, u, nrm, s=1.0, depth=0.27, endpin=None):
    """Violin family. O = tail end, u = toward scroll, nrm = top face direction. s scales a violin."""
    O, u = V(O), V(u).normalized()
    w = V(nrm).cross(u).normalized()
    n = u.cross(w).normalized()
    L = 0.25 * s
    o = []
    outline = [(0, 0), (0.015, 0.05), (0.06, 0.075), (0.17, 0.085), (0.3, 0.074), (0.4, 0.052), (0.5, 0.046),
               (0.6, 0.052), (0.7, 0.066), (0.82, 0.07), (0.93, 0.055), (0.985, 0.03), (1, 0)]
    outline = [(t, r * s) for t, r in outline]
    o.append(lathe(f"{p}_body", O, O + u * L, outline, P["varnish"], seg=28, n=6, sx=1.0, sy=depth, side=w))
    # purfling-ish darker edge ring on the top: a slightly larger, thin copy
    o.append(lathe(f"{p}_edge", O - n * 0.001, O + u * L - n * 0.001, [(t, r * 1.012) for t, r in outline], P["ebony"], seg=28, n=6, sy=0.06, side=w))
    top = 0.085 * s * depth  # surface height of the top plate above the axis
    # neck, fingerboard, pegbox, scroll
    o.append(lathe(f"{p}_neck", O + u * L * 0.98, O + u * (L + 0.11 * s), [(0, 0.014 * s), (1, 0.011 * s)], P["varnish"], seg=10, sy=0.9, side=w))
    o.append(lathe(f"{p}_fingerboard", O + u * L * 0.62 + n * (top + 0.006 * s), O + u * (L + 0.11 * s) + n * 0.012 * s,
                   [(0, 0.016 * s), (1, 0.012 * s)], P["ebony"], seg=12, sy=0.3, n=3, side=w))
    pb = O + u * (L + 0.11 * s)
    o.append(lathe(f"{p}_pegbox", pb, pb + u * 0.045 * s, [(0, 0.011 * s), (1, 0.012 * s)], P["varnish"], seg=10, sy=1.0, n=3, side=w))
    for k in (-1, 1):
        for j in (0.012, 0.03):
            q = pb + u * j * s
            o.append(capsule(f"{p}_peg", q - w * 0.024 * s * k, q + w * 0.024 * s * k, 0.0035 * s, 0.006 * s, P["ebony"], seg=6, mid=1))
    sc = pb + u * 0.06 * s
    spiral = [sc + (math.cos(a) * w * 0 + math.cos(a) * n + math.sin(a) * u) * (0.016 * s * (1 - a / 12)) for a in [i * 0.5 for i in range(20)]]
    o.append(tube(f"{p}_scroll", spiral, 0.0065 * s, P["varnish"], seg=8))
    # bridge, tailpiece, strings, f-holes, chinrest
    br = O + u * L * 0.38 + n * top
    o.append(box(f"{p}_bridge", br + n * 0.012 * s, (0.05 * s, 0.003 * s, 0.024 * s), P["maple"],
                 R=_frame(w, u, n), bevel=0.002 * s))
    o.append(lathe(f"{p}_tailpiece", O + u * 0.02 * L + n * (top + 0.004 * s), O + u * L * 0.28 + n * (top + 0.008 * s),
                   [(0, 0.012 * s), (1, 0.02 * s)], P["ebony"], seg=10, sy=0.25, n=3, side=w))
    nut = O + u * (L + 0.11 * s) + n * 0.016 * s
    for k in range(4):
        off = (k - 1.5) * 0.0065 * s
        a = O + u * L * 0.27 + n * (top + 0.011 * s) + w * off * 1.4
        b = br + n * 0.024 * s + w * off * 1.6
        c = nut + w * off
        o.append(tube(f"{p}_string", [a, b, c], 0.0011 * math.sqrt(s), P["silver"], seg=4, caps=False))
    for k in (-1, 1):
        base = O + u * L * 0.38 + w * k * 0.035 * s + n * (top + 0.0008)
        pts = [base + u * (t - 0.5) * 0.07 * s + w * k * 0.006 * s * math.sin(t * math.pi * 2) for t in [i / 6 for i in range(7)]]
        o.append(tube(f"{p}_fhole", pts, 0.0022 * s, P["ebony"], seg=5))
    if endpin is None:
        o.append(sphere(f"{p}_chinrest", O + u * 0.04 * L - w * 0.035 * s + n * (top + 0.006), 0.03 * s, P["ebony"], scale=(1, 1, 0.35), seg=12, rings=6))
    else:
        o.append(tube(f"{p}_endpin", [O, V(endpin)], 0.006 * s, P["silver"], seg=6))
    return o, dict(O=O, u=u, w=w, n=n, L=L, top=top, bridge=br, nut=nut)


def _frame(x, y, z):
    from mathutils import Matrix
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def bow(p, P, frog, d, length, hair_side):
    frog, d, hs = V(frog), V(d).normalized(), V(hair_side).normalized()
    tip = frog + d * length
    o = []
    stick = [frog + d * length * t + hs * (-0.006 * math.sin(math.pi * t)) for t in [i / 10 for i in range(11)]]
    o.append(tube(f"{p}_bow_stick", stick, taper(11, 0.0055, 0.0035), P["varnish"], seg=6))
    o.append(tube(f"{p}_bow_hair", [frog + hs * 0.014, tip + hs * 0.006], 0.0028, P["bowhair"], seg=5))
    o.append(box(f"{p}_bow_frog", frog + hs * 0.01 + d * 0.01, (0.012, 0.03, 0.018), P["ebony"], R=_frame(d.cross(hs).normalized(), d, hs), bevel=0.003))
    o.append(sphere(f"{p}_bow_tip", tip + hs * 0.004, 0.006, P["bowhair"], seg=8, rings=5))
    return o


# ------------------------------------------------------------------ character
def head(p, P, H, r, style):
    h = Head(H, r)
    o = [sphere(f"{p}_head", H, r, P["skin"], scale=(1.0, 1.0, h.sz), seg=28, rings=18)]
    for k in (-1, 1):
        o.append(sphere(f"{p}_ear", H + V((k * r * 0.96, 0.01, -0.01)), 0.045, P["skin"], scale=(0.45, 0.75, 1.0), seg=10, rings=6))
    o.append(sphere(f"{p}_nose", h.at(0, -0.2, -0.004), 0.022, P["skin"], scale=(1.1, 0.9, 0.85), seg=10, rings=6))
    for k in (-1, 1):
        e = h.at(k * 0.36, -0.04, -0.012)
        o.append(sphere(f"{p}_eyes_v0", e, 0.042, P["eye"], scale=(0.78, 0.4, 1.06), seg=14, rings=8))
        o.append(sphere(f"{p}_eyes_hl", e + V((k * -0.01 + 0.006, -0.016, 0.018)), 0.011, P["white"], seg=8, rings=5))
        o.append(sphere(f"{p}_eyes_hl2", e + V((-0.008 * k, -0.017, -0.016)), 0.005, P["white"], seg=6, rings=4))
        bz = 0.2 if style["brow"] == "soft" else 0.22
        tilt = -0.03 if style["brow"] == "soft" else 0.02
        pts = [h.at(k * (0.24 + 0.2 * t), bz + 0.035 * math.sin(math.pi * t) + tilt * t, 0.006) for t in [i / 5 for i in range(6)]]
        o.append(tube(f"{p}_brows_v0", pts, taper(6, 0.008, 0.005), P["brow"], seg=6))
        o.append(sphere(f"{p}_cheek", h.at(k * 0.52, -0.3, -0.006), 0.04, P["cheek"], scale=(1.0, 0.25, 0.6), seg=10, rings=6))
        if style.get("lashes"):
            pts = [h.at(k * (0.24 + 0.26 * t), 0.13 + 0.05 * math.sin(math.pi * t * 0.9) + 0.03 * t, 0.004) for t in [i / 6 for i in range(7)]]
            o.append(tube(f"{p}_eyes_lash", pts, taper(7, 0.003, 0.0055), P["eye"], seg=5))
    m = P["lipstick"] if style.get("lipstick") else P["lip"]
    pts = [h.at(0.13 * t, -0.42 + 0.06 * t * t, 0.002) for t in [i / 4 - 1 for i in range(9)]]
    o.append(tube(f"{p}_mouth_v0", pts, taper(9, 0.007, 0.007), m, seg=6))
    # ---- hair
    hp = style["hair"]
    if hp == "swept":
        o.append(sphere(f"{p}_hair_v0", H + V((0, 0.03, 0.045)), r * 1.05, P["hair"], scale=(1.04, 1.0, 0.97), seg=24, rings=14))
        for i in range(6):
            x0 = -0.5 + i * 0.17
            a = h.at(x0 * 0.6, 0.98, 0.012, dy=0.05)
            b = h.at(x0 + 0.05, 0.72, 0.03)
            c = h.at(min(0.85, x0 + 0.33), 0.42 - 0.03 * i, 0.012)
            o.append(tube(f"{p}_hair_fringe", bezier(a, b, c, 7), taper(8, 0.045, 0.012), P["hair"], seg=8))
        for k in (-1, 1):
            o.append(tube(f"{p}_hair_side", [h.at(k * 0.9, 0.25, 0.006, dy=0.2), h.at(k * 0.93, -0.05, 0.003, dy=0.15)], [0.03, 0.016], P["hair"], seg=8))
    elif hp == "bun":
        o.append(sphere(f"{p}_hair_v0", H + V((0, 0.035, 0.04)), r * 1.05, P["hair"], scale=(1.05, 1.02, 0.98), seg=24, rings=14))
        o.append(sphere(f"{p}_hair_bun", H + V((0, 0.12, 0.17)), 0.085, P["hair"], seg=16, rings=10))
        o.append(tube(f"{p}_hair_bunring", [H + V((0.07 * math.cos(a), 0.1 + 0.03 * math.sin(a), 0.125 + 0.03 * math.sin(a))) for a in [i * math.pi / 6 for i in range(12)]], 0.02, P["hair"], seg=6, closed=True))
        # side-swept bangs
        for i in range(4):
            a = h.at(0.15 - i * 0.04, 0.97, 0.012, dy=-0.1)
            b = h.at(-0.15 - i * 0.12, 0.72 - i * 0.03, 0.03)
            c = h.at(-0.55 - i * 0.12, 0.34 - i * 0.05, 0.012)
            o.append(tube(f"{p}_hair_bang", bezier(a, b, c, 7), taper(8, 0.05, 0.012), P["hair"], seg=8))
        for k in (-1, 1):
            o.append(tube(f"{p}_hair_lock", bezier(h.at(k * 0.8, 0.35, 0.01), h.at(k * 0.9, -0.1, 0.03), h.at(k * 0.85, -0.45, 0.015), 6), taper(7, 0.022, 0.01), P["hair"], seg=7))
            o.append(sphere(f"{p}_earring", H + V((k * r * 0.98, -0.005, -0.075)), 0.011, P["gold"], seg=8, rings=5))
    if style.get("glasses"):
        for k in (-1, 1):
            e = h.at(k * 0.36, -0.04, 0.03)
            ring = [e + V((0.05 * math.cos(a), 0, 0.045 * math.sin(a))) for a in [i * math.pi / 9 for i in range(18)]]
            o.append(tube(f"{p}_extra_glass", ring, 0.0045, P["gold"], seg=5, closed=True))
            o.append(tube(f"{p}_extra_temple", [e + V((k * 0.05, 0.0, 0.01)), H + V((k * r * 1.0, 0.0, 0.0))], 0.004, P["gold"], seg=5))
        o.append(tube(f"{p}_extra_bridge", bezier(h.at(-0.13, 0.0, 0.03), h.at(0, 0.05, 0.03), h.at(0.13, 0.0, 0.03), 4), 0.004, P["gold"], seg=5))
    return o


def body(p, P, pose, build=1.0):
    o = []
    # torso / jacket
    o.append(lathe(f"{p}_torso", (0, 0.03, 0.5), (0, 0.03, 1.0),
                   [(0, 0), (0.01, 0.13), (0.08, 0.165), (0.3, 0.158), (0.55, 0.165), (0.78, 0.172), (0.9, 0.158), (0.97, 0.1), (1.0, 0)],
                   P["suit"], seg=22, sx=build, sy=0.74, n=2.3, side=(1, 0, 0)))
    o.append(sphere(f"{p}_pelvis", (0, 0.04, 0.56), 1, P["suit"], scale=(0.17 * build, 0.15, 0.09), seg=16, rings=8))
    for k in (-1, 1):
        o.append(sphere(f"{p}_shoulder", (k * 0.165 * build, 0.03, 0.905), 0.068, P["suit"], seg=14, rings=8))
    # shirt front, lapels, bow tie, collar, buttons
    o.append(sphere(f"{p}_shirtfront", (0, -0.096, 0.875), 1, P["shirt"], scale=(0.05, 0.02, 0.095), seg=14, rings=8))
    for k in (-1, 1):
        o.append(box(f"{p}_lapel", (k * 0.05, -0.104, 0.85), (0.03, 0.01, 0.17), P["satin"], rot=(math.radians(8), k * math.radians(-22), 0), bevel=0.004))
    o.append(lathe(f"{p}_collar", (0, 0.01, 0.95), (0, 0.01, 1.005), [(0, 0.07), (1, 0.06)], P["shirt"], seg=14, sy=0.85))
    for k in (-1, 1):
        o.append(sphere(f"{p}_bowtie", (k * 0.026, -0.068, 0.965), 1, P["satin"], scale=(0.026, 0.012, 0.017), rot=(0, k * 0.25, 0), seg=10, rings=6))
    o.append(sphere(f"{p}_bowtie_knot", (0, -0.075, 0.965), 0.011, P["satin"], seg=8, rings=5))
    for z in (0.62, 0.7):
        o.append(sphere(f"{p}_button", (0, -0.088 + (z - 0.62) * 0.02, z), 0.011, P["satin"], scale=(1, 0.5, 1), seg=8, rings=5))
    o.append(lathe(f"{p}_neck", (0, 0.01, 0.95), (0, 0.0, 1.08), [(0, 0.052), (1, 0.05)], P["skin"], seg=12))
    # legs
    for k in (-1, 1):
        hip = V((k * 0.095, 0.03, 0.56))
        knee = V(pose["knee"]) * 1
        knee.x *= k
        ank = V(pose["ankle"])
        ank.x *= k
        o.append(capsule(f"{p}_thigh", hip, knee, 0.088, 0.074, P["suit"], seg=14))
        o.append(capsule(f"{p}_shin", knee, ank, 0.07, 0.054, P["suit"], seg=14))
        o.append(lathe(f"{p}_sock", ank + V((0, 0, 0.0)), ank + V((0, 0, -0.035)), [(0, 0.05), (1, 0.045)], P["felt"], seg=10))
        toe = ank + V((k * 0.01, -0.13, -0.06))
        o.append(capsule(f"{p}_shoe", ank + V((0, 0.02, -0.06)), toe, 0.048, 0.044, P["shoe"], seg=12, sx=1.0, sy=0.68, side=(0, 0, 1)))
        o.append(box(f"{p}_sole", (ank + toe) / 2 + V((0, 0.0, -0.032)) + V((0, 0, 0)) - V((0, 0, 0.005)), (0.085, 0.2, 0.012), P["satin"], bevel=0.004))
    # arms
    for side, k in (("L", 1), ("R", -1)):
        S = V((k * 0.175 * build, 0.03, 0.9))
        E, Hd = V(pose["elbow" + side]), V(pose["hand" + side])
        o.append(capsule(f"{p}_upper{side}", S, E, 0.062, 0.054, P["suit"], seg=12))
        d = (Hd - E).normalized()
        W = Hd - d * 0.05
        o.append(capsule(f"{p}_fore{side}", E, W - d * 0.02, 0.054, 0.048, P["suit"], seg=12))
        o.append(lathe(f"{p}_cuff{side}", W - d * 0.032, W - d * 0.008, [(0, 0.044), (1, 0.041)], P["shirt"], seg=12))
        hand(f"{p}_hand{side}", P, W, d, V(pose.get("palm" + side, (0, 0, 1))), k, pose.get("grip" + side, 0.5), o)
    return o


def hand(name, P, W, d, palm, k, grip, out):
    """Mitten hand with separate thumb. d = forearm direction, palm = palm normal hint."""
    side = palm.cross(d).normalized()
    pn = d.cross(side).normalized()
    out.append(sphere(f"{name}_palm", W + d * 0.02, 1, P["skin"], scale=(0.036, 0.045, 0.024), seg=12, rings=8, rot=_frame(side, d, pn).to_euler()))
    curl = d * math.cos(grip) - pn * math.sin(grip)
    knuckle = W + d * 0.05
    out.append(capsule(f"{name}_fingers", knuckle, knuckle + curl * 0.035, 0.022, 0.018, P["skin"], seg=10, sx=1.5, sy=0.75, side=side))
    t0 = W + d * 0.012 + side * 0.026 * k - pn * 0.008
    out.append(capsule(f"{name}_thumb", t0, t0 + (d * 0.6 - pn * 0.5 + side * 0.15 * k).normalized() * 0.034, 0.012, 0.01, P["skin"], seg=8))


# ------------------------------------------------------------------ the two pilot players
def build_violin(P, x0):
    p = "violin"
    o = []
    sx = lambda v: V(v) + V((x0, 0, 0))
    # violin under the chin on the left shoulder, scroll forward-left, top tilted to the player's right
    inst, f = string_instrument(p, P, sx((0.065, -0.09, 1.035)), (0.56, -0.8, -0.06), (-0.4, 0.05, 0.92), s=1.0)
    o += inst
    contact = f["bridge"] - f["u"] * 0.018 + f["n"] * 0.022
    bd = (f["w"] * 1.0 + f["u"] * 0.15).normalized()
    frog = contact - bd * 0.17
    o += bow(p, P, frog, bd, 0.5, -f["n"])
    neckhand = f["O"] + f["u"] * 0.315 - f["n"] * 0.012
    pose = dict(knee=(0.12, -0.3, 0.53), ankle=(0.13, -0.33, 0.11),
                elbowL=sx((0.27, -0.16, 0.8)), handL=neckhand - f["u"] * 0.0 - V((0, 0, 0.03)), palmL=(-0.6, 0.3, 0.4), gripL=1.2,
                elbowR=sx((-0.29, -0.1, 0.83)), handR=frog + V((0.0, 0.0, -0.03)) - bd * 0.01, palmR=(0, 0.3, 1), gripR=1.3)
    o += body_at(p, P, pose, x0)
    o += head(p, P, sx((0.015, -0.005, 1.225)), 0.19, dict(hair="swept", brow="firm", glasses=True))
    o += chair(p, P, x0)
    o += music_stand(p, P, sx((-0.05, -0.82, 0)))
    return o


def body_at(p, P, pose, x0):
    """body() in local space, then shift everything that wasn't already world-placed."""
    loc = {}
    for k, v in pose.items():
        if k.startswith(("elbow", "hand")):
            loc[k] = V(v) - V((x0, 0, 0))
        else:
            loc[k] = v
    objs = body(p, P, loc, 1.0)
    for o in objs:
        for vtx in o.data.vertices:
            vtx.co.x += x0
    return objs


def build_cello(P, x0):
    p = "cello"
    o = []
    sx = lambda v: V(v) + V((x0, 0, 0))
    A = sx((0.0, -0.42, 0.15))
    S = sx((0.2, -0.2, 1.33))
    u = (S - A).normalized()
    inst, f = string_instrument(p, P, A, u, (0.0, -1.0, 0.18), s=2.25, depth=0.33, endpin=A - u * 0.03 + V((-0.01, -0.06, -0.15)))
    o += inst
    contact = f["bridge"] - f["u"] * 0.05 + f["n"] * 0.04
    bd = V((1, 0.05, -0.1)).normalized()
    frog = contact - bd * 0.3
    o += bow(p, P, frog, bd, 0.62, V((0, 0, -1)))
    neckhand = f["O"] + f["u"] * 0.72 - f["n"] * 0.005 + f["w"] * 0.0
    pose = dict(knee=(0.235, -0.31, 0.53), ankle=(0.25, -0.34, 0.11),
                elbowL=sx((0.36, -0.13, 0.95)), handL=neckhand, palmL=(-1, 0.2, 0.2), gripL=1.4,
                elbowR=sx((-0.33, -0.12, 0.6)), handR=frog + V((0, -0.005, 0.02)), palmR=(0, 0.2, 1), gripR=1.3)
    o += body_at(p, P, pose, x0)
    o += head(p, P, sx((-0.02, 0.0, 1.22)), 0.19, dict(hair="bun", brow="soft", lashes=True, lipstick=True))
    o += chair(p, P, x0)
    o += music_stand(p, P, sx((-0.42, -0.85, 0)))
    return o


def run():
    for c in list(bpy.data.collections):
        if c.name.startswith("pilot_mus"):
            for ob in list(c.all_objects):
                bpy.data.objects.remove(ob)
            bpy.data.collections.remove(c)
    col = bpy.data.collections.new("pilot_musicians")
    bpy.context.scene.collection.children.link(col)
    set_collection(col)
    MATS.clear()
    P = palette()
    v = build_violin(P, 10.0)
    c = build_cello(P, 11.4)
    return dict(violin=tri_count([o for o in v if "chair" not in o.name and "stand" not in o.name]),
                cello=tri_count([o for o in c if "chair" not in o.name and "stand" not in o.name]),
                objects=len(v) + len(c))


RESULT = run()
