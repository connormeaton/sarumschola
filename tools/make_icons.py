#!/usr/bin/env python3
"""Draws the app icon, the rose in a ring of chant (R1), for Android (vector drawables) and the web (an SVG,
rendered to PNGs by tests/render_icons.js). The geometry matches roseWindow() and roseBand() in app/assets/index.html.

    python3 tools/make_icons.py && node tests/render_icons.js
"""
import math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PAPER, LEAD = "#1B1613", "#0D0A08"   # the app's dark-mode colours: a dark ground, the glass glowing
RUBY, BLUE, GOLD, VIOLET = "#D0384D", "#4A72C4", "#E8B947", "#8A5FB3"

def P(r, a):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a)

def circle(cx, cy, r):
    return f"M{cx - r:.2f},{cy:.2f}a{r:.2f},{r:.2f} 0 1,0 {2 * r:.2f},0a{r:.2f},{r:.2f} 0 1,0 {-2 * r:.2f},0z"

def ellipse(cx, cy, rx, ry, rot):
    # endpoints of the major axis (ry, rotated) and two half-arcs between them
    dx, dy = P(ry, rot + 90)
    return (f"M{cx - dx:.2f},{cy - dy:.2f}A{rx:.2f},{ry:.2f} {rot:.1f} 1,1 {cx + dx:.2f},{cy + dy:.2f}"
            f"A{rx:.2f},{ry:.2f} {rot:.1f} 1,1 {cx - dx:.2f},{cy - dy:.2f}z")

def rose():
    """[(fill or None, stroke or None, stroke width, path)] in a -50..50 box."""
    glass = {BLUE: [circle(0, 0, 47)], RUBY: [], GOLD: [], VIOLET: []}
    lead = []
    for i in range(12):
        a = i * 30 - 90
        x, y = P(35, a); x1, y1 = P(16, a + 15); x2, y2 = P(47, a + 15)
        glass[GOLD if i % 2 else RUBY].append(circle(x, y, 10.5))
        lead.append(circle(x, y, 10.5)); lead.append(f"M{x1:.2f},{y1:.2f}L{x2:.2f},{y2:.2f}")
    for i in range(6):
        a = i * 60 - 90
        x, y = P(15, a)
        e = ellipse(x, y, 5.2, 9.5, a + 90)
        glass[VIOLET if i % 2 else RUBY].append(e); lead.append(e)
    glass[GOLD].append(circle(0, 0, 5.5))
    lead += [circle(0, 0, 5.5), circle(0, 0, 24.5)]
    layers = [(BLUE, None, 0, " ".join(glass[BLUE]))]
    layers += [(c, None, 0, " ".join(glass[c])) for c in (RUBY, GOLD, VIOLET)]
    layers.append((None, LEAD, 2.2, " ".join(lead)))
    layers.append((None, LEAD, 5, circle(0, 0, 47)))
    return layers

UPDOWN = [0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1]

def rose_band():
    """R1: the rose, shrunk, in a band of red and gold panes ruled as a staff, black notes going up and down it."""
    r0, band, lines, step, sc = 31, 47, [33.5, 36.5, 39.5, 42.5], 1.5, .62
    panes = {RUBY: [], GOLD: []}
    for i in range(12):
        a0 = i * 30 - 105; a1 = a0 + 30
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = P(r0, a0), P(band, a0), P(band, a1), P(r0, a1)
        panes[GOLD if i % 2 else RUBY].append(f"M{x0:.2f},{y0:.2f}L{x1:.2f},{y1:.2f}A{band},{band} 0 0,1 {x2:.2f},{y2:.2f}"
                                              f"L{x3:.2f},{y3:.2f}A{r0},{r0} 0 0,0 {x0:.2f},{y0:.2f}z")
    bars = " ".join(f"M{P(r0, i * 30 - 105)[0]:.2f},{P(r0, i * 30 - 105)[1]:.2f}L{P(band, i * 30 - 105)[0]:.2f},{P(band, i * 30 - 105)[1]:.2f}" for i in range(12))
    notes = []
    for i, k in enumerate(UPDOWN):
        a = i * 30 - 90; cx, cy = P(33.5 + k * step, a); h = 3.3 / 2
        pts = [(cx + u * math.cos(math.radians(a)) - v * math.sin(math.radians(a)), cy + u * math.sin(math.radians(a)) + v * math.cos(math.radians(a)))
               for u, v in ((-h, -h), (h, -h), (h, h), (-h, h))]
        notes.append("M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "z")
    layers = [(RUBY, None, 0, " ".join(panes[RUBY])), (GOLD, None, 0, " ".join(panes[GOLD])),
              (None, LEAD, .7, " ".join(circle(0, 0, r) for r in lines)),
              (None, LEAD, 1.6, circle(0, 0, r0) + " " + bars),
              (LEAD, None, 0, " ".join(notes))]
    layers += [(f, st, w * sc, transform(d, sc, 0)) for f, st, w, d in rose()]
    layers.append((None, LEAD, 5, circle(0, 0, 47)))
    return layers

def transform(path, s, t):
    """Scale and translate absolute path data (numbers in pairs; arc radii/flags handled)."""
    out, i, toks = [], 0, path.replace(",", " ").replace("M", " M ").replace("L", " L ").replace("A", " A ").replace("a", " a ").replace("z", " z ").split()
    while i < len(toks):
        c = toks[i]; i += 1
        if c in "ML":
            out.append(f"{c}{float(toks[i]) * s + t:.2f},{float(toks[i + 1]) * s + t:.2f}"); i += 2
        elif c in "Aa":
            rx, ry, rot, la, sw, x, y = toks[i:i + 7]; i += 7
            if c == "A": x, y = float(x) * s + t, float(y) * s + t
            else: x, y = float(x) * s, float(y) * s
            out.append(f"{c}{float(rx) * s:.2f},{float(ry) * s:.2f} {rot} {la},{sw} {x:.2f},{y:.2f}")
        elif c == "z":
            out.append("z")
    return " ".join(out)

def vector(layers, scale, bg=None):
    rows = ['<?xml version="1.0" encoding="utf-8"?>',
            '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">']
    if bg: rows.append(f'    <path android:fillColor="{bg}" android:pathData="{circle(54, 54, 50)}"/>')
    for fill, stroke, w, d in layers:
        attrs = f'android:fillColor="{fill}"' if fill else f'android:strokeColor="{stroke}" android:strokeWidth="{w * scale:.2f}" android:strokeLineJoin="round"'
        rows.append(f'    <path {attrs} android:pathData="{transform(d, scale, 54)}"/>')
    rows.append("</vector>")
    return "\n".join(rows) + "\n"

def svg(layers, size=512, bg=PAPER, scale=.84):
    body = "".join(f'<path d="{d}" ' + (f'fill="{f}"' if f else f'fill="none" stroke="{s}" stroke-width="{w}" stroke-linejoin="round"') + "/>"
                   for f, s, w, d in layers)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="-50 -50 100 100">'
            f'<rect x="-50" y="-50" width="100" height="100" fill="{bg}"/><g transform="scale({scale})">{body}</g></svg>')

def main():
    layers = rose_band()
    res = os.path.join(ROOT, "app", "res")
    # adaptive icon: the rose inside the 66 dp safe circle; legacy icon: on a paper disc
    open(os.path.join(res, "drawable", "ic_launcher_fg.xml"), "w").write(vector(layers, .6))
    open(os.path.join(res, "drawable", "ic_launcher.xml"), "w").write(vector(layers, .92, bg=PAPER))
    open(os.path.join(ROOT, "web", "icons", "icon.svg"), "w").write(svg(layers))
    print("wrote app/res/drawable/ic_launcher_fg.xml, ic_launcher.xml and web/icons/icon.svg")

if __name__ == "__main__":
    main()
