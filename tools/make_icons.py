#!/usr/bin/env python3
"""Draws the app icon, the rose window, for Android (vector drawables) and the web (an SVG, rendered to PNGs
by tests/render_icons.js). The geometry matches roseWindow() in app/assets/index.html.

    python3 tools/make_icons.py && node tests/render_icons.js
"""
import math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PAPER, LEAD = "#F5ECDC", "#2B221C"
RUBY, BLUE, GOLD, VIOLET = "#9B2335", "#2C4A86", "#C99A2E", "#5B3A7A"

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
    layers = rose()
    res = os.path.join(ROOT, "app", "res")
    # adaptive icon: the rose inside the 66 dp safe circle; legacy icon: on a paper disc
    open(os.path.join(res, "drawable", "ic_launcher_fg.xml"), "w").write(vector(layers, .6))
    open(os.path.join(res, "drawable", "ic_launcher.xml"), "w").write(vector(layers, .92, bg=PAPER))
    open(os.path.join(ROOT, "web", "icons", "icon.svg"), "w").write(svg(layers))
    print("wrote app/res/drawable/ic_launcher_fg.xml, ic_launcher.xml and web/icons/icon.svg")

if __name__ == "__main__":
    main()
