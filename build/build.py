#!/usr/bin/env python3
"""Builds every panel in ../assets from content.json and your live contribution graph.

  python build/build.py            use the saved contribution data
  python build/build.py --fetch    refresh it first (needs GITHUB_TOKEN)
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request

from kit import HERE, Panel, length, n, points, route, width, wrap, STYLES

C = json.load(open(os.path.join(HERE, "content.json"), encoding="utf8"))
ART = json.load(open(os.path.join(HERE, "portrait.json"), encoding="utf8"))
DATA = os.path.join(HERE, "contributions.json")
OUT = os.path.join(HERE, "..", "assets")
W, M = 846, 400  # desktop width matches GitHub's README column, so text renders 1:1


# ---------------------------------------------------------------- hero
def hero(m):
    w, h = (M, 700) if m else (W, 392)
    k, px, py, base = (.68, 9, 330, 666) if m else (.625, 494, 47, 356)
    P = Panel(w, h, 12, C["name"], f"{C['name']}. {', '.join(C['roles'])}. {C['summary']}")

    def place(sub):
        return [(px + x * k, py + y * k) for x, y in points(sub)[0]]

    def poly(pts):
        return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)

    b = [place(s) for s in ART["body"]]
    outline = b[10][::-1] + b[1][::-1] + place(ART["hair"]) + b[0] + b[13]
    outline[0], outline[-1] = (outline[0][0], base), (outline[-1][0], base)
    circuit = [(0, base)] + outline + [(w, base)]
    d = poly(circuit)
    L = length(d)

    # rings that spread from behind the head
    cx, cy = px + 275 * k, py + 170 * k
    ring = P.frames([(0, "opacity:0;transform:scale(.35)"), (1.2, "opacity:.9;transform:scale(.55)"),
                     (6, "opacity:0;transform:scale(1.5)"), (12, "opacity:0;transform:scale(1.5)")])
    P.defs.append(f'<clipPath id="c"><rect width="{w}" height="{base}" rx="8"/></clipPath>')
    rings = "".join(f'<g class="{ring}" style="transform-origin:{n(cx)}px {n(cy)}px;animation-delay:{-i * 2}s" opacity="0">'
                    f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{190 if m else 200}" class="s-blue" stroke-opacity=".6" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="0 9"/></g>' for i in range(6))
    P.add(f'<g clip-path="url(#c)">{rings}</g>')
    P.add(f'<path d="{poly(outline)}Z" class="f-panel"/>')

    dots = 'stroke-linecap="round" stroke-dasharray="0 4.3"'
    inner = "".join(poly(p) for i, p in enumerate(b) if i not in (0, 1, 10, 13, 16, 17))
    face = "".join(poly(place(s)) for s in ART["face"]) + poly(b[16]) + poly(b[17])
    P.wire(inner, "deep", 2.7, dots)
    P.wire(face, "text", 2.6, dots)
    P.defs.append(f'<path id="cir" d="{d}"/>')
    P.add(f'<use href="#cir" class="s-blue" stroke-width="3" {dots}/>')

    # three signals run the whole circuit, lighting the dots they pass
    for i, (a, dur, tail) in enumerate([(0, 6.5, 210), (4, 6.5, 120), (7.6, 4.4, 160)]):
        c = P.frames([(0, f"stroke-dashoffset:{tail}"), (a, f"stroke-dashoffset:{tail}"),
                      (min(a + dur, 12), f"stroke-dashoffset:{n(-L)}"), (12, f"stroke-dashoffset:{n(-L)}")])
        P.defs.append(f'<mask id="m{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
                      f'<use href="#cir" class="{c}" fill="none" stroke="#fff" stroke-width="16" stroke-dasharray="{tail} {n(L * 2)}" stroke-dashoffset="{tail}"/></mask>')
        P.add(f'<g mask="url(#m{i})"><use href="#cir" class="s-amber" stroke-width="4.3" {dots}/></g>')

    # words
    x, y = (24, 64) if m else (40, 86)
    P.text(x, y, C["name"], "name_m" if m else "name", rise=.1)
    y += 36 if m else 42
    slot = 12 / len(C["roles"])
    P.defs.append(f'<clipPath id="r"><rect x="{x - 4}" y="{y - 24}" width="380" height="34"/></clipPath>')
    rolls = []
    for i, r in enumerate(C["roles"]):
        g = P.text(x, y, r, "role", "blue", emit=False)
        a, z = i * slot, (i + 1) * slot
        up, down = "opacity:0;transform:translateY(26px)", "opacity:0;transform:translateY(-26px)"
        on = "opacity:1;transform:translateY(0)"
        ease = "animation-timing-function:cubic-bezier(.3,.8,.3,1)"
        st = ([(0, on), (z - .45, f"{on};{ease}"), (z, down), (z + .01, up), (12 - .45, f"{up};{ease}"), (12, on)] if i == 0 else
              [(0, up), (a - .45, f"{up};{ease}"), (a, on), (z - .45, f"{on};{ease}"), (z, down)] + ([(12, down)] if z < 12 else []))
        rolls.append(f'<g class="{P.frames(st)}" opacity="{1 if i == 0 else 0}">{g}</g>')
    P.add(f'<g clip-path="url(#r)">{"".join(rolls)}</g>')
    y = P.para(x, y + (38 if m else 42), C["summary"], "lead", maxw=352 if m else 440)
    y += 8 if m else 14
    for lab, val in C["facts"]:
        P.text(x, y, lab, "small", "muted")
        vx = x + (72 if m else 78)
        if lab == "Status":
            P.add(f'<circle cx="{vx + 5}" cy="{n(y - 5)}" r="4.5" class="f-green"/>')
            ping = P.frames([(0, "opacity:.8;transform:scale(1)"), (1.5, "opacity:0;transform:scale(3.2)"), (12, "opacity:0;transform:scale(3.2)")])
            for q in range(4):
                P.add(f'<circle cx="{vx + 5}" cy="{n(y - 5)}" r="4.5" class="s-green {ping}" opacity="0" stroke-width="1.2" style="transform-origin:{vx + 5}px {n(y - 5)}px;animation-delay:{q * 3 - 12}s"/>')
            vx += 21
        for line in wrap(val, "smallb", (w - vx - 20) if m else 384):
            P.text(vx, y, line, "smallb")
            y += 20
        y += 5
    return P


# ---------------------------------------------------------------- experience
def month(s):
    y, mo = s.split("-")
    return int(y) * 12 + int(mo) - 1


def experience(m, today):
    E, rows = C["experience"], C["timeline"]
    w, h = (M, 648) if m else (W, 442)
    T = 7
    P = Panel(w, h, T, "Experience and education", f"{E['title']}, {E['when']}. {E['body']} " +
              " ".join(f"{r['label']}, {r['from']} to {r['to'] or 'present'}." for r in rows))
    x = 24 if m else 40
    P.text(x, 56, E["title"], "h_m" if m else "h")
    P.text(x, 82, E["when"], "small", "muted")
    y = P.para(x, 116, E["body"], maxw=350 if m else 352)

    # latency: both bars grow at the same speed, so the shorter one lands first
    bx, bw, by = (24, 352, y + 22) if m else (450, 356, 62)
    cut = E["latency_cut_percent"]
    P.text(bx, by, "Average API latency", "smallb")
    for i, (lab, share, col) in enumerate([("Before", 1, "deep"), ("After", 1 - cut / 100, "blue")]):
        yy, ww = by + 18 + i * 44, bw * share
        t1 = .3 + 3 * share
        P.add(f'<rect x="{bx}" y="{n(yy)}" width="{bw}" height="32" rx="5" class="f-node"/>')
        c = P.frames([(0, "transform:scaleX(0)"), (.3, "transform:scaleX(0)"), (t1, "transform:scaleX(1)"), (T, "transform:scaleX(1)")])
        P.add(f'<rect x="{bx}" y="{n(yy)}" width="{n(ww)}" height="32" rx="5" class="f-{col} {c}" style="transform-origin:{bx}px 0"/>')
        P.text(bx + 12, yy + 21, lab, "smallb", "text" if i == 0 else "panel")
        edge = P.frames([(0, "opacity:0;transform:translateX(0)"), (.3, "opacity:1;transform:translateX(0)"), (t1, f"opacity:1;transform:translateX({n(ww)}px)"),
                         (t1 + .3, f"opacity:0;transform:translateX({n(ww)}px)"), (T, f"opacity:0;transform:translateX({n(ww)}px)")])
        P.add(f'<rect x="{bx - 2}" y="{n(yy - 3)}" width="4" height="38" rx="2" class="f-amber {edge}" opacity="0"/>')
    ax, ay = bx + bw * (1 - cut / 100), by + 62
    late = P.frames([(0, "opacity:0"), (3.3, "opacity:0"), (3.7, "opacity:1"), (T - .3, "opacity:1"), (T, "opacity:0")])
    P.add(f'<g class="{late}">' + P.text((ax + bx + bw) / 2, ay + 21, f"{cut}% less", "smallb", "green", "middle", emit=False) + "</g>")

    # time axis, to scale
    lo, hi = min(month(r["from"]) for r in rows), max(month(r["to"]) for r in rows if r["to"])
    now = today.year * 12 + today.month - 1 + (.25 if today.day < 16 else .75)
    aw, ty = w - 2 * x, (by + 182 if m else 254)
    X = lambda mo: x + (mo - lo) / (hi - lo) * aw
    step = 60 if m else 44
    bottom = ty + step * len(rows) + (0 if m else 2)
    P.wire(f"M{x} {n(ty - 48)}H{w - x}", "line", 1)
    for yr in range(lo // 12 + 1, hi // 12 + 1):
        gx = X(yr * 12)
        P.wire(f"M{n(gx)} {n(ty - 10)}V{n(bottom)}", "grid", 1)
        P.text(gx, bottom + 20, str(yr), "tiny", "muted", "middle")
    for i, r in enumerate(rows):
        yy, a, z = ty + i * step, month(r["from"]), month(r["to"]) + (0 if month(r["to"] or "0-1") == hi else 1) if r["to"] else now
        bh, top = (18, yy + 22) if m else (32, yy)
        done = min(z, now)
        x0, x1, x2 = X(a), X(done), X(min(z, hi))
        if x2 > x1 + 1:
            P.add(f'<rect x="{n(x0)}" y="{n(top)}" width="{n(x2 - x0)}" height="{bh}" rx="5" class="f-panel s-line" stroke-width="1.5" stroke-dasharray="3 4"/>')
        col = "f-blue" if i == len(rows) - 1 else "f-node s-deep"
        c = P.uid("b")
        P.css.append(f"@keyframes {c}{{from{{transform:scaleX(0)}}}}.{c}{{animation:{c} 1.4s cubic-bezier(.3,.8,.3,1) {n(.2 + i * .25)}s backwards}}")
        P.add(f'<rect x="{n(x0)}" y="{n(top)}" width="{n(x1 - x0)}" height="{bh}" rx="5" class="{col} {c}" stroke-width="1.5" style="transform-origin:{n(x0)}px 0"/>')
        lab = r["short"] if m else r["label"]
        if m:
            tw = width(lab, "smallb")
            P.text(min(x0, X(now) - 10 - tw) if tw < X(now) - x else x0, yy + 14, lab, "smallb")
        elif width(lab, "smallb") + 28 < x1 - x0:
            P.text(x0 + 14, yy + 21, lab, "smallb")
        else:
            P.text(x0 - 10, yy + 21, lab, "smallb", anchor="end")
        if z >= now:  # still running: work flows up to today
            for q in range(2):
                P.signal(f"M{n(x0 + 4)} {n(top + bh)}H{n(x1)}", .4 + q * 3.2, 3 + q * 3.2, w=1.8, tail=70)
    nx = X(now)
    P.wire(f"M{n(nx)} {n(ty - 14)}V{n(bottom)}", "amber", 2)
    P.text(nx, ty - 21, "Today", "smallb", "ambertext", "middle")
    return P


# ---------------------------------------------------------------- Growgle: hybrid retrieval
def growgle(m):
    G = C["growgle"]
    w, h = (M, 690) if m else (W, 368)
    T = 7
    P = Panel(w, h, T, G["title"], f"{G['title']}: {G['body']} {'. '.join(G['notes'])}. Diagram: a question goes to dense search on Vertex AI and "
              "keyword search with TF-IDF, rank fusion merges both, and Gemini writes the answer.")
    x = 24 if m else 40
    P.text(x, 58, G["title"], "h_m" if m else "h")
    y = P.para(x, 92, G["body"], maxw=350 if m else 262)
    y += 6
    for s in G["notes"]:
        P.text(x, y, s, "small", "muted")
        y += 21

    if m:
        q, de, sp, fu, ge, an = (135, 258, 130, 42), (24, 342, 170, 124), (206, 342, 170, 124), (135, 508, 130, 42), (24, 580, 130, 74), (206, 580, 170, 74)
        r1 = route([(200, 300), (200, 321), (109, 321), (109, 342)])
        r2 = route([(200, 300), (200, 321), (291, 321), (291, 342)])
        r3 = route([(109, 466), (109, 487), (200, 487), (200, 508)])
        r4 = route([(291, 466), (291, 487), (200, 487), (200, 508)])
        r5 = route([(200, 550), (200, 565), (89, 565), (89, 580)])
        r6 = route([(154, 617), (206, 617)])
        feed = None
    else:
        q, de, sp, fu, ge, an = (346, 188, 92, 44), (480, 52, 176, 130), (480, 214, 176, 110), (698, 95, 108, 44), (698, 172, 108, 44), (698, 249, 108, 75)
        r1 = route([(438, 210), (459, 210), (459, 142), (480, 142)])
        r2 = route([(438, 210), (459, 210), (459, 269), (480, 269)])
        r3 = route([(656, 117), (698, 117)])
        r4 = route([(656, 269), (677, 269), (677, 117), (698, 117)])
        r5 = route([(752, 139), (752, 172)])
        r6 = route([(752, 216), (752, 249)])
        feed = [(56, "Jobs"), (78, "Courses"), (100, "Reports")]
    for r in (r1, r2, r3, r4, r5, r6):
        P.wire(r)
    if feed:  # documents stream into the index all the time
        for i, (fy, s) in enumerate(feed):
            P.text(396, fy + 5, s, "small", "muted", "end")
            r = route([(404, fy), (424, fy), (424, 78), (480, 78)] if fy != 78 else [(404, 78), (480, 78)], 7)
            P.wire(r, "line", 1.3)
            for j in range(3):
                P.signal(r, .15 + i * .7 + j * 2.2, 1.15 + i * .7 + j * 2.2, "blue", 1.7, 14)
    P.node(*q, "Question", hit=[(.1, .8)])
    P.signal(r1, .5, 1.2)
    P.signal(r2, .5, 1.2)
    P.node(*de, hit=[(1.2, 2.3)])
    P.node(*sp, hit=[(1.2, 2.3)])
    P.text(de[0] + de[2] / 2, de[1] + de[3] - 27, "Dense search", "smallb", anchor="middle")
    P.text(de[0] + de[2] / 2, de[1] + de[3] - 11, "Vertex AI index", "tiny", "muted", "middle")
    P.text(sp[0] + sp[2] / 2, sp[1] + sp[3] - 27, "Keyword search", "smallb", anchor="middle")
    P.text(sp[0] + sp[2] / 2, sp[1] + sp[3] - 11, "TF-IDF", "tiny", "muted", "middle")

    # vector cloud: the ten nearest neighbours light up, as in the real query
    rnd = random.Random(7)
    pts = []
    while len(pts) < 84:
        px, py = rnd.uniform(de[0] + 12, de[0] + de[2] - 12), rnd.uniform(de[1] + 12, de[1] + de[3] - 48)
        if all(math.dist((px, py), p) > 7.5 for p in pts):
            pts.append((px, py))
        elif rnd.random() < .002:
            break
    P.add("".join(f'<circle cx="{n(a)}" cy="{n(b)}" r="1.9" class="f-deep"/>' for a, b in pts))
    c = (de[0] + de[2] * .6, de[1] + (de[3] - 40) * .5)
    pts.sort(key=lambda p: math.dist(p, c))
    for i, (a, b) in enumerate(pts[:10]):
        t = 1.35 + i * .06
        P.show(f'<path d="M{n(c[0])} {n(c[1])}L{n(a)} {n(b)}" class="s-amber" stroke-width="1"/><circle cx="{n(a)}" cy="{n(b)}" r="3" class="f-amber"/>', t, 5.8)
    # term weights
    bars = [5, 9, 6, 24, 8, 11, 30, 7, 14, 6, 19, 8]
    bars = [int(v * (1.5 if m else 1.3)) for v in bars]
    bw = (sp[2] - 32) / len(bars)
    for i, v in enumerate(bars):
        bx, by = sp[0] + 16 + i * bw, sp[1] + sp[3] - 46
        P.add(f'<rect x="{n(bx + 1.5)}" y="{n(by - v)}" width="{n(bw - 3)}" height="{v}" rx="1.5" class="f-deep"/>')
        if i in (3, 6, 10):
            P.show(f'<rect x="{n(bx + 1.5)}" y="{n(by - v)}" width="{n(bw - 3)}" height="{v}" rx="1.5" class="f-amber"/>', 1.4 + i * .05, 5.8)
    P.signal(r3, 2.2, 2.75)
    P.signal(r4, 2.0, 2.75)
    P.node(*fu, "Rank fusion", hit=[(2.7, 3.3)])
    P.signal(r5, 3.15, 3.5)
    P.node(*ge, "Gemini", hit=[(3.5, 4.4)])
    P.signal(r6, 3.95, 4.3)
    P.node(*an, hit=[(4.3, 6.3)], color="green")
    P.text(an[0] + 12, an[1] + 21, "Answer", "smallb")
    for i, f in enumerate([1, .82, .55]):
        ly, lw = an[1] + 35 + i * 12, (an[2] - 24) * f
        c = P.frames([(0, "transform:scaleX(0)"), (4.35 + i * .35, "transform:scaleX(0)"), (4.8 + i * .35, "transform:scaleX(1)"), (T, "transform:scaleX(1)")])
        P.add(f'<rect x="{an[0] + 12}" y="{ly}" width="{n(lw)}" height="5" rx="2.5" class="f-deep {c}" style="transform-origin:{an[0] + 12}px 0"/>')
    return P


# ---------------------------------------------------------------- Veritas: three evidence tracks
def veritas(m):
    V = C["veritas"]
    w, h = (M, 704) if m else (W, 446)
    T = 8
    P = Panel(w, h, T, V["title"], f"{V['title']}: {V['body']} {V['figure']} {V['figure_note']}. Three pipelines: three CLIP and ResNet detectors feed a gradient-boosted "
              "meta-model; a ten-stage legal RAG cites statutes; a video RAG flags testimony that changed.")
    x = 24 if m else 40
    P.text(x, 58, V["title"], "h_m" if m else "h")
    if m:
        y = P.para(x, 92, V["body"], maxw=350)
        P.text(x, y + 32, V["figure"], "fig", "green")
        P.para(x, y + 58, V["figure_note"], "small", "muted", 340)
        tops = [250, 404, 530]
    else:
        P.para(x, 92, V["body"], maxw=330)
        P.text(450, 72, V["figure"], "fig", "green")
        P.para(450, 97, V["figure_note"], "small", "muted", 330)
        tops = [148, 242, 336]
    x0, x1 = (24, 376) if m else (206, 626)

    def row(i, name, sub, result, hit):
        y = tops[i]
        P.wire(f"M{x} {y}H{w - x}", "line", 1)
        if m:
            P.text(x, y + 28, name, "strong")
            rw = width(result, "smallb") + 26
            for j, s in enumerate(wrap(sub, "tiny", 352 - rw - 16)):
                P.text(x, y + 47 + j * 16, s, "tiny", "muted")
            box = (w - x - rw, y + 13, rw, 30)
        else:
            P.text(x, y + 42, name, "strong")
            for j, s in enumerate(wrap(sub, "tiny", 150)):
                P.text(x, y + 61 + j * 16, s, "tiny", "muted")
            box = (656, y + 29, 150, 34)
        P.node(*box, result, hit=[hit], color="green", r=17 if not m else 15)
        return y + (76 if m else 0)

    # 1. image forensics
    y = row(0, "Images", "Three CLIP and ResNet detectors", "Deepfake", (4.1, 7.4)) + (4 if m else 14)
    ix, iy, c = x0, y, 8
    rnd = random.Random(3)
    cells = "".join(f'<rect x="{ix + a * c}" y="{iy + b * c}" width="{c - 1.2}" height="{c - 1.2}" class="f-{"blue" if (a - 3.5) ** 2 + (b - 3.6) ** 2 < 9 else "deep"}" fill-opacity="{rnd.choice([.35, .5, .7, .95])}"/>'
                    for a in range(8) for b in range(8))
    P.add(cells)
    scan = P.frames([(0, "transform:translateY(0);opacity:0"), (.2, "transform:translateY(0);opacity:1"), (1.4, "transform:translateY(62px);opacity:1"), (1.6, "transform:translateY(62px);opacity:0"), (T, "transform:translateY(62px);opacity:0")])
    P.add(f'<rect x="{ix - 4}" y="{iy}" width="{8 * c + 7}" height="2.6" rx="1.3" class="f-amber {scan}" opacity="0"/>')
    dx = ix + 64 + (30 if m else 48)
    dw = 112 if m else 128
    mx = dx + dw + (28 if m else 44)
    mw = x1 - mx
    mid = iy + 32
    for j, (lab, v) in enumerate([("CLIP", .86), ("ResNet", .72), ("CLIP", .93)]):
        yy = iy + 1 + j * 24
        P.wire(route([(ix + 66, mid), (ix + 66 + (dx - ix - 66) / 2, mid), (ix + 66 + (dx - ix - 66) / 2, yy + 7), (dx, yy + 7)], 6) if j != 1 else f"M{ix + 66} {mid}H{dx}", "line", 1.3)
        P.signal(route([(ix + 66, mid), (ix + 66 + (dx - ix - 66) / 2, mid), (ix + 66 + (dx - ix - 66) / 2, yy + 7), (dx, yy + 7)], 6) if j != 1 else f"M{ix + 66} {mid}H{dx}", 1.4, 1.9, w=2, tail=16)
        P.add(f'<rect x="{dx}" y="{yy}" width="{dw}" height="14" rx="4" class="f-node s-line" stroke-width="1"/>')
        g = P.frames([(0, "transform:scaleX(0)"), (1.9, "transform:scaleX(0)"), (2.6 + j * .15, "transform:scaleX(1)"), (T, "transform:scaleX(1)")])
        P.add(f'<rect x="{dx}" y="{yy}" width="{n(dw * v)}" height="14" rx="4" class="f-deep {g}" style="transform-origin:{dx}px 0"/>')
        r = route([(dx + dw, yy + 7), (dx + dw + (mx - dx - dw) / 2, yy + 7), (dx + dw + (mx - dx - dw) / 2, mid), (mx, mid)], 6) if j != 1 else f"M{dx + dw} {mid}H{mx}"
        P.wire(r, "line", 1.3)
        P.signal(r, 2.8, 3.3, w=2, tail=16)
    P.node(mx, mid - 24, mw, 48, "Boosted" if m else "Gradient-boosted", "meta-model", hit=[(3.3, 4)])
    if not m:
        P.wire(f"M{x1} {mid}H656")
        P.signal(f"M{x1} {mid}H656", 3.8, 4.1)

    # 2. ten-stage legal RAG
    y = row(1, "Legal questions", "Ten-stage retrieval with a knowledge graph", "Statute cited", (4.3, 7.4)) + (18 if m else 46)
    end = x1 if m else 656
    P.wire(f"M{x0} {y}H{end}")
    gap = (x1 - x0 - 20) / 9
    P.signal(f"M{x0} {y}H{end}", .3, 4.2, tail=46)
    for j in range(10):
        gx = x0 + 10 + j * gap
        t = .3 + (gx - x0) / (end - x0) * 3.9
        P.add(f'<circle cx="{n(gx)}" cy="{y}" r="9" class="f-node s-deep" stroke-width="1.6"/>')
        P.show(f'<circle cx="{n(gx)}" cy="{y}" r="9" class="f-deep"/><circle cx="{n(gx)}" cy="{y}" r="3.4" class="f-text"/>', t, 7.2, rest=0)

    # 3. testimony that changed
    y = row(2, "Courtroom video", "Compares what a witness said each time", "Statement changed", (4.5, 7.4)) + (4 if m else 16)
    lw = 52
    cnt = 46 if m else 60
    sw = (x1 - x0 - lw) / cnt
    rnd = random.Random(11)
    base = [abs(math.sin(i * .55)) * 8 + rnd.uniform(2, 8) for i in range(cnt)]
    other = list(base)
    lo, hi = int(cnt * .58), int(cnt * .74)
    for i in range(lo, hi):
        other[i] = 20 - base[i] if base[i] < 10 else base[i] * .35
    for r, (lab, wave) in enumerate([("Earlier", base), ("Later", other)]):
        yy = y + 14 + r * 34
        P.text(x0, yy + 4, lab, "tiny", "muted")
        P.add("".join(f'<rect x="{n(x0 + lw + i * sw)}" y="{n(yy - v / 2 * 1.35)}" width="{n(sw * .56)}" height="{n(v * 1.35)}" rx="1.2" class="f-deep"/>' for i, v in enumerate(wave)))
        P.show("".join(f'<rect x="{n(x0 + lw + i * sw)}" y="{n(yy - wave[i] / 2 * 1.35)}" width="{n(sw * .56)}" height="{n(wave[i] * 1.35)}" rx="1.2" class="f-amber"/>' for i in range(lo, hi)), .6 + 3 * .66, 7.3)
    head = P.frames([(0, "transform:translateX(0);opacity:0"), (.6, "transform:translateX(0);opacity:1"), (3.6, f"transform:translateX({n(cnt * sw)}px);opacity:1"), (3.9, f"transform:translateX({n(cnt * sw)}px);opacity:0"), (T, "opacity:0")])
    P.add(f'<rect x="{n(x0 + lw - 2)}" y="{y - 1}" width="2.6" height="64" rx="1.3" class="f-amber {head}" opacity="0"/>')
    return P


# ---------------------------------------------------------------- Federated Social: two servers
def federated(m):
    F = C["federated"]
    w, h = (M, 748) if m else (W, 404)
    T = 9
    P = Panel(w, h, T, F["title"], f"{F['title']}: {F['body']} {'. '.join(F['notes'])}. Diagram: server A signs a message, server B verifies it and delivers it, "
              "and an unsigned request is refused with status 401.")
    x = 24 if m else 40
    P.text(x, 58, F["title"], "h_m" if m else "h")
    y = P.para(x, 92, F["body"], maxw=350 if m else 420)
    if m:
        y += 6
        for s in F["notes"]:
            P.text(x, y, s, "small", "muted")
            y += 21
    else:
        for i, s in enumerate(F["notes"]):
            P.text(516, 58 + i * 23, s, "small", "muted")

    def server(bx, by, bw, bh, name):
        P.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" class="f-shade s-line" stroke-width="1.5"/>')
        P.text(bx + 16, by + 26, name, "smallb")

    if m:
        server(24, 262, 352, 166, "Server A")
        server(24, 492, 352, 140, "Server B")
        msg, sign, post, tox, tl = (40, 302, 96, 44), (264, 302, 96, 44), (40, 368, 96, 44), (160, 368, 96, 44), (280, 368, 80, 44)
        ver, inb, unk = (250, 532, 110, 44), (40, 532, 110, 44), (24, 672, 130, 48)
        out = route([(360, 324), (388, 324), (388, 554), (360, 554)])
        inn = route([(250, 554), (150, 554)])
        bad = route([(154, 696), (305, 696), (305, 576)])
    else:
        server(40, 176, 330, 198, "Server A")
        server(516, 176, 290, 198, "Server B")
        msg, sign, post, tox, tl = (56, 218, 110, 46), (262, 218, 92, 46), (56, 304, 84, 46), (162, 304, 92, 46), (276, 304, 78, 46)
        ver, inb, unk = (532, 218, 122, 46), (704, 218, 86, 46), (392, 322, 102, 48)
        out = route([(354, 241), (532, 241)])
        inn = route([(654, 241), (704, 241)])
        bad = route([(494, 346), (593, 346), (593, 264)])
    a2 = route([(msg[0] + msg[2], msg[1] + msg[3] / 2), (sign[0], msg[1] + msg[3] / 2)])
    p1 = route([(post[0] + post[2], post[1] + post[3] / 2), (tox[0], post[1] + post[3] / 2)])
    p2 = route([(tox[0] + tox[2], tox[1] + tox[3] / 2), (tl[0], tox[1] + tox[3] / 2)])
    for r in (a2, p1, p2, out, inn):
        P.wire(r)
    P.wire(bad, "line", 1.5, 'stroke-dasharray="3 5"')
    # signed message, twice per loop
    for s in (0, 4.5):
        P.signal(a2, s + .4, s + .8)
        P.signal(out, s + 1.2, s + 2.2, tail=50)
        P.signal(inn, s + 2.8, s + 3.1, "green")
    P.node(*msg, "Message", hit=[(.1, .7), (4.6, 5.2)])
    P.node(*sign, "Sign", "Ed25519", hit=[(.8, 1.4), (5.3, 5.9)])
    P.node(*ver, "Verify", "signature", hit=[(2.2, 3), (6.7, 7.5)], color="green")
    P.node(*inb, "Inbox", hit=[(3.1, 4.2), (7.6, 8.7)], color="green")
    # local post through moderation
    P.signal(p1, 1.6, 2, "blue")
    P.signal(p2, 2.8, 3.1, "blue")
    P.signal(p1, 5.6, 6, "blue")
    P.signal(p2, 6.8, 7.1, "blue")
    P.node(*post, "New post", hit=[(1.2, 1.8), (5.2, 5.8)], color="blue")
    P.node(*tox, "Moderate", "toxic-bert", hit=[(2, 2.8), (6, 6.8)], color="blue")
    P.node(*tl, "Timeline", hit=[(3.1, 4), (7.1, 8)], color="blue")
    # unsigned request stops at the boundary of server B
    P.node(*unk, "Request", "no signature", hit=[(3.4, 4.2)], color="stop")
    P.signal(bad, 3.9, 5, "stop", tail=24)
    sx, sy = ver[0] + ver[2] / 2, ver[1] + ver[3]
    P.show(f'<rect x="{ver[0]}" y="{ver[1]}" width="{ver[2]}" height="{ver[3]}" rx="6" class="s-stop" stroke-width="2.4"/>', 5, 6.1)
    lx = sx + 14
    P.text(sx - 14 if m else lx, sy + (32 if m else 42), "Refused, 401", "smallb", "stop", "end" if m else "start")
    burst = P.frames([(0, "opacity:0;transform:scale(.2)"), (5, "opacity:0;transform:scale(.2)"), (5.05, "opacity:1;transform:scale(.4)"), (5.7, "opacity:0;transform:scale(1.6)"), (T, "opacity:0;transform:scale(1.6)")])
    P.add(f'<circle cx="{n(sx)}" cy="{sy + 9}" r="8" class="s-stop {burst}" opacity="0" stroke-width="2.5" style="transform-origin:{n(sx)}px {sy + 9}px"/>')
    return P


# ---------------------------------------------------------------- stack: requests through the layers
def stack(m):
    S = C["stack"]
    cols, routes = S["columns"], S["routes"]
    T = 2.6 * len(routes)
    rowh = 31
    if m:
        w, h = M, 728
        cx = [24, 212, 24, 212]
        cy = [40, 40, 296, 296]
        cw = 164
    else:
        w, h = W, 372
        cx = [40, 241, 442, 643]
        cy = [48] * 4
        cw = 163
    P = Panel(w, h, T, "Stack", " ".join(f"{t}: {', '.join(i)}." for t, i in cols + S["base"]))
    pos = {}
    for c, (title, items) in enumerate(cols):
        P.text(cx[c] + 12, cy[c], title, "col", "blue")
        P.wire(f"M{cx[c]} {cy[c] + 14}H{cx[c] + cw}", "line", 1.5)
        for i, s in enumerate(items):
            pos[c, i] = (cx[c], cy[c] + 40 + i * rowh)
    for k, combo in enumerate(routes):
        t0 = k * 2.6
        for c, i in enumerate(combo):
            i = min(i, len(cols[c][1]) - 1)
            x, y = pos[c, i]
            t = t0 + .15 + c * .5
            P.show(f'<rect x="{x}" y="{y - 20}" width="{cw}" height="29" rx="5" class="f-node s-amber" stroke-width="1.8"/>', t, t0 + 2.35, fade=.1)
            if c < 3:
                nx, ny = pos[c + 1, min(combo[c + 1], len(cols[c + 1][1]) - 1)]
                a, b = (x + cw, y - 5.5), (nx, ny - 5.5)
                if m and c == 1:
                    r = route([a, (388, a[1]), (388, 270), (12, 270), (12, b[1]), b])
                else:
                    mid = (a[0] + b[0]) / 2
                    r = route([a, (mid, a[1]), (mid, b[1]), b]) if abs(a[1] - b[1]) > 1 else f"M{n(a[0])} {n(a[1])}H{n(b[0])}"
                P.show(f'<path d="{r}" class="s-deep" stroke-width="1.6"/>', t, t0 + 2.35, fade=.1)
                P.signal(r, t + .1, t + .5, w=2.6, tail=22)
    for c, (_, items) in enumerate(cols):
        for i, s in enumerate(items):
            P.text(pos[c, i][0] + 12, pos[c, i][1], s, "item")
    y = 540 if m else 298
    for lab, items in S["base"]:
        P.wire(f"M{24 if m else 40} {y - 24}H{w - (24 if m else 40)}", "line", 1.5)
        if m:
            P.text(36, y, lab, "col", "blue")
            line, yy = "", y + 28
            px = 36
            for s in items:
                sw = width(s, "item")
                if px + sw > 372:
                    px, yy = 36, yy + 27
                P.text(px, yy, s, "item")
                px += sw + 20
            y = yy + 52
        else:
            P.text(52, y, lab, "col", "blue")
            px = 253
            free = 794 - 253 - sum(width(s, "item") for s in items)
            for s in items:
                P.text(px, y, s, "item")
                px += width(s, "item") + free / (len(items) - 1)
            y += 48
    return P


# ---------------------------------------------------------------- hackathons: a field of teams, narrowed down
def hackathons(m):
    H = C["hackathons"]
    T = 9
    w, h = (M, 682) if m else (W, 432)
    P = Panel(w, h, T, "Hackathons", " ".join(f"{a}: 1st of {b}+ teams." for a, b in H["wins"]) + " " + " ".join(f"{a}: {b}." for a, b, *_ in H["finals"]) + " " + H["also"])
    rnd = random.Random(5)

    # four elimination rounds share four animations
    outs = []
    for r in range(4):
        t = 1.2 + r * .9
        outs.append(P.frames([(0, "opacity:0"), (.35, "opacity:1"), (t, "opacity:1"), (t + .35, "opacity:0"), (T, "opacity:0")]))
    win = P.frames([(0, "opacity:0;transform:scale(1)"), (4.6, "opacity:0;transform:scale(1)"), (4.8, "opacity:1;transform:scale(2.6)"), (5.4, "opacity:1;transform:scale(1.55)"),
                    (T - .3, "opacity:1;transform:scale(1.55)"), (T, "opacity:0;transform:scale(1)")])
    halo = P.frames([(0, "opacity:0;transform:scale(.5)"), (4.7, "opacity:0;transform:scale(.5)"), (4.75, "opacity:.9;transform:scale(1)"), (6.1, "opacity:0;transform:scale(5)"), (T, "opacity:0;transform:scale(5)")])

    def field(x, y, count, cols, gap, r, winners):
        keep = set()
        while len(keep) < winners:
            c, q = rnd.randrange(3, cols - 3), rnd.randrange(1, max(2, count // cols - 1))
            if all(abs(c - a % cols) > 3 for a in keep):
                keep.add(q * cols + c)
        groups = [[] for _ in outs]
        ghost, stars = [], []
        for i in range(count):
            px, py = x + (i % cols) * gap + r, y + (i // cols) * gap + r
            if i in keep:
                stars.append((px, py))
                continue
            ghost.append((px, py))
            groups[rnd.choices(range(4), [5, 3, 2, 1.4])[0]].append((px, py))
        dot = lambda p: f'M{n(p[0])} {n(p[1])}h0'
        P.wire("".join(map(dot, ghost + stars)), "line", r * 2, 'stroke-linecap="round"')
        for g, c in zip(groups, outs):
            P.add(f'<path d="{"".join(map(dot, g))}" class="s-blue {c}" opacity="0" stroke-width="{r * 2}" stroke-linecap="round"/>')
        for px, py in stars:
            o = f'style="transform-origin:{n(px)}px {n(py)}px"'
            P.add(f'<circle cx="{n(px)}" cy="{n(py)}" r="{r * 1.1}" class="f-blue {P.frames([(0, "opacity:0"), (.35, "opacity:1"), (4.7, "opacity:1"), (4.8, "opacity:0"), (T, "opacity:0")])}" opacity="0"/>')
            P.add(f'<circle cx="{n(px)}" cy="{n(py)}" r="{r * 1.5}" class="s-amber {halo}" opacity="0" stroke-width="1.6" {o}/>')
            P.add(f'<circle cx="{n(px)}" cy="{n(py)}" r="{r * 1.35}" class="f-amber {win}" {o}/>')

    if m:
        y = 28
        for name, teams in H["wins"]:
            cols = 25
            field(24, y, teams, cols, 14.2, 3.3, 1)
            y += math.ceil(teams / cols) * 14.2
            P.text(24, y + 32, "1st", "place", "ambertext")
            tx = 24 + width("1st", "place") + 14
            P.text(tx, y + 18, name, "strong")
            P.text(tx, y + 37, f"of {teams}+ teams", "small", "muted")
            y += 66
        y += 4
    else:
        for i, (name, teams) in enumerate(H["wins"]):
            x, cols, gap = 40 + i * 266, 15, 15.6
            rows = math.ceil(teams / cols)
            field(x, 36 + (10 - rows) * gap, teams, cols, gap, 3.7, 1)
            P.text(x, 234, "1st", "place", "ambertext")
            P.text(x + width("1st", "place") + 12, 234, f"of {teams}+ teams", "small", "muted")
            P.text(x, 260, name, "strong")
        y = 288
    pad = 24 if m else 40
    P.wire(f"M{pad} {n(y)}H{w - pad}", "line", 1)
    (n1, s1, c1, k1), (n2, s2, *_) = H["finals"]
    if m:
        P.text(24, y + 30, n1, "strong")
        P.text(376, y + 30, s1, "small", "muted", "end")
        field(24, y + 44, c1, 40, 8.85, 2.3, k1)
        y += 44 + 5 * 8.85 + 30
        P.text(24, y, n2, "strong")
        P.text(376, y, s2, "small", "muted", "end")
        P.wire(f"M24 {n(y + 20)}H376", "line", 1)
        P.para(24, y + 46, H["also"], "small", "muted", 350)
    else:
        P.text(40, y + 34, n1, "strong")
        P.text(40, y + 55, s1, "small", "muted")
        field(212, y + 20, c1, 40, 8.9, 2.4, k1)
        P.text(606, y + 34, n2, "strong")
        P.text(606, y + 55, s2, "small", "muted")
        P.wire(f"M40 {n(y + 84)}H806", "line", 1)
        P.para(40, y + 112, H["also"], "small", "muted", 766)
    return P


# ---------------------------------------------------------------- activity: the year as a skyline
def activity(m, data):
    days = [(dt.date.fromisoformat(d), c) for d, c in data["days"]]
    total, active = data["total"], sum(1 for _, c in days if c)
    best = max(days, key=lambda d: d[1])
    run = longest = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    T = 16
    w, h = (M, 372) if m else (W, 352)
    P = Panel(w, h, T, "GitHub activity", f"{total} contributions in the last year, on {active} active days. Longest streak {longest} days. Busiest day: {best[1]} on {best[0].day} {best[0]:%B %Y}.")
    pad = 24 if m else 40
    stats = [(f"{total:,}", "contributions in the last year"), (str(active), "active days"),
             (f"{longest} days", "longest streak"), (str(best[1]), f"on {best[0].day} {best[0]:%B}, the busiest day")]
    if m:
        for i, (a, b) in enumerate(stats):
            x, y = pad + (i % 2) * 180, 54 + (i // 2) * 66
            P.text(x, y, a, "place", "text")
            for j, s in enumerate(wrap(b, "tiny", 165)):
                P.text(x, y + 20 + j * 15, s, "tiny", "muted")
    else:
        for (a, b), x in zip(stats, (40, 272, 402, 592)):
            P.text(x, 66, a, "place", "ambertext" if a == stats[3][0] and b == stats[3][1] else "text")
            P.text(x, 90, b, "small", "muted")

    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    weeks = (days[-1][0] - start).days // 7 + 1
    show = 27 if m else weeks
    sx, dx, dy = (11.2, 5.2, 8) if m else (13.35, 6.2, 9)     # week step; shift and drop per weekday
    bw, bd = sx * .74, .62
    ox, oy = pad + 6 * dx, (276 if m else 252)
    peak = 104 if m else 128
    tallest = max(c for d, c in days[-show * 7:])
    H = lambda c: 5 + (peak - 5) * math.sqrt(c / tallest)
    at = lambda wk, wd: (ox + wk * sx - wd * dx, oy + wd * dy)

    grid = {}
    for d, c in days:
        o = (d - start).days
        wk = o // 7 - (weeks - show)
        if wk >= 0:
            grid[wk, o % 7] = (c, d)
    top = lambda x, y: f"M{n(x)} {n(y)}h{n(bw)}l{n(dx * bd)} {n(-dy * bd)}h{n(-bw)}Z"
    P.add(f'<path d="{"".join(top(*at(*k)) for k in grid)}" class="f-floor"/>')

    # the signal walks every day of the year, weekday by weekday; days it reaches press down and spring back
    speed_t = 13.5 / 7
    lanes = []
    for wd in range(7):
        a, b = at(-.6, wd), at(show + .2, wd)
        lanes += [a, b] if wd % 2 == 0 else [b, a]
    lanes = [(x + bw / 2, y - dy * bd / 2) for x, y in lanes]
    P.css.append("@keyframes pr{0%,1%{transform:scaleY(1)}2.2%,9%{transform:scaleY(.04)}13%{transform:scaleY(1.12)}15%,100%{transform:scaleY(1)}}"
                 "@keyframes dr{0%,1%{transform:none}2.2%,9%{transform:translateY(var(--h))}13%{transform:translateY(var(--o))}15%,100%{transform:none}}"
                 f".pr{{animation:pr {T}s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom}}.dr{{animation:dr {T}s ease-in-out infinite}}")
    for wd in range(7):
        lane_a, lane_b = lanes[wd * 2], lanes[wd * 2 + 1]
        for wk in range(show):
            c, d = grid.get((wk, wd), (0, None))
            if not c:
                continue
            x, y = at(wk, wd)
            hh = H(c)
            f = (x + bw / 2 - lane_a[0]) / (lane_b[0] - lane_a[0])
            t = (wd + f) * speed_t
            hot = d == best[0]
            front, side, cap = ("f-hfront", "f-hside", "f-htop") if hot else ("f-front", "f-side", "f-top")
            st = f'style="animation-delay:{n(t - T - .16)}s"'
            slope = -dy / dx
            P.add(f'<rect x="{n(x)}" y="{n(y - hh)}" width="{n(bw)}" height="{n(hh)}" class="{front} pr" {st}/>'
                  f'<g transform="translate({n(x + bw)} {n(y)}) skewY({n(math.degrees(math.atan(slope)))})"><rect y="{n(-hh)}" width="{n(dx * bd)}" height="{n(hh)}" class="{side} pr" {st}/></g>'
                  f'<path d="{top(x, y - hh)}" class="{cap} dr" style="--h:{n(hh * .96)}px;--o:{n(-hh * .12)}px;animation-delay:{n(t - T - .16)}s"/>')
        r = f"M{n(lane_a[0])} {n(lane_a[1])}L{n(lane_b[0])} {n(lane_b[1])}"
        P.signal(r, wd * speed_t, (wd + 1) * speed_t, w=2.6, tail=54)
    # month names along the front edge
    last = None
    for wk in range(show):
        d = start + dt.timedelta(days=(wk + weeks - show) * 7)
        if d.month != last and d.day <= 7:
            x, y = at(wk, 6)
            if x < w - pad - 18:
                P.text(x, y + 22, f"{d:%b}", "tiny", "muted")
            last = d.month
    return P


# ---------------------------------------------------------------- buttons
def button(key, label):
    tw = width(label, "strong")
    w = round(tw + 58)
    P = Panel(w, 42, 4, label, label, bare=True)
    P.add(f'<rect x=".75" y=".75" width="{w - 1.5}" height="40.5" rx="6" class="f-node s-deep" stroke-width="1.5"/>')
    P.add('<circle cx="22" cy="21" r="4.5" class="f-amber"/>')
    c = P.frames([(0, "opacity:.9;transform:scale(1)"), (1.6, "opacity:0;transform:scale(3)"), (4, "opacity:0;transform:scale(3)")])
    P.add(f'<circle cx="22" cy="21" r="4.5" class="s-amber {c}" opacity="0" stroke-width="1.4" style="transform-origin:22px 21px"/>')
    P.text(38, 26.5, label, "strong")
    return P


# ---------------------------------------------------------------- data
def fetch(user):
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(),
                                 {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [[d["date"], d["contributionCount"]] for wk in cal["weeks"] for d in wk["contributionDays"]]
    json.dump({"updated": days[-1][0], "total": cal["totalContributions"], "days": days}, open(DATA, "w", encoding="utf8"), separators=(",", ":"))


def main():
    if "--fetch" in sys.argv:
        fetch(C["username"])
    data = json.load(open(DATA, encoding="utf8"))
    today = dt.date.fromisoformat(data["updated"])
    os.makedirs(OUT, exist_ok=True)
    panels = dict(hero=hero, experience=lambda m: experience(m, today), growgle=growgle, veritas=veritas, federated=federated,
                  stack=stack, hackathons=hackathons, activity=lambda m: activity(m, data))
    for name, make in panels.items():
        wide = make(False)
        for f, svg in ((f"{name}-dark", wide.svg("dark")), (f"{name}-light", wide.svg("light")), (f"{name}-phone", make(True).svg("auto"))):
            open(os.path.join(OUT, f + ".svg"), "w", encoding="utf8").write(svg)
    for key, label in C["buttons"]:
        b = button(key, label)
        for t in ("dark", "light"):
            open(os.path.join(OUT, f"button-{key}-{t}.svg"), "w", encoding="utf8").write(b.svg(t))
    print("built", len(os.listdir(OUT)), "files")


if __name__ == "__main__":
    main()
