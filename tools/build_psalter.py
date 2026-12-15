#!/usr/bin/env python3
"""Builds app/assets/psalter.js: the 1662 (Coverdale) psalter, split into syllables with stresses marked.

Text: Lynda M. Howell's transcription of the 1662 Book of Common Prayer (eskimo.com/~lhowell/bcp1662),
saved in tools/sources/p1.html … p5.html.
Stress and syllable counts: the CMU Pronouncing Dictionary (tools/sources/cmudict.dict, BSD licence).
Where syllable breaks go inside a word: pyphen's hyphenation patterns when they agree with the CMU count,
otherwise a simple vowel-group rule.

Output format, one string per half-verse: words separated by spaces, syllables by "|",
and a "'" before each stressed syllable, e.g. "'Bless|ed is the 'man".

Run with a Python that has pyphen:  python3 -m venv /tmp/v && /tmp/v/bin/pip install pyphen
                                     /tmp/v/bin/python tools/build_psalter.py
"""
import html, json, os, re, sys
from collections import Counter

import pyphen

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources")
OUT = os.path.join(HERE, "..", "app", "assets", "psalter.js")

# ---------------------------------------------------------------- the text
def clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()

CAPS_KEEP = {"LORD": "Lord", "GOD": "God"}

def first_verse(line):
    """'<strong><img alt="B">LESSED</strong> is the man…' → 'Blessed is the man…'"""
    m = re.search(r'<strong>\s*<img[^>]*alt="(\w)"[^>]*>(.*?)</strong>(.*)', line, re.S)
    letter, caps, rest = m.group(1), m.group(2), m.group(3)
    gap = caps[:1].isspace()                       # "O  LORD" and "I  WILL" are two words; "B LESSED" is one
    words = []
    for w in clean(caps).split(" "):
        core = re.sub(r"[^A-Z]", "", w)
        words.append(w.replace(core, CAPS_KEEP[core]) if core in CAPS_KEEP else w.lower())
    return clean(letter + (" " if gap else "") + " ".join(words) + rest)

def parse():
    units, days = [], []
    cur_day = None
    cur = None
    last_num = 0
    psalm_no = None
    for i in range(1, 6):
        text = open(os.path.join(SRC, f"p{i}.html"), encoding="latin-1").read()
        for line in text.split("\n"):
            d = re.search(r'<a name="Day(\d+)(E?)">', line)
            if d:
                cur_day = {"day": int(d.group(1)), "office": "E" if d.group(2) else "M", "units": []}
                days.append(cur_day)
                continue
            p = re.search(r'<a name="(\d+)">Psalm (\d+)\s*</a></strong>\.?\s*(?:<em>(.*?)</em>)?', line)
            if p:
                psalm_no = int(p.group(2))
                latin = clean(p.group(3) or "")
                cur = {"ps": psalm_no, "latin": latin, "verses": []}
                units.append(cur); cur_day["units"].append(len(units) - 1)
                last_num = 0
                continue
            s = re.search(r'^\s*(?:<p>)?\s*<center><em>(.*?)</em></center>', line)
            if s and psalm_no == 119:
                latin = clean(s.group(1))
                if cur["latin"] == "" and not cur["verses"]:
                    cur["latin"] = latin                       # Psalm 119's own heading line
                else:
                    cur = {"ps": 119, "latin": latin, "verses": []}
                    units.append(cur); cur_day["units"].append(len(units) - 1)
                continue
            if "<img" in line and "alt=" in line and "<strong>" in line and cur is not None and "buttons" not in line:
                cur["verses"].append([last_num + 1, first_verse(line)])
                last_num += 1
                continue
            v = re.match(r"^\s*(\d+)\.\s*(.*)$", line)
            if v and cur is not None:
                n = int(v.group(1))
                if n != last_num + 1:
                    sys.exit(f"verse numbering jumps at Psalm {cur['ps']}: {last_num} → {n}")
                cur["verses"].append([n, clean(v.group(2))])
                last_num = n
    return units, days

# ---------------------------------------------------------------- syllables and stress
CMU = {}
for line in open(os.path.join(SRC, "cmudict.dict"), encoding="utf-8"):
    w, *ph = line.split("#")[0].split()
    if "(" in w:
        continue                                   # first pronunciation only
    CMU[w] = [int(p[-1]) for p in ph if p[-1].isdigit()]

# short words that a chanter doesn't lean on: never the accent of a cadence
WEAK = set("""a an the and or nor but of to in on at by for from with as if so that than is am are art be was were been
hath have has had doth do did dost didst shall shalt will wilt should would may might can could must let i me my mine thou thee thy
thine he him his she her it its we us ye you your they them their who whom whose which what o not no yea
there then when where while both all such this these those""".split())

# words the CMU dictionary lacks or gets wrong for this text: syllables with the stressed one in capitals
OVERRIDE = {
    "sion": "SI|on", "shew": "SHEW", "shewed": "SHEWED", "shewest": "SHEW|est", "sheweth": "SHEW|eth",
    "leasing": "LEAS|ing", "unto": "UN|to", "upon": "u|PON", "amen": "A|MEN", "jesus": "JE|sus",
    "israel": "IS|ra|el", "jerusalem": "je|RU|sa|lem", "jacob": "JA|cob", "egypt": "E|gypt",
    "everlasting": "ev|er|LAST|ing", "evermore": "EV|er|more", "holy": "HO|ly", "ghost": "GHOST",
    "blessed": "BLESS|ed", "cursed": "CURS|ed", "learned": "LEARN|ed", "beloved": "be|LOV|ed",
    "heaven": "HEAV|en", "heavens": "HEAV|ens", "power": "POW|er", "flower": "FLOW|er",
    "selah": "SE|lah", "alway": "al|WAY", "hearken": "HEARK|en", "hearkened": "HEARK|ened", "hearkeneth": "HEARK|en|eth",
    "whoso": "WHO|so", "withal": "with|AL", "whereof": "where|OF", "whereunto": "where|UN|to", "wherewith": "where|WITH",
    "betimes": "be|TIMES", "holpen": "HOL|pen", "afore": "a|FORE", "aright": "a|RIGHT", "athirst": "a|THIRST",
    "insomuch": "in|so|MUCH", "peradventure": "per|ad|VEN|ture", "threescore": "THREE|score", "fourscore": "FOUR|score",
    "saith": "SAITH", "nought": "NOUGHT", "sware": "SWARE", "clave": "CLAVE", "forgat": "for|GAT", "slipt": "SLIPT",
    "shewing": "SHEW|ing", "morians": "MO|ri|ans", "cherubims": "CHER|u|bims", "cherubins": "CHER|u|bins",
    "basan": "BA|san", "libanus": "LI|ba|nus", "edom": "E|dom", "manasses": "ma|NAS|ses", "sichem": "SI|chem",
    "succoth": "SUC|coth", "sehon": "SE|hon", "zabulon": "ZAB|u|lon", "nephthali": "NEPH|tha|li", "tharsis": "THAR|sis",
    "melchisedech": "mel|CHIS|e|dech", "phinees": "PHIN|e|es", "ephrata": "EPH|ra|ta", "rahab": "RA|hab",
    "handywork": "HAND|y|work", "havock": "HAV|ock", "tabret": "TAB|ret", "cades": "CA|des", "zoan": "ZO|an",
    "sisera": "SIS|e|ra", "jabin": "JA|bin", "kison": "KI|son", "endor": "EN|dor", "oreb": "O|reb", "zeba": "ZE|ba",
    "salmana": "SAL|ma|na", "amalek": "AM|a|lek", "assur": "AS|sur", "gebal": "GE|bal", "mesech": "ME|sech",
    "dathan": "DA|than", "abiram": "a|BI|ram", "horeb": "HO|reb", "peor": "PE|or", "sirion": "SIR|i|on",
    "runagates": "RUN|a|gates", "conies": "CO|nies", "abjects": "AB|jects",
    "smote": "SMOTE", "smite": "SMITE", "smotest": "SMOT|est", "wroth": "WROTH", "froward": "FRO|ward",
    "reproof": "re|PROOF", "reprove": "re|PROVE", "reproved": "re|PROVED", "blaspheme": "blas|PHEME",
    "blasphemed": "blas|PHEMED", "blasphemer": "blas|PHEM|er", "defiled": "de|FILED", "undefiled": "un|de|FILED",
    "uttermost": "UT|ter|most", "nethermost": "NETH|er|most", "innocency": "IN|no|cen|cy", "sepulchre": "SEP|ul|chre",
    "vesture": "VES|ture", "sackcloth": "SACK|cloth", "footstool": "FOOT|stool", "noonday": "NOON|day",
    "whensoever": "when|so|EV|er", "discomfit": "dis|COM|fit", "miscarry": "mis|CAR|ry", "noisome": "NOI|some",
    "shawms": "SHAWMS", "fulness": "FUL|ness", "kinsmen": "KINS|men", "handmaid": "HAND|maid", "timbrels": "TIM|brels",
    "our": "OUR", "devour": "de|VOUR", "flour": "FLOUR",                                    # one syllable, as St Dunstan sings it (the dictionary says two)
    "potsherd": "POT|sherd", "whelp": "WHELP", "jah": "JAH", "zeb": "ZEB", "baal": "BA|al", "plenteous": "PLEN|te|ous",
}
# old spellings → the dictionary's
SPELLING = [(r"our(s?)$", r"or\1"), (r"our(able|ed|ing)$", r"or\1"), (r"ence(s?)$", r"ense\1"), (r"chre$", "cher"),
            (r"^intreat", "entreat"), (r"^stedfast", "steadfast"), (r"^stablish", "establish"), (r"^eqypt", "egypt")]

def stressed_part(parts):
    """the syllable written in capitals; a lone capital letter (the A of 'A|MEN') counts only if nothing longer is"""
    caps = [i for i, p in enumerate(parts) if p.isupper()]
    long = [i for i in caps if len(parts[i]) > 1]
    return (long or caps or [0])[0]

hyph = pyphen.Pyphen(lang="en_US")
VOW = "aeiouy"

def vowel_groups(w):
    """rough orthographic syllables: one per vowel group, silent final e dropped"""
    lw = w.lower()
    groups = [m.span() for m in re.finditer(r"[aeiouy]+", lw)]
    if lw.startswith("y") and groups and groups[0][0] == 0 and len(lw) > 1 and lw[1] in VOW:
        groups[0] = (1, groups[0][1])
    if len(groups) > 1 and re.search(r"[^aeiouy]e$", lw) and not re.search(r"[^aeiouy]le$", lw):
        groups.pop()
    return groups

ONSETS = set("bl br cl cr dr fl fr gl gr pl pr sc sk sl sm sn sp st sw tr tw th sh ch ph wh qu str spr scr thr shr".split())

def split_by_groups(w, n):
    lw = w.lower()
    g = vowel_groups(w)
    while len(g) > n and len(g) > 1:                # too many: merge the last two (e.g. "-ed" that isn't sounded)
        a, b = g[-2], g[-1]; g[-2:] = [(a[0], b[1])]
    while len(g) < n:                               # too few: split the longest vowel run (be|ing, I|sra|el)
        k = max(range(len(g)), key=lambda i: g[i][1] - g[i][0])
        a, b = g[k]
        if b - a < 2:
            break
        g[k:k + 1] = [(a, a + 1), (a + 1, b)]
    if len(g) <= 1:
        return [w]
    cuts = []
    for (a1, b1), (a2, b2) in zip(g, g[1:]):
        cons = lw[b1:a2]
        if len(cons) <= 1:
            cut = b1
        elif cons[-2:] in ONSETS or cons[-3:] in ONSETS:
            cut = a2 - (3 if cons[-3:] in ONSETS and len(cons) > 3 else 2)
            cut = max(cut, b1)
        else:
            cut = a2 - 1
        if lw[cut - 1:cut + 1] == "ck":
            cut += 1
        cuts.append(cut)
    out, prev = [], 0
    for c in cuts:
        out.append(w[prev:c]); prev = c
    out.append(w[prev:])
    return [s for s in out if s]

def split(w, n):
    if n <= 1:
        return [w]
    h = hyph.inserted(w).split("-")
    if len(h) == n:
        return h
    return split_by_groups(w, n)

UNKNOWN = Counter()

# endings with the syllables they add ("-ed" usually adds none in this book: walked, compassed)
SUFFIXES = [("nesses", 2), ("ness", 1), ("fully", 2), ("lessly", 2), ("less", 1), ("ful", 1), ("ings", 1), ("ing", 1),
            ("eth", 1), ("edst", 1), ("est", 1), ("st", 0), ("ly", 1), ("ers", 1), ("er", 1), ("es", 0), ("s", 0),
            ("ed", 0), ("d", 0), ("en", 1)]

def known(w):
    for a, b in SPELLING:
        w2 = re.sub(a, b, w)
        if w2 != w and w2 in CMU and w not in CMU:
            w = w2
            break
    if w in CMU:
        s = CMU[w]
        return len(s), (s.index(1) if 1 in s else (s.index(2) if 2 in s else 0))
    if w in OVERRIDE:
        parts = OVERRIDE[w].split("|")
        return len(parts), stressed_part(parts)
    return None

def lookup_quiet(w):
    """one level of ending-stripping, without recording a miss"""
    for suf, extra in SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            base = w[:-len(suf)]
            for b in (base, base + "e", base[:-1] + "y" if base.endswith("i") else None):
                r = b and known(b)
                if r:
                    return r[0] + extra, r[1]
    return None

def lookup(core):
    """→ (number of syllables, index of the stressed syllable, or None)"""
    lc = core.lower()
    if lc in OVERRIDE:
        parts = OVERRIDE[lc].split("|")
        st = stressed_part(parts)
        return parts, st
    lc = lc.strip("'")
    if lc.endswith("'s"):
        lc = lc[:-2]
    r = known(lc)
    if r:
        return r
    # take off endings and prefixes until the dictionary knows the stem: heavi|ness, un|right|eous, walk|eth
    for suf, extra in SUFFIXES:
        if lc.endswith(suf) and len(lc) - len(suf) >= 2:
            base = lc[:-len(suf)]
            for b in (base, base + "e", base[:-1] + "y" if base.endswith("i") else None,
                      base[:-1] if len(base) > 2 and base[-1] == base[-2] else None):
                r = b and (known(b) or lookup_quiet(b))
                if r:
                    add = extra + (1 if suf == "ed" and re.search(r"[td]$", b) else 0) \
                                + (1 if suf == "es" and re.search(r"(s|x|z|ch|sh|c|g)$", b) else 0)
                    return r[0] + add, r[1]
    for pre in ("un", "dis", "in", "be", "a", "for", "with", "where", "there", "over", "out", "up", "fore"):
        if lc.startswith(pre) and len(lc) - len(pre) >= 3:
            r = known(lc[len(pre):]) or lookup_quiet(lc[len(pre):])
            if r:
                npre = 1
                st = r[1] + npre if pre in ("un", "dis", "in", "be", "a", "for", "with") else 0
                return r[0] + npre, st
    UNKNOWN[lc] += 1
    # general English rule: -tion and friends stress the syllable before; long words the third from the end
    n = max(1, len(vowel_groups(core)))
    if n <= 2:
        return n, 0
    if re.search(r"(tion|sion|cian|tial|cial|tious|cious)s?$", lc):
        return n, n - 2
    return n, n - 3

def word_syllables(word):
    """'righteousness;' → [['right', True], ['eous', False], ['ness;', False]]"""
    m = re.match(r"^([^A-Za-z]*)([A-Za-z']+(?:-[A-Za-z']+)*)([^A-Za-z]*)$", word)
    if not m:
        return [[word, False]]
    pre, core, post = m.groups()
    parts = core.split("-")
    sylls = []
    for pi, part in enumerate(parts):
        res = lookup(part)
        if isinstance(res[0], list):           # override gives the split itself
            pieces = res[0]
            # keep the word's own capitalisation
            out, pos = [], 0
            for p in pieces:
                out.append(part[pos:pos + len(p)]); pos += len(p)
            pieces, st = out, res[1]
        else:
            n, st = res
            pieces = split(part, n)
            if len(pieces) != n:
                st = min(st, len(pieces) - 1)
        weak = len(pieces) == 1 and part.lower() in WEAK
        for i, p in enumerate(pieces):
            stressed = (i == st) and not weak and (pi == 0 or len(parts) == 1)
            sylls.append([p, stressed])
        if pi < len(parts) - 1:
            sylls[-1][0] += "-"
    sylls[0][0] = pre + sylls[0][0]
    sylls[-1][0] += post
    return sylls

def encode(half, mediation=False):
    words = []
    ws = [w for w in half.split(" ") if w]
    for wi, w in enumerate(ws):
        ss = word_syllables(w)
        if mediation and wi == len(ws) - 1 and re.sub(r"[^a-z]", "", w.lower()) == "not":
            ss[0][1] = True                              # "thou hearest NOT": St Dunstan stresses it before the colon
        words.append("|".join(("'" if st else "") + t for t, st in ss))
    return " ".join(words)

def main():
    units, days = parse()
    nps = sorted(set(u["ps"] for u in units))
    assert nps == list(range(1, 151)), "missing psalms"
    assert len(days) == 60, f"expected 60 offices, got {len(days)}"
    problems = []
    out_units = []
    for u in units:
        vs = []
        for n, t in u["verses"]:
            halves = re.split(r"\s*:\s+|\s+:\s*|(?<=[a-z]):(?=\s)", t, maxsplit=1)
            if len(halves) != 2:
                # a few verses have the colon without spaces
                halves = t.split(":", 1)
            if len(halves) != 2:
                halves = re.split(r"\s*;\s*", t, maxsplit=1)   # the source has ";" for ":" in a few verses
                if len(halves) == 2:
                    problems.append(f"Ps {u['ps']}:{n}: no colon, split at the first ';'")
            if len(halves) != 2:
                problems.append(f"Ps {u['ps']}:{n} has no colon: {t}")
                halves = [t, ""]
            vs.append([n, encode(halves[0].strip(), True), encode(halves[1].strip())])
        out_units.append({"ps": u["ps"], "latin": u["latin"], "v": vs})
    gloria = [[0, encode("Glory be to the Father, and to the Son"), encode("and to the Holy Ghost;")],
              [0, encode("As it was in the beginning, is now, and ever shall be"), encode("world without end. Amen.")]]
    data = {"units": out_units, "days": [[d["day"], d["office"], d["units"]] for d in days], "gloria": gloria}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// Generated by tools/build_psalter.py — the 1662 psalter, syllabified. Do not edit by hand.\n")
        f.write("const PSALTER = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"{len(out_units)} units, {sum(len(u['v']) for u in out_units)} verses → {os.path.relpath(OUT)} ({os.path.getsize(OUT)//1024} KB)")
    for p in problems:
        print("  !", p)
    if "-v" in sys.argv:
        print("not in dictionary:", ", ".join(f"{w}×{c}" for w, c in UNKNOWN.most_common()))

if __name__ == "__main__":
    main()
