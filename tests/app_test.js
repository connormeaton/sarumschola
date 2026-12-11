// Checks for Sarum Schola (run: node tests/app_test.js; add --browser to also drive the page in headless Chrome)
const fs = require("fs"), path = require("path");
const A = path.join(__dirname, "..", "app", "assets");
const C = require(path.join(A, "chant.js"));
eval(fs.readFileSync(path.join(A, "psalter.js"), "utf8").replace("const PSALTER", "global.PSALTER"));

let failures = 0;
const check = (label, ok) => { console.log(`${ok ? "ok  " : "FAIL"} ${label}`); if (!ok) failures++; };
const L = "abcdefghijklm";
// "lack(j) noth(h) ing.(g.)" — each syllable with its notes, flats as b, dots as .
const show = syl => syl.map(s => s.t + "(" + s.notes.map(n => (n.flat ? "b" : "") + L[n.p] + (n.mora ? "." : "")).join("") + ")").join(" ");
const unit = ps => PSALTER.units.find(u => u.ps === ps);

// ---- the text
check("150 psalms, Psalm 119 in 22 parts (171 units)", PSALTER.units.length === 171 && PSALTER.units.filter(u => u.ps === 119).length === 22);
check("60 offices: days 1–30, morning and evening", PSALTER.days.length === 60 && PSALTER.days[59][0] === 30 && PSALTER.days[59][1] === "E");
const read = PSALTER.days.flatMap(d => d[2]);
check("every unit is read exactly once a month, in order", read.length === 171 && read.every((u, i) => u === i));
const d11e = PSALTER.days.find(d => d[0] === 11 && d[1] === "E")[2].map(u => PSALTER.units[u].ps);
check("Day 11 Evening Prayer is Psalms 59, 60, 61", d11e.join() === "59,60,61");
const p119 = PSALTER.units.filter(u => u.ps === 119);
check("Psalm 119 parts run 1–8 … 169–176", p119[0].v[0][0] === 1 && p119[21].v[7][0] === 176 && p119.every((u, i) => u.v[0][0] === i * 8 + 1));
check("Ps 1:1 opens 'Blessed is the man' (drop capital rejoined)", unit(1).v[0][1].replace(/['|]/g, "").startsWith("Blessed is the man"));
check("Ps 6:1 opens 'O Lord, rebuke me not'", unit(6).v[0][1].replace(/['|]/g, "").startsWith("O Lord, rebuke me not"));
check("every verse has two halves", PSALTER.units.every(u => u.v.every(v => v[1] && v[2])));
const sy = C.syllables(unit(23).v[0][2]);
check("syllables and stresses: 'there-fore can I 'lack 'noth-ing", sy.map(s => (s.stress ? "'" : "") + s.t).join(" ") === "'there fore can I 'lack 'noth ing.");

// ---- pointing
const p = (ps, v, tone, end, inton = true) => C.pointVerse(unit(ps).v[v - 1], inton && v === 1 ? 0 : 1, tone, end);
let x = p(23, 1, "8", "G");
check("Tone VIII mediant: The(g) Lord(h) is(j) my(j) shep(k) herd(j.)", show(x.med) === "The(g) Lord(h) is(j) my(j) shep(k) herd(j.)");
check("Tone VIII G ending: … can(j) I(i) lack(j) noth(h) ing.(g.)", show(x.term).endsWith("can(j) I(i) lack(j) noth(h) ing.(g.)"));
x = p(23, 3, "8", "G");
check("a stressed last syllable takes the falling notes together: sake.(hg.)", show(x.term).endsWith("his(i) Name's(j) sake.(hg.)"));
check("no intonation after the first verse", x.med[0].notes[0].p === L.indexOf("j"));
x = p(1, 2, "1", "D");
check("Tone I: B-flat on the first accent, the flat shown once", x.med.some(s => s.notes.some(n => n.flat && n.sign)));
check("Tone I D on a stressed last word: night.(ghgfed.) — virga, falling diamonds, dotted", show(x.term).endsWith("night.(ghgfed.)") && x.term.at(-1).notes.slice(2).map(n => n.sh).join("") === "vddd");
x = p(23, 1, "1", "D");
check("short first verse keeps the whole intonation: The(f) Lord(gh)", show(x.med).startsWith("The(f) Lord(gh)"));
x = p(130, 1, "4", "E");
check("Tone IV E: three preparatory notes before the accent", show(x.term) === "Lord,(g) hear(h) my(ih) voice.(gfe.)");
x = p(114, 1, "per", "D");
check("Tonus peregrinus for In exitu Israel, with its B-flat intonation", C.defaultTone(114)[0] === "per" && show(x.med).startsWith("When(hbi)"));
// every tone and ending on every verse: no syllable without a note, notes stay on the staff
let empty = 0, lo = 99, hi = 0, n = 0;
for (const t of C.TONE_ORDER) for (const e of Object.keys(C.TONES[t].ends))
  for (const u of PSALTER.units.concat([{ v: PSALTER.gloria }]))
    C.pointPsalm(u.v, t, e).forEach(v => [v.med, v.term].forEach(h => h.forEach(s => {
      n++; if (!s.notes.length) empty++;
      s.notes.forEach(q => { lo = Math.min(lo, q.p); hi = Math.max(hi, q.p); });
    })));
check(`all ${n} syllables, every tone and ending, get notes`, empty === 0);
check("every note sits between c and l (drawn without ledger lines)", lo >= 2 && hi <= 10);

// ---- pitch and timing
check("C clef on line 4: j is middle C, h is A below", C.midiOf(L.indexOf("j"), "c4") === 60 && C.midiOf(L.indexOf("h"), "c4") === 57);
check("F clef on line 3: h is F below middle C", C.midiOf(L.indexOf("h"), "f3") === 53);
check("C clef on line 3, i flat is B-flat", C.midiOf(L.indexOf("i"), "c4", true) === 58);
check("reciting notes: Tone VIII on C, Tone I on A, Tone II on F", C.tenorMidi("8") === 60 && C.tenorMidi("1") === 57 && C.tenorMidi("2") === 53);
const P = C.pointPsalm(unit(23).v, "8", "G"), tl = C.timeline(P);
const syl = P.reduce((a, v) => a + v.med.length + v.term.length, 0);
check("one event per note, in time order", tl.ev.length >= syl && tl.ev.every((e, i) => i === 0 || e.t > tl.ev[i - 1].t));
const lastOfV1 = tl.ev.filter(e => e.v === 0).pop();
check("final note of a verse is held (dotted) and followed by a breath", lastOfV1.d > 1.5 && tl.ev.find(e => e.v === 1).t > lastOfV1.t + lastOfV1.d + 1);
check("starting from verse 4 begins at verse 4", C.timeline(P, 3).ev[0].v === 3);

async function browser() {
  const { launch, sleep } = require("./browser.js");
  const b = await launch();
  try {
    await b.open("file://" + path.join(A, "index.html"));
    check("home: today's two offices and 150 psalm buttons", await b.eval(`document.querySelectorAll("#today .office").length === 2 && document.querySelectorAll("#grid button").length === 150`));
    await b.eval(`document.querySelector('[data-ps="23"]').click()`);
    await sleep(400);
    check("tapping 23 opens Psalm 23", await b.eval(`document.body.classList.contains("psalm") && $("pTitle").textContent === "Psalm 23"`));
    check("six verses plus the Gloria, each with its clef", await b.eval(`document.querySelectorAll(".verse").length === 8 && [...document.querySelectorAll(".verse")].every(v => getComputedStyle(v).backgroundImage.includes("svg"))`));
    await b.eval(`document.querySelector('.verse[data-verse="2"]').click()`);
    await sleep(900);
    check("tapping verse 3 sings from verse 3, lighting syllable and note", await b.eval(`playing && document.querySelector(".syl.on")?.dataset.v === "2" && !!document.querySelector(".n.on")`));
    const a = await b.eval(`cursor.s`); await sleep(700); const c = await b.eval(`cursor.s`);
    check("the highlight moves on as it sings", c > a);
    await b.eval(`$("playBtn").click()`);
    check("pause stops and clears the highlight", await b.eval(`!playing && !document.querySelector(".n.on")`));
    await b.eval(`$("tonePill").click(); document.querySelector('.chip[data-t="2"]').click()`);
    check("choosing Tone II re-renders with the F clef, and is remembered", await b.eval(`$("tonePill").textContent.startsWith("Tone II") && document.querySelector(".verse").className.includes("clef-f3") && JSON.parse(localStorage.sarumschola).tones[cfg.last.unit][0] === "2"`));
    await b.eval(`$("tonePill").click(); document.querySelector('.chip[data-t="8"][data-e="G"]').click()`);
    await b.eval(`$("setBtn").click(); $("gloriaSw").click()`);
    check("turning the Gloria off leaves six verses", await b.eval(`document.querySelectorAll(".verse").length === 6`));
    await b.eval(`$("gloriaSw").click(); closeSheets()`);
    check("Android back: closes nothing open → leaves the psalm", await b.eval(`handleBack() && !document.body.classList.contains("psalm")`));
    await b.eval(`document.querySelector('[data-office]').click()`); await sleep(300);
    check("an office opens its first psalm with 'n of m'", await b.eval(`/· 1 of \\d/.test($("pCtx").textContent)`));
    check("no script errors", b.errors.length === 0);
    if (b.errors.length) console.log(b.errors);
  } finally { b.close(); }
}

(async () => {
  if (process.argv.includes("--browser")) await browser();
  console.log(failures ? `\n${failures} failed` : "\nall passed");
  process.exit(failures ? 1 : 0);
})();
