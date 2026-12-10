"""Orchestra musicians + audience in the conductor's flat style (run inside Blender, musicians.blend).

    exec(open(".../github-upload/assets/build_flat_cast.py").read())

Needs flat_lib.py next to this file and the conductor avatar (collection gr_avatar, appended from
greenroom.blend). Rebuilds:
  * collection `musicians`: armatures violin / flute / horn / cello / harp / timpani with the same bone
    names as before, so the existing play_<kind> / idle_<kind> clips keep working. Meshes are joined per
    bone into <kind>_part_<bone>; face/hair variants stay separate as <kind>_<group>_v<n>.
  * collection `audience`: audience_row0..6 (seats kept from the old rows, new people), audience_wall untouched.
Materials skin / hair / suit are recoloured per player by the game.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(globals().get("__file__", "")) or "/Users/hongjaehyeong/Desktop/미디어스튜디오 기말/github-upload/assets"
exec(open(os.path.join(HERE, "flat_lib.py")).read())

V = Vector
MAESTRO_SEATED = V((1.3, .6, -.37))   # gr_avatar sits at (-1.3, -.6); seated bodies are .37 lower
MAESTRO_STAND = V((1.3, .6, 0))
SH_X, SH_Z = .2, .9                   # detached ball shoulders, like the conductor's (seated height)


def MAT():
    # style lock: the conductor's matte Principled values (roughness .6-.85, metal only on brass/silver)
    return dict(
        skin=mat('skin', '#f0c8a0', .85), hair=mat('hair', '#3b2617', .85), suit=mat('suit', '#16161c', .7),
        shirt=mat('shirt', '#f4f1ea', .85), shoe=mat('shoe', '#0b0b0d', .3), bow=mat('black', '#0b0b0d', .6),
        eye=mat('eye', '#26181a', .4), cheek=mat('cheek', '#f29a9a', .85), mouth=mat('mouth', '#8a3434', .7),
        glasses=mat('glasses', '#1e1b1a', .5),
        wood=mat('wood', '#8a4220', .6), darkwood=mat('darkwood', '#2e1d14', .7), board=mat('fingerboard', '#17110d', .6),
        brass=mat('brass', '#c9a24a', .5, .35), silver=mat('silver', '#c9ced6', .4, .5), copper=mat('copper', '#b8733a', .5, .3),
        drumhead=mat('drumhead', '#efe6d6', .85), string=mat('paper', '#efe8d6', .8), stand=mat('stand', '#151515', .6),
        mallet=mat('mallet', '#f2ead8', .85),
    )


# ================================================================ heads (shared by players and audience)
PILL = Pill()          # seated head: face from z .90 to 1.37, facing -Y
EYE_Z, EYE_X = 1.187, .058


def eyes(m, P, v, M):
    for s in (1, -1):
        x = s * EYE_X
        if v == 0:   # the conductor's dots
            P.dot(m, x, EYE_Z, .03, .036, M['eye'])
        elif v == 1:  # happy closed eyes (∩)
            P.line(m, arc(x, EYE_Z - .008, .042, .018, 7), .0058, M['eye'])
        elif v == 2:  # dots with a little lash flick
            P.dot(m, x, EYE_Z, .03, .036, M['eye'])
            P.line(m, [(x + s * .013, EYE_Z + .012), (x + s * .026, EYE_Z + .022)], .0045, M['eye'])
        elif v == 3:  # slightly bigger, rounder dots
            P.dot(m, x, EYE_Z - .002, .034, .038, M['eye'])


def brows(m, P, v, M):
    for s in (1, -1):
        if v == 0:   # thick, level (the conductor's weight, without the anger)
            P.line(m, [(s * .036, 1.243), (s * .066, 1.248), (s * .094, 1.242)], .0105, M['hair'])
        elif v == 1:  # friendly arch
            P.line(m, arc(s * .064, 1.238, .06, .014, 6), .0095, M['hair'])
        elif v == 2:  # kind: inner ends a little higher
            P.line(m, [(s * .036, 1.252), (s * .066, 1.246), (s * .092, 1.236)], .0085, M['hair'])


def mouth(m, P, v, M):
    if v == 0:    # small smile
        P.line(m, arc(0, 1.085, .05, -.014, 7), .0052, M['mouth'])
    elif v == 1:  # open smile
        P.dot(m, 0, 1.078, .04, .022, M['mouth'], depth=.01)
    # v2: no mouth (like the conductor, whose mouth hides under the mustache)


def cheeks(m, P, M, w=.056):
    for s in (1, -1):
        P.dot(m, s * .105, 1.128, w, .032, M['cheek'], off=.0)


def hair(m, v, H, rng=None):
    rng = rng or random.Random(v)
    cap = lambda: m.ell((0, .035, 1.255), (.172, .165, .15), H, 20, 12)
    if v == 0:   # 단발 bob with bangs
        cap()
        m.ell((0, .06, 1.15), (.172, .12, .2), H, 18, 10)
        for s in (1, -1):
            m.ell((s * .132, .0, 1.12), (.058, .12, .17), H, 12, 8)
        m.ell((0, -.065, 1.312), (.152, .09, .06), H, 16, 8)
    elif v == 1:  # 포마드 slicked back
        m.ell((0, .045, 1.27), (.168, .168, .135), H, 20, 12)
        m.ell((0, -.045, 1.355), (.13, .085, .055), H, 14, 8, R=Matrix.Rotation(-.25, 3, 'X'))
        for s in (1, -1):
            m.ell((s * .148, .03, 1.18), (.035, .095, .08), H, 10, 7)
    elif v == 2:  # 곱슬 perm curls
        m.ell((0, .045, 1.25), (.16, .155, .14), H, 16, 10)
        pts = []
        for i in range(34):
            a = 2 * math.pi * i / 34 * 2.618
            t = -.35 + 1.25 * ((i * .618) % 1)
            p = V((math.cos(a) * .17 * math.cos(t), .04 + math.sin(a) * .165 * math.cos(t), 1.24 + .15 * math.sin(t)))
            if p.y < -.05 and p.z < 1.34:
                continue
            if p.z < 1.06:
                continue
            pts.append(p)
        for p in pts:
            m.ball(p, .052, H, 10, 7)
    elif v == 3:  # bald on top, round side tufts
        for s in (1, -1):
            m.ell((s * .148, .045, 1.16), (.048, .09, .075), H, 12, 8)
        m.ell((0, .125, 1.15), (.12, .05, .075), H, 14, 8)
    elif v == 4:  # 올림머리 bun
        cap()
        m.ball((0, .085, 1.43), .072, H, 14, 9)
        m.torus((0, .07, 1.385), .05, .018, H, normal=(0, .5, 1), seg=14, tseg=6)
        m.ell((-.07, -.07, 1.31), (.11, .07, .05), H, 12, 8, R=Matrix.Rotation(.35, 3, 'Y'))
    elif v == 5:  # long straight hair
        cap()
        m.ell((0, .085, 1.05), (.18, .1, .3), H, 18, 10)
        for s in (1, -1):
            m.ell((s * .152, .0, 1.07), (.045, .1, .22), H, 12, 8)
        m.ell((.05, -.07, 1.32), (.13, .08, .055), H, 14, 8, R=Matrix.Rotation(-.3, 3, 'Y'))
    elif v == 6:  # short crop
        m.ell((0, .03, 1.265), (.166, .16, .13), H, 20, 12)
        for s in (1, -1):
            m.ell((s * .15, .02, 1.19), (.03, .09, .06), H, 10, 6)
    elif v == 7:  # ponytail
        cap()
        m.ball((0, .165, 1.27), .035, H, 10, 7)
        m.ell((0, .2, 1.13), (.05, .05, .14), H, 12, 8, R=Matrix.Rotation(.25, 3, 'X'))
        m.ell((.04, -.07, 1.315), (.13, .08, .055), H, 14, 8, R=Matrix.Rotation(-.25, 3, 'Y'))


def extra(m, P, v, M, maestro=None):
    if v == 0:   # round glasses: two tori + bridge (the doc's "안경 = 토러스 2개")
        for s in (1, -1):
            c = P.at(s * EYE_X, EYE_Z, .022)
            m.torus(c, .033, .0042, M['glasses'], normal=P.nrm(s * EYE_X, EYE_Z), seg=18, tseg=6)
            m.tube([P.at(s * .092, EYE_Z + .004, .02), P.at(s * .152, EYE_Z + .01, .0) + V((0, .06, 0))], .0035, M['glasses'], 5)
        m.tube([P.at(-.026, EYE_Z + .004, .024), P.at(0, EYE_Z + .012, .026), P.at(.026, EYE_Z + .004, .024)], .0038, M['glasses'], 5)
    elif v == 1 and maestro:  # the conductor's mustache, smaller
        src = maestro['maestro_mustache']
        m.copy(src, M['hair'], offset=MAESTRO_SEATED + V((0, -.008, .0)), scale=.78, pivot=V((-1.3, -.7225, 1.478)))


# ================================================================ bodies
def arm(m, S, E, H, sleeve, cuff, skin, r=1.0):
    """Detached ball shoulder + capsule arm + white cuff + ball hand (the conductor's arm)."""
    S, E, H = V(S), V(E), V(H)
    d = (H - E).normalized()
    W = H - d * .036
    m.ball(S, .05 * r, sleeve, 12, 8)
    m.cyl(S, E, .045 * r, .042 * r, sleeve, 10, caps=False)
    m.ball(E, .042 * r, sleeve, 10, 7)
    m.cyl(E, W, .042 * r, .038 * r, sleeve, 10, caps=False)
    if cuff is not None:
        m.ell(W, (.036 * r, .036 * r, .022 * r), cuff, 10, 6, R=look(d))
    m.ball(H, .0425 * r, skin, 12, 8)


def seated_legs(m, kx, cloth, shoe):
    m.ell((0, -.02, .53), (.15, .14, .075), cloth, 16, 8)
    for s in (1, -1):
        x = s * kx
        m.cyl((s * .075, -.02, .52), (x, -.3, .52), .066, .06, cloth, 12, caps=False)
        m.ball((x, -.3, .52), .062, cloth, 12, 8)
        m.cyl((x, -.3, .52), (x * 1.02, -.31, .09), .058, .052, cloth, 12, caps=False)
        m.ell((x * 1.02, -.35, .045), (.055, .1, .045), shoe, 14, 8)


def chair(m, M):
    m.box((0, .03, .44), (.46, .44, .06), M['darkwood'])
    m.box((0, .24, .72), (.44, .05, .46), M['darkwood'])
    for x in (-.19, .19):
        for y in (-.15, .22):
            m.cyl((x, y, 0), (x, y, .42), .02, .02, M['darkwood'], 8)


def music_stand(m, M, y=-.8):
    m.cyl((0, y, 0), (0, y, .74), .012, .012, M['stand'], 6)
    for k in range(3):
        a = k * 2 * math.pi / 3 + math.pi / 2
        m.cyl((0, y, .1), (math.cos(a) * .2, y + math.sin(a) * .2, .005), .006, .006, M['stand'], 5)
    R = Matrix.Rotation(-28 * D2R, 3, 'X')
    m.box((0, y + .02, .82), (.4, .014, .26), M['stand'], R=R)
    m.box((0, y + .012, .825), (.34, .004, .21), M['string'], R=R)


# ================================================================ instruments (low-poly: cylinders, ovals, prisms)
def violin_family(m, M, O, u, n, s=1.0):
    """Body tail at O, u toward the scroll, n = the top's normal. s=1 violin; ~2.2 cello."""
    u = V(u).normalized()
    n = (V(n) - u * V(n).dot(u)).normalized()
    w = u.cross(n)
    F = frame(w, u, n)
    at = lambda a, b=0.0, c=0.0: V(O) + u * a * s + n * c * s + w * b * s
    W = M['wood']
    m.ell(at(.085), (.085 * s, .095 * s, .032 * s), W, 16, 8, R=F)
    m.ell(at(.165), (.06 * s, .05 * s, .03 * s), W, 12, 6, R=F)
    m.ell(at(.235), (.072 * s, .075 * s, .031 * s), W, 16, 8, R=F)
    # f-hole hints, bridge, tailpiece, fingerboard, neck, scroll
    for k in (-1, 1):
        m.ell(at(.15, k * .03, .03), (.004 * s, .022 * s, .004 * s), M['board'], 6, 4, R=F)
    m.box(at(.13, 0, .042), (.045 * s, .004 * s, .02 * s), M['string'], R=frame(w, n, u))
    m.box(at(.05, 0, .034), (.026 * s, .07 * s, .008 * s), M['board'], R=F)
    m.box(at(.33, 0, .042), (.028 * s, .24 * s, .01 * s), M['board'], R=F)
    m.cyl(at(.3, 0, .022), at(.43, 0, .03), .014 * s, .012 * s, W, 8)
    m.box(at(.455, 0, .03), (.022 * s, .05 * s, .024 * s), W, R=F)
    m.ball(at(.49, 0, .034), .019 * s, W, 10, 7)
    for k in (-1, 1):
        m.cyl(at(.45, -.02, .03), at(.45, .02, .03), .004 * s, .004 * s, M['board'], 5)
    # strings: two thin lines suggest all four
    for k in (-1, 1):
        m.cyl(at(.07, k * .006, .036), at(.43, k * .004, .046), .0012 * s, .0012 * s, M['string'], 4, caps=False)
    return w, u, n


def bow(m, M, hand, d, length, up):
    d, up = V(d).normalized(), V(up).normalized()
    a = V(hand) + up * .012
    b = a + d * length
    m.cyl(a, b, .0055, .0035, M['wood'], 6)
    m.cyl(a + up * -.02 + d * .03, b + up * -.008, .003, .003, M['string'], 4)
    m.box(a + d * .02 - up * .01, (.014, .035, .02), M['board'], R=frame(d.cross(up).normalized(), d, up))


# ================================================================ the players
def pose_violin(M, G, kx=[.09]):
    O = V((.11, -.07, .97))
    w, u, n = violin_family(G['spine'], M, O, (.5, -.86, .06), (-.42, 0, .92))
    C = O + u * .14 + n * .05
    hR = C + w * .25 + n * .01
    bow(G['foreR'], M, hR, -w, .5, n)
    music_stand(G['root'], M)
    return dict(L=((SH_X, 0, SH_Z), (.3, -.2, .76), O + u * .4 - n * .025), R=((-SH_X, 0, SH_Z), (-.31, -.14, .78), hR))


def pose_cello(M, G):
    A = V((0, -.42, .04))
    S = V((.1, -.25, 1.3))
    u = (S - A).normalized()
    m = G['root']
    m.cyl(A, A + u * .14, .008, .008, M['silver'], 6)
    w, u, n = violin_family(m, M, A + u * .12, u, (0, -1, .15), s=2.15)
    O = A + u * .12
    C = O + u * .27 + n * .1 + w * 0
    hR = C - w * .24 + n * .03
    bow(G['foreR'], M, hR, w, .62, n)
    hL = O + u * .78 * 1.0 + w * .04 + n * .03
    return dict(L=((SH_X, 0, SH_Z), (.34, -.2, .86), hL), R=((-SH_X, 0, SH_Z), (-.36, -.2, .64), hR), kx=.17)


def pose_flute(M, G):
    m = G['head']
    a, b = V((.11, -.19, 1.0)), V((-.52, -.27, .955))
    m.cyl(a, b, .0135, .0135, M['silver'], 10, caps=True)
    m.ball(a, .015, M['silver'], 8, 6)
    d = (b - a).normalized()
    for t in (.3, .38, .46, .58, .66, .74):
        m.ell(a + (b - a) * t + V((0, 0, .012)), (.009, .009, .004), M['silver'], 8, 5)
    m.ell(a + (b - a) * .14 + V((0, 0, .013)), (.012, .008, .004), M['board'], 8, 5)
    music_stand(G['root'], M)
    hL = a + (b - a) * .3 + V((0, -.012, -.03))
    hR = a + (b - a) * .64 + V((0, -.012, -.03))
    return dict(L=((SH_X, 0, SH_Z), (.13, -.27, .78), hL), R=((-SH_X, 0, SH_Z), (-.38, -.1, .8), hR))


def pose_horn(M, G):
    m = G['spine']
    B = M['brass']
    c = V((-.15, -.27, .79))
    nrm = V((-.45, -.89, .05))
    m.torus(c, .13, .02, B, normal=nrm, seg=28, tseg=8)
    m.torus(c, .085, .014, B, normal=nrm, seg=24, tseg=6)
    m.torus(c + V((0, 0, -.02)), .05, .012, B, normal=nrm, seg=20, tseg=6)
    # lead pipe to the lips, valves, bell
    m.tube(bez(c + V((.05, -.02, .12)), V((.05, -.25, 1.02)), V((0, -.18, 1.0)), 8), .009, B, 6)
    m.ball(V((0, -.175, 1.0)), .013, B, 8, 6)
    for k in range(3):
        m.cyl(c + V((.03 + k * .03, -.04, -.06)), c + V((.03 + k * .03, -.04, .04)), .012, .012, B, 8)
    bell0 = c + V((-.08, .07, -.08))
    bell1 = V((-.34, -.02, .64))
    m.cyl(bell0, bell1, .03, .115, B, 18, caps=False)
    m.torus(bell1, .115, .01, B, normal=bell1 - bell0, seg=24, tseg=6)
    music_stand(G['root'], M)
    return dict(L=((SH_X, 0, SH_Z), (.16, -.26, .72), c + V((.07, -.07, .02))), R=((-SH_X, 0, SH_Z), (-.38, -.05, .72), bell1 + V((.03, .0, .04))))


def pose_harp(M, G):
    m = G['root']
    B, Wd = M['brass'], M['wood']
    X = .24
    base, top = V((X, -.66, .1)), V((X, -.2, 1.36))
    m.box(V((X, -.66, .05)), (.2, .26, .1), B)
    m.cyl(base, top, .085, .04, Wd, 12)                       # soundbox, leaning on the shoulder
    col0, col1 = V((X, -.86, .08)), V((X, -.86, 1.62))
    m.cyl(col0, col1, .03, .03, B, 10)                         # pillar
    m.ball(col1 + V((0, 0, .03)), .05, B, 10, 7)
    neck = bez(col1, V((X, -.55, 1.38)), top + V((0, 0, .07)), 12)
    m.tube(neck, .028, B, 8)
    # strings between the neck curve and the soundbox
    for q in neck[2:-1]:
        f = (q.y - base.y) / (top.y - base.y)
        if not 0.02 < f < 1:
            continue
        z0 = base.z + (top.z - base.z) * f + .03
        m.cyl(V((X, q.y, z0)), V((X, q.y, q.z - .02)), .003, .003, M['string'], 4, caps=False)
    return dict(L=((SH_X, 0, SH_Z), (.36, -.22, .8), V((X + .04, -.48, .96))), R=((-SH_X, 0, SH_Z), (-.06, -.3, .74), V((X - .045, -.42, .86))))


def pose_timpani(M, G):
    m = G['root']
    for x in (-.45, .45):
        c = V((x, -.6, 0))
        m.ell(c + V((0, 0, .5)), (.3, .3, .26), M['copper'], 20, 10)
        m.cyl(c + V((0, 0, .5)), c + V((0, 0, .72)), .3, .31, M['copper'], 20, caps=False)
        m.cyl(c + V((0, 0, .72)), c + V((0, 0, .735)), .315, .315, M['drumhead'], 20)
        m.torus(c + V((0, 0, .725)), .315, .014, M['brass'], seg=28, tseg=6)
        for k in range(3):
            a = k * 2 * math.pi / 3 + .4
            m.cyl(c + V((math.cos(a) * .22, math.sin(a) * .22, .32)), c + V((math.cos(a) * .3, math.sin(a) * .3, 0)), .014, .014, M['stand'], 6)
    hL, hR = V((.3, -.4, 1.02)), V((-.3, -.4, 1.02))
    for h, s, g in ((hL, 1, 'foreL'), (hR, -1, 'foreR')):
        tip = V((s * .42, -.66, .82))
        G[g].cyl(h, tip, .007, .007, M['darkwood'], 6)
        G[g].ball(tip, .038, M['mallet'], 10, 7)
    z = .37
    return dict(L=((SH_X, 0, SH_Z + z), (.34, -.15, 1.08), hL), R=((-SH_X, 0, SH_Z + z), (-.34, -.15, 1.08), hR), standing=True)


POSES = dict(violin=pose_violin, flute=pose_flute, horn=pose_horn, cello=pose_cello, harp=pose_harp, timpani=pose_timpani)
VARIANTS = dict(eyes=4, brows=3, mouth=3, hair=8, extra=8)


def make_armature(kind, c, bones):
    ad = bpy.data.armatures.new(kind + '_rig')
    arm = bpy.data.objects.new(kind, ad)
    c.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in bones:
        b = ad.edit_bones.new(kind + '_' + n)
        b.head, b.tail = h, t
        if p:
            b.parent = ad.edit_bones[kind + '_' + p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def to_bone(o, arm, bone):
    mw = o.matrix_world.copy()
    o.parent = arm
    o.parent_type = 'BONE'
    o.parent_bone = bone
    o.matrix_world = mw


def build_player(kind, c, M, maestro, tracks):
    G = {k: Mesh(.85) for k in ('root', 'spine', 'head', 'upperL', 'foreL', 'upperR', 'foreR')}
    info = POSES[kind](M, G)
    standing = info.get('standing', False)
    dz = .37 if standing else 0.0
    off = MAESTRO_STAND if standing else MAESTRO_SEATED
    # lower body
    if standing:
        for n in ('maestro_hips', 'maestro_thigh', 'maestro_thigh.001', 'maestro_shin', 'maestro_shin.001'):
            G['root'].copy(maestro[n], M['suit'], offset=off)
        for n in ('maestro_shoe', 'maestro_shoe.001'):
            G['root'].copy(maestro[n], M['shoe'], offset=off)
    else:
        chair(G['root'], M)
        seated_legs(G['root'], info.get('kx', .09), M['suit'], M['shoe'])
    # the conductor's torso, V shirt front and bow tie (black for the players)
    for n, mm in (('maestro_torso', 'suit'), ('maestro_chest', 'suit'), ('maestro_shirtfront', 'shirt'), ('maestro_bowtie', 'bow')):
        G['spine'].copy(maestro[n], M[mm], offset=off)
    # face: the conductor's pill + cheeks, no nose, no ears
    G['head'].copy(maestro['maestro_face'], M['skin'], offset=off)
    cheeks(G['head'], Pill(c=(0, 0, dz)), M)
    # arms
    for s in ('L', 'R'):
        S, E, H = info[s]
        G['upper' + s].ball(V(S), .05, M['suit'], 12, 8)
        G['upper' + s].cyl(V(S), V(E), .045, .042, M['suit'], 10, caps=False)
        G['upper' + s].ball(V(E), .042, M['suit'], 10, 7)
        d = (V(H) - V(E)).normalized()
        W = V(H) - d * .036
        G['fore' + s].cyl(V(E), W, .042, .038, M['suit'], 10, caps=False)
        G['fore' + s].ell(W, (.036, .036, .022), M['shirt'], 10, 6, R=look(d))
        G['fore' + s].ball(V(H), .0425, M['skin'], 12, 8)
    bones = [('root', (0, 0, 0), (0, 0, .4), None), ('spine', (0, 0, .55 + dz), (0, 0, .92 + dz), 'root'),
             ('head', (0, 0, .92 + dz), (0, 0, 1.37 + dz), 'spine')]
    for s in ('L', 'R'):
        S, E, H = info[s]
        bones += [('upper' + s, tuple(S), tuple(E), 'spine'), ('fore' + s, tuple(E), tuple(H), 'upper' + s)]
    armo = make_armature(kind, c, bones)
    for b, m in G.items():
        if m.empty():
            continue
        o = m.obj(f'{kind}_part_{b}', c)
        to_bone(o, armo, f'{kind}_{b}')
    # head variants (each a separate object, picked per player by the game)
    P = Pill(c=(0, 0, dz))
    lift = Matrix.Translation((0, 0, dz))
    for g, n in VARIANTS.items():
        for v in range(n):
            m = Mesh(.85)
            m.push(lift)
            if g == 'eyes':
                eyes(m, Pill(), v, M)
            elif g == 'brows':
                brows(m, Pill(), v, M)
            elif g == 'mouth':
                mouth(m, Pill(), v, M)
            elif g == 'hair':
                hair(m, v, M['hair'])
            elif g == 'extra':
                extra(m, Pill(), v, M, maestro)
            name = f'{kind}_{g}_v{v}'
            if m.empty():
                o = bpy.data.objects.new(name, None)
                o.empty_display_size = .01
                c.objects.link(o)
            else:
                o = m.obj(name, c)
            to_bone(o, armo, f'{kind}_head')
    # keep the old clips (same bone names)
    ad = armo.animation_data_create()
    for name in tracks.get(kind) or [f'idle_{kind}', f'play_{kind}']:
        act = bpy.data.actions.get(name)
        if not act:
            continue
        tr = ad.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        tr.mute = True
    return armo


def build_musicians(maestro):
    c = coll('musicians')
    tracks = {}
    for k in POSES:
        old = bpy.data.objects.get(k)
        if old and old.animation_data:
            tracks[k] = [t.name for t in old.animation_data.nla_tracks]
            for t in old.animation_data.nla_tracks:
                for s in t.strips:
                    if s.action:
                        s.action.use_fake_user = True
    for o in list(c.all_objects):
        bpy.data.objects.remove(o)
    M = MAT()
    for i, k in enumerate(POSES):
        build_player(k, c, M, maestro, tracks)
    return tracks


# ================================================================ audience
AUD_SKIN = ['#f5dcc0', '#f0c8a0', '#e3b088', '#c98f62', '#9c6a45', '#6b4428']
AUD_HAIR = ['#1f1712', '#3b2617', '#5a3a22', '#8a5a32', '#c9a05a', '#9a9590', '#d8d3cc', '#7a2e1a']
# muted earth tones, lower saturation than the stage (doc: beige, navy, brown, burgundy …)
AUD_TOP = ['#c8b48f', '#2f3d5c', '#6b4a33', '#6e2a35', '#5c5a3a', '#6d6a66', '#a8794e', '#33493c', '#57708a', '#d9cdb4', '#8a6a7a', '#3a3a44']
AUD_PANTS = ['#2a2a33', '#3d3328', '#4a4a52']
HATS = ['#3a2c24', '#6e2a35', '#2f3d5c', '#c8b48f']


def AMAT():
    A = dict(eye=mat('eye', '#26181a', .4), cheek=mat('cheek', '#f29a9a', .85), mouth=mat('mouth', '#8a3434', .7),
             shirt=mat('shirt', '#f4f1ea', .85), shoe=mat('shoe', '#0b0b0d', .3), glasses=mat('glasses', '#1e1b1a', .5),
             pearl=mat('aud_pearl', '#f2eee4', .5))
    A['skin'] = [mat(f'aud_skin{i}', h, .85) for i, h in enumerate(AUD_SKIN)]
    A['hair'] = [mat(f'aud_hair{i}', h, .85) for i, h in enumerate(AUD_HAIR)]
    A['top'] = [mat(f'aud_top{i}', h, .85) for i, h in enumerate(AUD_TOP)]
    A['pants'] = [mat(f'aud_pants{i}', h, .85) for i, h in enumerate(AUD_PANTS)]
    A['hat'] = [mat(f'aud_hat{i}', h, .8) for i, h in enumerate(HATS)]
    return A


def hat(m, kind, H):
    if kind == 'beret':
        m.ell((.02, .02, 1.37), (.17, .16, .045), H, 18, 8, R=Matrix.Rotation(-.15, 3, 'Y'))
        m.ball((.02, .02, 1.42), .014, H, 6, 4)
    elif kind == 'fedora':
        m.cyl((0, .02, 1.3), (0, .02, 1.4), .235, .235, H, 20)
        m.cyl((0, .02, 1.33), (0, .02, 1.46), .15, .135, H, 16)
        m.ell((0, .02, 1.46), (.135, .125, .03), H, 14, 6)
    elif kind == 'cloche':
        m.ell((0, .03, 1.28), (.182, .176, .155), H, 18, 10)
        m.torus((0, .03, 1.23), .175, .016, H, normal=(0, .12, 1), seg=20, tseg=6)


def person(m, A, rng, pose, kid=False, front=False):
    """One seated audience member in the players' seated frame (facing -Y, seat top .47)."""
    skin = rng.choice(A['skin'])
    hairm = rng.choice(A['hair'][:6] if kid else A['hair'])
    top = rng.choice(A['top'])
    pants = rng.choice(A['pants'])
    style = rng.choice(['sweater', 'jacket', 'jacket', 'dress', 'cardigan'])
    fem = style in ('dress', 'cardigan') or rng.random() < .3
    # legs / lap
    # legs: only the front row shows its shins and shoes; behind, the seat in front hides them
    legc = top if style == 'dress' else pants
    m.ell((0, -.02, .53), (.15, .14, .075), legc, 12, 6)
    for s_ in (1, -1):
        m.capsule((s_ * .075, -.02, .52), (s_ * .085, -.3, .52), .066, .06, legc, 10)
        if front:
            m.cyl((s_ * .085, -.3, .52), (s_ * .087, -.31, .09), .058, .052, legc, 10, caps=False)
            m.ell((s_ * .087, -.35, .045), (.055, .1, .045), A['shoe'], 10, 6)
    if style == 'dress':
        m.ell((0, -.16, .5), (.17, .22, .07), top, 16, 8)
    # torso: the conductor's silhouette, in everyday clothes
    m.cyl((0, 0, .5), (0, 0, .9), .155, .12, top, 16, caps=False)
    m.ell((0, 0, .9), (.1225, .1, .05), top, 16, 8)
    m.ell((0, 0, .56), (.155, .15, .06), top, 16, 6)
    if style == 'jacket':
        m.poly([(-.07, -.153, .94), (.07, -.153, .94), (0, -.153, .7)], A['shirt'], .006, normal=(0, -1, 0))
        if rng.random() < .5:
            m.ell((0, -.165, .9), (.03, .012, .017), rng.choice(A['top']), 8, 5)
    elif style == 'sweater':
        m.torus((0, -.0, .925), .07, .016, top, normal=(0, -.25, 1), seg=16, tseg=6)
    elif style == 'cardigan':
        m.poly([(-.06, -.153, .94), (.06, -.153, .94), (0, -.153, .76)], A['shirt'], .006, normal=(0, -1, 0))
        for i in range(5):
            a = math.pi * (.15 + .7 * i / 4)
            m.ball((math.cos(a) * .075, -.12 - .02 * math.sin(a), .93 - math.sin(a) * .06), .011, A['pearl'], 6, 4)
    m.cyl((0, 0, .9), (0, 0, .98), .045, .045, skin, 8, caps=False)
    # arms: clapping, lap or cheering
    if pose == 'clap':
        hL, hR = V((.02, -.27, .86)), V((-.02, -.27, .86))
        eL, eR = V((.27, -.12, .72)), V((-.27, -.12, .72))
    elif pose == 'cheer':
        hL, hR = V((.3, -.08, 1.36)), V((-.3, -.08, 1.36))
        eL, eR = V((.32, -.04, 1.08)), V((-.32, -.04, 1.08))
    else:
        hL, hR = V((.1, -.3, .6)), V((-.1, -.3, .6))
        eL, eR = V((.25, -.1, .64)), V((-.25, -.1, .64))
    cuff = A['shirt'] if style == 'jacket' else None
    arm(m, (SH_X, 0, SH_Z), eL, hL, top, cuff, skin)
    arm(m, (-SH_X, 0, SH_Z), eR, hR, top, cuff, skin)
    # head (tilted a little; the doc's "고개 각도만 미세하게 랜덤")
    piv = V((0, 0, .95))
    R = (Matrix.Rotation(rng.uniform(-.18, .18), 4, 'Z') @ Matrix.Rotation(rng.uniform(-.08, .1), 4, 'Y')
         @ Matrix.Rotation(rng.uniform(-.06, .12), 4, 'X'))
    m.push(Matrix.Translation(piv) @ R @ Matrix.Translation(-piv))
    P = Pill()
    m.cyl((0, 0, 1.055), (0, 0, 1.215), .155, .155, skin, 16, caps=False, sx=1.0)
    m.ell((0, 0, 1.215), (.155, .152, .155), skin, 16, 8)
    m.ell((0, 0, 1.055), (.155, .152, .155), skin, 16, 8)
    eyes(m, P, rng.choice([0, 0, 1, 1, 3] + ([2] if fem else [])), {'eye': A['eye']})
    brows(m, P, rng.choice([0, 1, 2]), {'hair': hairm})
    mouth(m, P, rng.choice([0, 0, 1]), {'mouth': A['mouth']})
    cheeks(m, P, {'cheek': A['cheek']})
    r = rng.random()
    if r < .14 and not kid:
        hair(m, 3, hairm)
        if rng.random() < .5:
            hat(m, rng.choice(['fedora', 'beret']), rng.choice(A['hat']))
    else:
        opts = [0, 2, 4, 5, 7, 2] if fem else [1, 6, 2, 6, 1]
        hv = rng.choice(opts)
        hair(m, hv, hairm)
        if rng.random() < .12:
            hat(m, rng.choice(['beret', 'cloche'] if fem else ['fedora', 'beret']), rng.choice(A['hat']))
    if rng.random() < .22:
        extra(m, P, 0, {'glasses': A['glasses']})
    if fem and rng.random() < .35:
        for s in (1, -1):
            m.ball((s * .158, -.01, 1.1), .012, A['pearl'], 6, 4)
    m.pop()


def build_audience():
    c = coll('audience')
    A = AMAT()
    rng = random.Random(1201)
    out = []
    for r in range(7):
        old = bpy.data.objects.get(f'audience_row{r}')
        loc = old.location.copy() if old else V((0, -(3.4 + 1.15 * r), .32 * r - .16))
        # keep the seats: copy the old row with only riser / velvet faces
        m = Mesh(lod=.62)
        if old:
            base = lambda mm: mm.name.split('.')[0]
            keep = {i: bpy.data.materials.get(base(mm)) or mm for i, mm in enumerate(old.data.materials)
                    if mm and base(mm) in ('riser', 'velvet', 'velvetback')}
            tmp = bmesh.new()
            tmp.from_mesh(old.data)
            bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f.material_index not in keep], context='FACES')
            m.merge(tmp, keep)
        # people: almost every seat taken
        x = -7.2
        while x <= 7.21:
            if abs(x) >= .7 and rng.random() < .93:
                kid = rng.random() < .1
                pose = rng.choices(['clap', 'lap', 'cheer'], [.5, .42, .08])[0]
                s = (.8 if kid else rng.uniform(.94, 1.04))
                T = (Matrix.Translation((x + rng.uniform(-.02, .02), rng.uniform(-.02, .03), .66 - .47 * s))
                     @ Matrix.Rotation(math.pi + rng.uniform(-.12, .12), 4, 'Z') @ Matrix.Diagonal((s, s, s, 1)))
                m.push(T)
                person(m, A, rng, pose, kid, front=(r == 0))
                m.pop()
            x += .78
        if old:
            bpy.data.objects.remove(old)
        o = m.obj(f'audience_row{r}', c)
        o.location = loc
        # the mesh was built in world-ish coordinates of the row: seats are already local, people too (row-local)
        out.append(o)
    return out


def run(parts=('musicians', 'audience')):
    maestro = {o.name: o for o in bpy.data.collections['gr_avatar'].all_objects}
    out = {}
    if 'musicians' in parts:
        out['tracks'] = build_musicians(maestro)
    if 'audience' in parts:
        out['rows'] = len(build_audience())
    return out


RESULT = run(globals().get('ONLY', ('musicians', 'audience')))
