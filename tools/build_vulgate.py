#!/usr/bin/env python3
"""Builds app/assets/vulgate.js: the Latin psalter (Vulgate, Gallican psalter as in the Roman Breviary), syllabified,
one entry per unit of the 1662 psalter (same order as PSALTER.units), so the monthly course works in either language.

Source: tools/sources/vulgate/p1.txt … p150.txt from the Divinum Officium project
(github.com/DivinumOfficium/divinum-officium, MIT licence), which marks the accent of every word of three or more
syllables and the mid-verse with "*". Numbering there is the Vulgate's (Greek) numbering."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "vulgate")
OUT = os.path.join(HERE, "..", "app", "assets", "vulgate.js")
PSALTER = os.path.join(HERE, "..", "app", "assets", "psalter.js")

def load(n):
    vs = []
    for line in open(os.path.join(SRC, f"p{n}.txt"), encoding="utf-8"):
        m = re.match(r"(\d+):(\d+)([a-z]?)\s+(.*)", line.strip())
        if not m:
            continue
        t = m.group(4)
        t = re.sub(r"\((?:\d+[a-z]?|[A-Z][a-z]+|fit reverentia)\)\s*", "", t)   # verse refs, Hebrew letters, rubrics
        t = re.sub(r"\s*[†‡]\s*", " ", t)                                       # flexes: sung straight through here
        vs.append((int(m.group(2)), m.group(3), re.sub(r"\s+", " ", t).strip()))
    return vs

# Hebrew numbering (used by the 1662 book) → Vulgate psalm(s) and verse range
def vulgate_for(h):
    if h <= 8: return [(h, None)]
    if h == 9: return [(9, (1, 21))]
    if h == 10: return [(9, (22, 99))]
    if h <= 113: return [(h - 1, None)]
    if h == 114: return [(113, (1, 8))]
    if h == 115: return [(113, (9, 99))]
    if h == 116: return [(114, None), (115, None)]
    if h <= 146: return [(h - 1, None)]
    if h == 147: return [(146, None), (147, None)]
    return [(h, None)]

V = "aeiouyæœáéíóúýǽëïüAEIOUYÆŒÁÉÍÓÚÝǼ"
ACC = set("áéíóúýǽÁÉÍÓÚÝǼ")
BASE = dict(zip("áéíóúý", "aeiouy"))
LIQ = set("lr"); MUTE = set("bcdgptf")

def nuclei(w):
    """Indices [start, end) of each vowel nucleus in the word."""
    lo = "".join(BASE.get(ch, ch) for ch in w.lower()); out, i = [], 0
    while i < len(w):
        c = lo[i]
        if c in V.lower() or c in "ǽ":
            if c in "u" and i > 0 and (lo[i - 1] == "q" or (lo[i - 1] == "g" and i > 1 and lo[i - 2] == "n")) and i + 1 < len(w) and lo[i + 1] in V.lower():
                i += 1; continue                                   # qu, ngu + vowel: consonantal u
            if c == "u" and re.match(r"(man)?su[aáeé][vdt]|su[eé]sc", lo[max(0, i - 4) if lo.startswith("man") else 0:]) and lo[i - 1] == "s" and i + 1 < len(w) and lo[i + 1] in "aáeé":
                i += 1; continue                                   # suavis, suadeo, mansuetus
            j = i + 1
            if c == "e" and lo[j:j + 1] == "u" and re.match(r"h?eu(ge)?\W*$", lo[i - (1 if lo.startswith("h") else 0):]):
                j += 1                                             # heu, euge
            if j < len(w) and ((c == "a" and lo[j] == "u" and w[j] not in ACC) or (lo[i:j + 1] in ("ae", "oe"))):
                j += 1                                             # au, ae, oe
            if re.sub(r"\W", "", lo) in ("cui", "huic") and c == "u":
                j = i + 2
            out.append((i, j)); i = j
        else:
            i += 1
    return out

def syllabify(w):
    letters = re.sub(r"[^\w]", "", w)
    ns = nuclei(w)
    if len(ns) <= 1:
        return [w], [False]
    cuts = []
    for (a, b), (c, d) in zip(ns, ns[1:]):
        cons = w[b:c]
        core = re.sub(r"[^\w]", "", cons).lower()
        if len(core) <= 1:
            k = b if core else c                                   # one consonant goes with the next vowel
        else:
            two = core[-2:]
            if (two[0] in MUTE and two[1] in LIQ) or two in ("ch", "ph", "th", "gn", "qu"):
                k = c - 2
            else:
                k = c - 1
        cuts.append(k)
    parts, last = [], 0
    for k in cuts:
        parts.append(w[last:k]); last = k
    parts.append(w[last:])
    acc = [any(ch in ACC for ch in p) for p in parts]
    if not any(acc):
        if len(parts) > 2:                                         # unmarked longer words are Hebrew names (Israël, Aaron,
            acc[-1] = True; UNMARKED.add(w)                        # Isaac): the chant books accent their last syllable
        else:
            acc[0] = True                                          # two syllables: the first
    return parts, acc

UNMARKED = set()

def encode(half):
    out = []
    for w in half.split(" "):
        if not w: continue
        parts, acc = syllabify(w)
        out.append("|".join(("'" if a else "") + p for p, a in zip(parts, acc)))
    return " ".join(out)

def halves(t):
    a, sep, b = t.partition("*")
    if not sep:
        return None
    return a.strip().rstrip(",") if False else a.strip(), b.strip()

def main():
    src = open(PSALTER, encoding="utf-8").read()
    units = json.loads(src[src.index("{"):src.rindex("}") + 1])["units"]
    cache, problems, out = {}, [], []
    for u in units:
        h = u["ps"]
        verses = []
        for vp, rng in vulgate_for(h):
            if vp not in cache: cache[vp] = load(vp)
            for n, sub, t in cache[vp]:
                if rng and not (rng[0] <= n <= rng[1]): continue
                if h == 119 and not (u["v"][0][0] <= n <= u["v"][-1][0]): continue
                hv = halves(t)
                if not hv:
                    problems.append(f"Vulgate {vp}:{n}{sub}: no '*'"); hv = (t, "")
                verses.append([f"{n}{sub}", encode(hv[0]), encode(hv[1])])
        vps = "–".join(str(vp) for vp, _ in vulgate_for(h))
        out.append({"vps": vps, "inc": re.sub(r"[,:;.!?]+$", "", " ".join(verses[0][1].replace("|", "").replace("'", "").split()[:3])), "v": verses})
    gloria = [["", encode("Glória Patri, et Fílio,"), encode("et Spirítui Sancto.")],
              ["", encode("Sicut erat in princípio, et nunc, et semper,"), encode("et in sǽcula sæculórum. Amen.")]]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// Generated by tools/build_vulgate.py — the Latin (Vulgate) psalter, syllabified, unit by unit. Do not edit by hand.\n")
        f.write("const VULGATE = " + json.dumps({"units": out, "gloria": gloria}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"{len(out)} units, {sum(len(u['v']) for u in out)} verses → {os.path.relpath(OUT)} ({os.path.getsize(OUT)//1024} KB)")
    print("problems:", problems[:20], len(problems))
    print("unmarked polysyllables:", len(UNMARKED), sorted(UNMARKED)[:60])

if __name__ == "__main__":
    main()
