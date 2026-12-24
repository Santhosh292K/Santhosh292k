"""Drawing kit: text as outlines, moving signals, theme colours. Used by build.py."""
import math
import os
import re

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))

# Blue = structure. Amber = data in motion, and nothing else. Green = verified or live.
DARK = dict(panel="#111C2E", node="#1A2942", line="#2E4365", grid="#22334F", text="#EDF2FB",
            muted="#A3B3CC", blue="#82ABFF", deep="#3F64B0", amber="#FFB648", ambertext="#FFC56E",
            green="#5FD3A4", stop="#F28B82", shade="#0C1524",
            floor="#1D2D49", top="#8DB3FF", front="#4B74C9", side="#2E4F96", htop="#FFD596", hfront="#FFB648", hside="#C4842A")
LIGHT = dict(panel="#EFF4FC", node="#FFFFFF", line="#BFCEE6", grid="#D8E2F2", text="#10203C",
             muted="#4C5E7C", blue="#2557C7", deep="#9DB8EC", amber="#E07A00", ambertext="#9A5200",
             green="#0E7C55", stop="#B93A2F", shade="#DDE7F6",
             floor="#DBE5F5", top="#A9C3F5", front="#5C87DC", side="#3A63B8", htop="#FFC277", hfront="#E07A00", hside="#A85A00")

# name: (width axis, weight axis, size)
STYLES = {
    "name": (125, 760, 57), "name_m": (118, 760, 45), "role": (108, 600, 24), "h": (114, 700, 29),
    "h_m": (110, 700, 26), "lead": (100, 430, 17.5), "body": (100, 430, 16), "strong": (100, 640, 16),
    "small": (100, 470, 14), "smallb": (100, 640, 14), "tiny": (100, 500, 13), "fig": (125, 720, 46),
    "col": (108, 680, 17), "item": (100, 480, 15.5), "place": (125, 740, 30),
}

_blob = hb.Blob.from_file_path(os.path.join(HERE, "fonts", "Archivo-subset.ttf"))
_face = hb.Face(_blob)
_fonts = {}


def _font(wdth, wght):
    if (wdth, wght) not in _fonts:
        f = hb.Font(_face)
        f.set_variations({"wdth": wdth, "wght": wght})
        _fonts[(wdth, wght)] = f
    return _fonts[(wdth, wght)]


def _shape(s, style):
    wdth, wght, size = STYLES[style]
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(_font(wdth, wght), buf, {"kern": True, "liga": False})
    run = [(i.codepoint, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    # keep word spaces at full width: kerning into them runs words together at small sizes
    full = _font(wdth, wght).get_glyph_h_advance
    for i, ch in enumerate(s):
        if ch == " " or s[i + 1:i + 2] == " ":
            run[i] = (run[i][0], full(run[i][0]))
    return run, size / _face.upem


def width(s, style):
    run, k = _shape(s, style)
    return sum(a for _, a in run) * k


def wrap(s, style, maxw):
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if cur and width(trial, style) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def points(d):
    """Flatten an absolute M/L/H/V/Q/C/Z path into one list of points per subpath."""
    tok = re.findall(r"[MLHVQCZ]|-?\d*\.?\d+", d)
    subs, cur, i, cmd = [], (0, 0), 0, "M"
    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
            if cmd == "Z":
                subs[-1].append(subs[-1][0])
                continue
        need = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "C": 6}[cmd]
        a = [float(t) for t in tok[i:i + need]]
        i += need
        if cmd == "M":
            subs.append([tuple(a)])
            cur, cmd = tuple(a), "L"
            continue
        if cmd in "LHV":
            ctrl = [cur, (a[0], cur[1]) if cmd == "H" else (cur[0], a[0]) if cmd == "V" else tuple(a)]
        else:
            ctrl = [cur] + [tuple(a[j:j + 2]) for j in range(0, need, 2)]
        steps = 1 if len(ctrl) == 2 else 10
        for s in range(1, steps + 1):
            p, t = ctrl, s / steps
            while len(p) > 1:
                p = [(u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t) for u, v in zip(p, p[1:])]
            subs[-1].append(p[0])
        cur = ctrl[-1]
    return subs


def length(d):
    return sum(math.dist(a, b) for sub in points(d) for a, b in zip(sub, sub[1:]))


def route(pts, r=9):
    """Right-angled route with rounded corners."""
    d = f"M{n(pts[0][0])} {n(pts[0][1])}"
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lc = math.dist(a, b), math.dist(b, c)
        q = min(r, la / 2, lc / 2)
        p = (b[0] + (a[0] - b[0]) * q / la, b[1] + (a[1] - b[1]) * q / la)
        s = (b[0] + (c[0] - b[0]) * q / lc, b[1] + (c[1] - b[1]) * q / lc)
        d += f"L{n(p[0])} {n(p[1])}Q{n(b[0])} {n(b[1])} {n(s[0])} {n(s[1])}"
    return d + f"L{n(pts[-1][0])} {n(pts[-1][1])}"


class Panel:
    """One SVG. T is the length of its loop in seconds; every time below is a second within it."""

    def __init__(self, w, h, T, title, desc, bare=False):
        self.w, self.h, self.T, self.title, self.desc = w, h, T, title, desc
        self.body, self.defs, self.css, self.glyphs, self._k = [], [], [], {}, 0
        if not bare:
            self.add(f'<rect width="{w}" height="{h}" rx="8" class="f-panel"/>')

    def add(self, s):
        self.body.append(s)
        return s

    def uid(self, p="a"):
        self._k += 1
        return f"{p}{self._k}"

    # text ------------------------------------------------------------------
    def text(self, x, y, s, style="body", fill="text", anchor="start", rise=None, emit=True):
        run, k = _shape(s, style)
        wdth, wght, _ = STYLES[style]
        total = sum(a for _, a in run) * k
        x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
        out, pen = [], 0
        for i, (gid, adv) in enumerate(run):
            key = (wdth, wght, gid)
            if key not in self.glyphs:
                sp = SVGPathPen(None, ntos=lambda v: str(int(round(v))))
                _font(wdth, wght).draw_glyph_with_pen(gid, TransformPen(sp, (1, 0, 0, -1, 0, 0)))
                self.glyphs[key] = (f"g{len(self.glyphs)}", sp.getCommands())
            gname, path = self.glyphs[key]
            if path:
                an = f' class="rise" style="animation-delay:{n(rise + i * .035)}s"' if rise is not None else ""
                out.append(f'<use href="#{gname}" x="{pen}"{an}/>')
            pen += adv
        svg = f'<g class="f-{fill}" transform="translate({n(x)} {n(y)}) scale({k:.5f})">{"".join(out)}</g>'
        return self.add(svg) if emit else svg

    def para(self, x, y, s, style="body", fill="text", maxw=300, lead=1.45):
        step = STYLES[style][2] * lead
        for line in wrap(s, style, maxw):
            self.text(x, y, line, style, fill)
            y += step
        return y

    # animation -------------------------------------------------------------
    def frames(self, stops, easing="linear", name=None):
        name = name or self.uid("k")
        body = "".join(f"{n(max(0, min(100, t / self.T * 100)))}%{{{css}}}" for t, css in stops)
        self.css.append(f"@keyframes {name}{{{body}}}")
        self.css.append(f".{name}{{animation:{name} {n(self.T)}s {easing} infinite}}")
        return name

    def show(self, svg, a, b, fade=.18, rest=0, peak=1):
        """Visible from a to b, at `rest` opacity otherwise (and when motion is off)."""
        c = self.frames([(0, f"opacity:{rest}"), (a, f"opacity:{rest}"), (a + fade, f"opacity:{peak}"),
                         (b, f"opacity:{peak}"), (min(b + fade * 2, self.T), f"opacity:{rest}"),
                         (self.T, f"opacity:{rest}")])
        return self.add(f'<g class="{c}" opacity="{rest}">{svg}</g>')

    def signal(self, d, a, b, color="amber", w=3, tail=30, emit=True):
        """A dot with a short tail that leaves the start of d at a and reaches the end at b."""
        L = length(d)
        tail = min(tail, L * .7)
        done = min(b + (b - a) * tail / L, self.T)
        head = self.frames([(0, "opacity:0;stroke-dashoffset:0"), (a, "opacity:0;stroke-dashoffset:0"),
                            (a + .01, "opacity:1;stroke-dashoffset:0"), (b, f"opacity:1;stroke-dashoffset:{n(-L)}"),
                            (b + .01, f"opacity:0;stroke-dashoffset:{n(-L)}"), (self.T, f"opacity:0;stroke-dashoffset:{n(-L)}")])
        trail = self.frames([(0, f"opacity:0;stroke-dashoffset:{n(tail)}"), (a, f"opacity:0;stroke-dashoffset:{n(tail)}"),
                             (a + .01, f"opacity:.55;stroke-dashoffset:{n(tail)}"), (done, f"opacity:.55;stroke-dashoffset:{n(-L)}"),
                             (min(done + .01, self.T), f"opacity:0;stroke-dashoffset:{n(-L)}"), (self.T, f"opacity:0;stroke-dashoffset:{n(-L)}")])
        gap = n(L * 2 + 50)
        s = (f'<path d="{d}" class="s-{color} {trail}" opacity="0" stroke-width="{n(w)}" stroke-dasharray="{n(tail)} {gap}"/>'
             f'<path d="{d}" class="s-{color} {head}" opacity="0" stroke-width="{n(w * 2.7)}" stroke-linecap="round" stroke-dasharray=".01 {gap}"/>')
        return self.add(s) if emit else s

    # shapes ----------------------------------------------------------------
    def wire(self, d, color="line", w=1.5, extra=""):
        return self.add(f'<path d="{d}" class="s-{color}" stroke-width="{w}" {extra}/>')

    def node(self, x, y, w, h, title=None, sub=None, hit=(), color="amber", style="smallb", r=6):
        """A box; `hit` lists the (start, end) times at which it lights up."""
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{r}" class="f-node s-line" stroke-width="1.5" fill-opacity="1"/>')
        for a, b in hit:
            self.show(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{r}" class="s-{color}" stroke-width="2.2"/>', a, b)
        cx = x + w / 2
        if title and sub:
            self.text(cx, y + h / 2 - 3, title, style, anchor="middle")
            self.text(cx, y + h / 2 + 14, sub, "tiny", "muted", anchor="middle")
        elif title:
            self.text(cx, y + h / 2 + 5, title, style, anchor="middle")

    # output ----------------------------------------------------------------
    def svg(self, theme):
        def tokens(t):
            return "".join(f"--{k}:{v};" for k, v in t.items())
        if theme == "auto":
            css = f":root{{{tokens(LIGHT)}}}@media(prefers-color-scheme:dark){{:root{{{tokens(DARK)}}}}}"
        else:
            css = f":root{{{tokens(DARK if theme == 'dark' else LIGHT)}}}"
        body = "".join(self.body)
        for k in DARK:
            if f"f-{k}" in body or f"f-{k}" in "".join(self.defs):
                css += f".f-{k}{{fill:var(--{k})}}"
            if f"s-{k}" in body or f"s-{k}" in "".join(self.defs):
                css += f".s-{k}{{stroke:var(--{k})}}"
        css += "[class^='s-']{fill:none}"
        css += "@keyframes rise{from{opacity:0;transform:translateY(420px)}}.rise{animation:rise .7s cubic-bezier(.2,.8,.2,1) backwards}"
        css += "".join(self.css)
        css += "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
        glyphs = "".join(f'<path id="{i}" d="{p}"/>' for i, p in self.glyphs.values() if p)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
                f'<style>{css}</style><defs>{glyphs}{"".join(self.defs)}</defs>{body}</svg>\n')


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
