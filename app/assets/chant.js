// Sarum Schola chant engine: the Gregorian psalm tones, fitted to the pointed 1662 psalter.
// No DOM here, so tests can load it in node.
//
// Tone formulas are from Benjamin Bloomfield's jgabc (github.com/bbloomf/jgabc, public domain / Unlicense),
// written in GABC: letters a–m are staff positions (a lowest); the clef says which line is C (or F).
//   'x  an accented note: it lands on a stressed syllable
//   xr  an "open" note: it takes as many syllables as fall there, or none (the reciting note is one)
//   gh  two or more letters: a neume, several notes sung to one syllable
//   ix  a flat sign on that line or space (ixi = B-flat, then the note)
//   gvFED  a virga with falling diamonds (climacus);  .  a dotted (lengthened) final note
// The notes before the first open note are the intonation, sung on the first verse only.

const TONES = {
  "1":   { name: "I",   clef: "c4", med: "f gh hr 'ixi hr 'g hr h.",
           ends: { D: "hr g f 'gh gr gvFED.", D2: "hr g f gr 'gf d.", f: "hr g f 'gh gr gf..", g: "hr g f 'gh gr g.",
                   g2: "hr g f 'g gr ghg.", g3: "hr g f 'g gr g.", a: "hr g f 'g hr h.", a2: "hr g f 'g gr gh..", a3: "hr g f 'gh gr gh.." } },
  "2":   { name: "II",  clef: "f3", med: "e f hr 'i hr h.", ends: { D: "hr g 'e fr f." } },
  "3":   { name: "III", clef: "c4", med: "g hj jr 'k jr jr 'ih j.",
           ends: { b: "jr h 'j jr i.", a: "jr h 'j jr ih..", a2: "jr ji hi 'h gr gh..", g: "jr ji hi 'h gr g.", g2: "jr h j i 'h gr g." } },
  "4":   { name: "IV",  clef: "c4", med: "h gh hr g h 'i hr h.", ends: { g: "hr 'h gr g.", E: "hr g h ih gr 'gf e." } },
  "4a":  { name: "IV",  clef: "c3", med: "i hi ir h i 'j ir i.", note: "transposed",
           ends: { c: "ir 'i hr h.", A: "ir h i j 'h fr f.", "A*": "ir h i j 'h fr fg..", d: "ir h i j 'h ir i." } },
  "5":   { name: "V",   clef: "c3", med: "d f hr 'i hr h.", ends: { a: "hr 'i gr 'h fr f." } },
  "6":   { name: "VI",  clef: "c4", med: "f gh hr 'ixi hr 'g hr h.", ends: { F: "hr f gh 'g fr f." } },
  "7":   { name: "VII", clef: "c3", med: "hg hi ir 'k jr 'i jr j.",
           ends: { a: "ir 'j ir 'h hr gf..", b: "ir 'j ir 'h hr g.", c: "ir 'j ir 'h hr gh..", c2: "ir 'j ir 'h hr ih..", d: "ir 'j ir 'h hr gi.." } },
  "8":   { name: "VIII", clef: "c4", med: "g h jr 'k jr j.", ends: { G: "jr i j 'h gr g.", "G*": "jr i j 'h gr gh..", c: "jr h j 'k jr j." } },
  "per": { name: "Peregrinus", clef: "c4", med: "ixhi hr g ixi h 'g fr f.", ends: { D: "gr d 'f fr ed.." } },
};
const TONE_ORDER = ["1", "2", "3", "4", "4a", "5", "6", "7", "8", "per"];
const toneLabel = (t, e) => (t === "per" ? "Tonus peregrinus" : `Tone ${TONES[t].name}`) + (Object.keys(TONES[t].ends).length > 1 || t === "per" ? ` ${e}` : "");

// a reasonable default for each psalm, rotating through the modes; In exitu Israel keeps its own tone
const ROTATION = [["8", "G"], ["1", "g"], ["2", "D"], ["5", "a"], ["4", "E"], ["6", "F"], ["7", "a"], ["3", "b"]];
function defaultTone(ps) {
  if (ps === 114) return ["per", "D"];
  return ROTATION[(ps - 1) % ROTATION.length];
}

// ---------- reading GABC ----------
const POS = "abcdefghijklm";
function parseNotes(s) {
  // → [{p, sh: "p"|"v"|"d", sign}] — sign: a flat drawn before this note's line or space
  const out = [];
  let flatAt = null;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i], nx = s[i + 1];
    const p = POS.indexOf(ch.toLowerCase());
    if (p < 0) continue;
    if (nx === "x") { flatAt = p; i++; continue; }          // flat sign, not a note
    if (nx === "y") { i++; continue; }                       // natural sign
    const n = { p, sh: ch === ch.toUpperCase() ? "d" : (nx === "v" ? "v" : "p") };
    if (flatAt === p) { n.sign = true; flatAt = null; }
    out.push(n);
    if (nx === "v") i++;
  }
  return out;
}
function parseTone(str) {
  return str.trim().split(/\s+/).map(tok => {
    const m = tok.match(/^(')?([a-mA-Mxyv]+?)(r?)(\.{0,2})$/);
    if (!m) throw new Error("bad tone token " + tok);
    return { accent: !!m[1], notes: parseNotes(m[2]), open: m[3] === "r", mora: m[4].length };
  });
}
// split a formula into intonation, reciting note and cadence
const formulas = {};
function formula(str) {
  if (formulas[str]) return formulas[str];
  const toks = parseTone(str);
  const t = toks.findIndex(x => x.open);
  return formulas[str] = { inton: toks.slice(0, t), tenor: toks[t], cad: toks.slice(t + 1) };
}

// ---------- the pointed text ----------
// "'Bless|ed is the 'man" → [{t:"Bless", stress:true, end:false}, {t:"ed", end:true}, …]
function syllables(half) {
  const out = [];
  half.split(" ").filter(Boolean).forEach(word => {
    const parts = word.split("|");
    parts.forEach((s, i) => {
      const stress = s[0] === "'";
      out.push({ t: stress ? s.slice(1) : s, stress, end: i === parts.length - 1 });
    });
  });
  return out;
}

const copyNotes = (tok, last) => tok.notes.map((n, i) => Object.assign({}, n, { mora: last && i >= tok.notes.length - tok.mora }));

// Fit one half-verse to a formula. Work back from the end: each accented note looks for the nearest stressed
// syllable; open notes take up the syllables in between; plain notes take exactly one syllable each.
// soften: a stressed one-syllable last word is sung on the final note, the accent going earlier ("from the
// •face of the earth"), as the St Dunstan Psalter (1917) points it: "ending" does so where the ending has notes before
// its accent, "always" in any case.
function point(half, str, withIntonation, soften) {
  let syl = typeof half === "string" ? syllables(half) : half;
  const f = formula(str);
  const n = syl.length, notesOf = new Array(n).fill(null), role = new Array(n).fill("tenor");
  const assign = (i, tok, r) => { notesOf[i] = copyNotes(tok, true); role[i] = r; };
  // accent groups: an accented note and the notes after it
  const groups = [], pre = [];
  let g = null;
  f.cad.forEach(tok => {
    if (tok.accent) { g = { acc: tok, tail: [] }; groups.push(g); }
    else if (g) g.tail.push(tok);
    else pre.push(tok);
  });
  const last = syl[syl.length - 1], lg = groups[groups.length - 1];
  // a word stressed on its last syllable (a-BOUT, A-MEN) where the accent's notes and the ending's would all pile onto
  // that one syllable (Tone I's falling ending): the accent goes back a word too, "world without END. A-men."
  const pile = lg && soften && pre.length && lg.acc.notes.length + lg.tail.filter(t => !t.open).reduce((a, t) => a + t.notes.length, 0) > 4;
  if (last && last.stress && (syl.length === 1 || syl[syl.length - 2].end || pile) && (soften === "always" || (soften === "ending" && pre.length)))
    syl = syl.map((x, i) => i === syl.length - 1 ? Object.assign({}, x, { stress: false }) : x);
  // on the first verse, keep the cadence's accents off the intonation's syllables (if the half is long enough)
  const lo = withIntonation ? Math.min(f.inton.length, Math.max(0, n - 1 - groups.length)) : 0;
  let pos = n - 1, gi = groups.length - 1;
  for (; gi >= 0 && pos >= 0; gi--) {
    const { acc, tail } = groups[gi];
    let A = pos;
    while (A >= lo && !syl[A].stress) A--;
    const fixed = tail.filter(t => !t.open).length;
    if (A < lo) {
      // no stress clear of the intonation: rather than accent a weak word, take a stressed syllable from the
      // intonation (it is shortened); only with none at all does the accent sit a fixed distance from the end
      let B = A; while (B >= 0 && !syl[B].stress) B--;
      A = B >= 0 && B >= pos - fixed - 3 ? B : Math.min(pos, Math.max(lo, pos - fixed));
    }
    // nothing after the accent can stretch: it sits a fixed distance from the end, except for a word stressed
    // one syllable further back (WA-ter-side, RIGHT-eous-ness), whose extra syllable takes an added note
    const dactyl = A === pos - fixed - 1 && fixed > 0;
    if (!tail.some(t => t.open) && !dactyl) A = Math.max(A, pos - fixed);
    assign(A, acc, "accent");
    const avail = pos - A;                      // syllables after the accent
    if (avail >= fixed) {
      let k = A + 1, extra = avail - fixed;
      if (extra && !tail.some(t => t.open)) { for (; extra > 0; extra--, k++) assign(k, { ...tail[0], mora: 0 }, "after"); }   // the added note
      tail.forEach(tok => {
        if (tok.open) { for (; extra > 0; extra--, k++) assign(k, tok, "after"); extra = 0; }
        else assign(k++, tok, "after");
      });
    } else {
      // too few syllables (a stressed last word, "the Lord"): the leftover notes join the accent's syllable
      const fx = tail.filter(t => !t.open);
      const merged = fx.slice(0, fixed - avail), placed = fx.slice(fixed - avail);
      merged.forEach(tok => {
        const add = copyNotes(tok, true), cur = notesOf[A];
        cur.forEach(x => x.mora = false);
        if (cur.length && add.length && cur[cur.length - 1].p === add[0].p && !add[0].sign) add.shift();
        notesOf[A] = cur.concat(add);
      });
      placed.forEach((tok, i) => assign(A + 1 + i, tok, "after"));
    }
    pos = A - 1;
  }
  // a very short half-verse ("praise him in the height"): accents left over when the syllables ran out are
  // sung on the first syllable, so no notes of the cadence are lost
  if (gi >= 0 && n && notesOf[0]) {
    let add = [];
    groups.slice(0, gi + 1).forEach(({ acc, tail }) => [acc, ...tail.filter(t => !t.open)].forEach(tok => add = add.concat(copyNotes(tok, false))));
    const cur = notesOf[0];
    if (add.length && cur.length && add[add.length - 1].p === cur[0].p && !cur[0].sign) add.pop();
    notesOf[0] = add.concat(cur);
  }
  for (let i = pre.length - 1; i >= 0 && pos >= 0; i--) {
    if (pre[i].open) continue;
    assign(pos--, pre[i], "prep");
  }
  const cadStart = pos + 1;
  let k = 0;
  if (withIntonation) f.inton.forEach(tok => { if (k < cadStart) assign(k++, tok, "inton"); });
  for (; k < cadStart; k++) { notesOf[k] = copyNotes(f.tenor, false); role[k] = "tenor"; }
  for (let i = 0; i < n; i++) if (!notesOf[i]) { notesOf[i] = copyNotes(f.tenor, false); role[i] = "tenor"; }   // never leave a syllable without a note
  // a flat holds for the rest of the half-verse
  let flat = new Set();
  notesOf.forEach(ns => ns && ns.forEach(x => { if (x.sign) flat.add(x.p); if (flat.has(x.p)) x.flat = true; }));
  // only the last syllable's dots count (open notes copied from a dotted token don't get them)
  notesOf.forEach((ns, i) => { if (i < n - 1) ns.forEach(x => x.mora = false); });
  return syl.map((s, i) => Object.assign({}, s, { notes: notesOf[i] || [], role: role[i] }));
}

// ---------- pitch ----------
const SCALE = [0, 2, 4, 5, 7, 9, 11];
// MIDI note for a staff position under a clef ("c4" → C on the fourth line is middle C; "f3" → F below it)
function midiOf(p, clef, flat) {
  const line = +clef[1], ref = 1 + 2 * line, refDeg = clef[0] === "c" ? 0 : 3, refMidi = clef[0] === "c" ? 60 : 53;
  const d = p - ref, deg = ((refDeg + d) % 7 + 7) % 7, oct = Math.floor((refDeg + d) / 7);
  return refMidi - SCALE[refDeg] + 12 * oct + SCALE[deg] - (flat ? 1 : 0);
}
const tenorMidi = tone => { const f = formula(TONES[tone].med); return midiOf(f.tenor.notes[0].p, TONES[tone].clef); };

// ---------- a whole psalm ----------
// verses: [[number, firstHalf, secondHalf], …] → [{n, med:[syl], term:[syl]}]
function pointVerse(v, i, tone, ending, opts = {}) {
  const T = TONES[tone], end = T.ends[ending] || Object.values(T.ends)[0];
  // St Dunstan: Tones III and VI let a stressed last word fall on the final note at the colon too; Tone V does it in its ending
  return { n: v[0], gloria: !!v.gloria, med: point(v[1], T.med, i === 0 && opts.intonation !== false, tone === "3" || tone === "6" ? "always" : null),
           term: point(v[2], end, false, tone === "5" ? "always" : "ending") };
}
function pointPsalm(verses, tone, ending, opts = {}) {
  return verses.map((v, i) => pointVerse(v, i, tone, ending, opts));
}

// The order of sounds: one event per note, with start time and length in beats.
// A syllable is one beat; notes of a neume each take a beat, so the pulse stays even; cadences broaden a little; a dotted note is held double;
// a breath at the asterisk and between verses; optionally a short one at punctuation.
function timeline(pointed, from = 0, { commas = false } = {}) {
  const ev = [];
  let t = 0;
  for (let v = from; v < pointed.length; v++) {
    ["med", "term"].forEach((h, hi) => {
      pointed[v][h].forEach((s, si) => {
        const k = s.notes.length;
        s.notes.forEach((x, ni) => {
          let d = k > 1 ? 1 : (s.stress ? 1.12 : 1);
          if (s.role && s.role !== "tenor" && s.role !== "inton") d *= 1.1;   // the cadence is sung a touch broader
          if (x.mora) d *= 1.9;
          ev.push({ v, h: hi, s: si, n: ni, p: x.p, flat: !!x.flat, t, d, first: ni === 0 });
          t += d;
        });
        // a small lift at punctuation inside the half-verse (a comma; a little more at ; . ! ?)
        if (commas && s.end && si < pointed[v][h].length - 1) { const m = /([,;.!?])\W*$/.exec(s.t); if (m) t += m[1] === "," ? 0.9 : 1.2; }
      });
      t += hi === 0 ? 1.8 : 2.2;               // a full pause at the colon (about two syllables); a breath after the verse
    });
  }
  return { ev, length: t };
}

if (typeof module !== "undefined") module.exports = { TONES, TONE_ORDER, toneLabel, defaultTone, parseNotes, parseTone, formula, syllables, point, midiOf, tenorMidi, pointVerse, pointPsalm, timeline };
