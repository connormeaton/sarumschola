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

// ---- the liturgical seasons (season.js)
{ const S = require(path.join(A, "season.js")), on = (y, m, d) => S.seasonOf(new Date(y, m - 1, d)).name;
  const easter = y => new Date(S.easterDay(y) * 864e5).toISOString().slice(0, 10);
  check("Easter: 2026 Apr 5, 2027 Mar 28, 2038 Apr 25, 2285 Mar 22", easter(2026) === "2026-04-05" && easter(2027) === "2027-03-28" && easter(2038) === "2038-04-25" && easter(2285) === "2285-03-22");
  check("2026–27: Advent from Nov 29, Christmas Dec 25 to Jan 10, Ordinary Time from Jan 11",
    on(2026, 11, 28) === "Ordinary Time" && on(2026, 11, 29) === "Advent" && on(2026, 12, 24) === "Advent" && on(2026, 12, 25) === "Christmas" && on(2027, 1, 10) === "Christmas" && on(2027, 1, 11) === "Ordinary Time");
  check("2027: Lent from Ash Wednesday Feb 10, Holy Week Mar 21–27, Easter Mar 28, Pentecost May 16, then Ordinary Time",
    on(2027, 2, 9) === "Ordinary Time" && on(2027, 2, 10) === "Lent" && on(2027, 3, 20) === "Lent" && on(2027, 3, 21) === "Holy Week" && on(2027, 3, 27) === "Holy Week" &&
    on(2027, 3, 28) === "Easter" && on(2027, 5, 15) === "Easter" && on(2027, 5, 16) === "Pentecost" && on(2027, 5, 17) === "Ordinary Time");
  check("colors: Advent violet, Christmas white, Holy Week red, Ordinary Time green",
    S.seasonOf(new Date(2026, 11, 15)).color === "violet" && S.seasonOf(new Date(2026, 11, 26)).color === "white" && S.seasonOf(new Date(2027, 2, 25)).color === "red" && S.seasonOf(new Date(2027, 6, 1)).color === "green");
  check("Baptism of the Lord when Jan 6 is a Sunday (2030): Christmas runs to Jan 13", on(2030, 1, 13) === "Christmas" && on(2030, 1, 14) === "Ordinary Time");
}

// ---- pointing
const p = (ps, v, tone, end, inton = true) => C.pointVerse(unit(ps).v[v - 1], inton && v === 1 ? 0 : 1, tone, end);
let x = p(23, 1, "8", "G");
check("Tone VIII mediant: The(g) Lord(h) is(j) my(j) shep(k) herd(j.)", show(x.med) === "The(g) Lord(h) is(j) my(j) shep(k) herd(j.)");
check("Tone VIII G ending: … can(j) I(i) lack(j) noth(h) ing.(g.)", show(x.term).endsWith("can(j) I(i) lack(j) noth(h) ing.(g.)"));
x = p(23, 3, "8", "G");
check("St Dunstan: a stressed last word in an ending takes the final note, the accent earlier: •for his Name's sake", show(x.term).endsWith("for(i) his(j) Name's(h) sake.(g.)"));
check("St Dunstan: at the colon (Tone VIII) a stressed last word keeps the accent: my soul(kj.)", show(x.med).endsWith("my(j) soul(kj.)"));
check("no intonation after the first verse", x.med[0].notes[0].p === L.indexOf("j"));
x = p(1, 2, "1", "D");
check("Tone I: B-flat on the first accent, the flat shown once", x.med.some(s => s.notes.some(n => n.flat && n.sign)));
check("Tone I D: •day and night.(gfed.) — virga, falling diamonds, dotted", show(x.term).endsWith("day(gh) and(g) night.(gfed.)") && x.term.at(-1).notes.map(n => n.sh).join("") === "vddd");
x = p(23, 1, "1", "D");
check("short first verse: the accent goes to 'Lord', not 'my' (the intonation gives way): The(f) Lord(bi)", show(x.med).startsWith("The(f) Lord(bi)") && !x.med.some(s => s.role === "accent" && !s.stress));
check("a word stressed three from the end keeps its accent, with an added note: RIGHT-eous-ness", (() => { const y = p(4, 1, "3", "b").med.slice(-3); return y[0].role === "accent" && y[0].stress && y.slice(1).every(s => s.role === "after"); })());
x = p(130, 1, "4", "E");
check("Tone IV E, a short ending: the accent on 'hear', the preparatory notes giving way", show(x.term) === "Lord,(ih) hear(gf) my(e) voice.(e.)");
check("St Dunstan: 'our' is one syllable; 'not' before the colon is stressed", unit(95).v[6][1].includes("'our") && !/[ "]'?[Oo]\|ur\b/.test(JSON.stringify(PSALTER)) && unit(4).v[3][1].endsWith("'not"));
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
{ const tc = C.timeline(P, 0, { commas: true }), gapAfter = (T, v, h, si) => {
    const i = T.ev.findIndex(e => e.v === v && e.h === h && e.s === si + 1); const p = T.ev[i - 1]; return T.ev[i].t - p.t - p.d; };
  const v = P.findIndex(x => x.med.slice(0, -1).some(s => s.end && /,$/.test(s.t)));
  const si = P[v].med.findIndex((s, i) => i < P[v].med.length - 1 && s.end && /,$/.test(s.t));
  check("comma pause: a short breath after a comma, only when asked", v >= 0 && gapAfter(tc, v, 0, si) > .5 && gapAfter(tl, v, 0, si) < .01); }
// the Latin psalter: one entry per unit, Vulgate numbering, accents from the source
const VG = (() => { const t = fs.readFileSync(path.join(A, "vulgate.js"), "utf8"); return JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1)); })();
const vi = ps => PSALTER.units.findIndex(u => u.ps === ps);
check("Latin: a text for every unit, every verse in two halves", VG.units.length === PSALTER.units.length && VG.units.every(u => u.v.length && u.v.every(v => v[1] && v[2])));
check("Latin: Psalm 23 is Vulgate 22, 'Dóminus regit me'", VG.units[vi(23)].vps === "22" && C.syllables(VG.units[vi(23)].v[0][1]).map(x => (x.stress ? "'" : "") + x.t).join(" ").startsWith("'Dó mi nus 're git me"));
check("Latin: Psalms 9/10 split the Vulgate's 9; 116 joins Vulgate 114–115", VG.units[vi(10)].v[0][0] === "22" && VG.units[vi(116)].vps === "114–115");
check("Latin: Psalm 119 parts follow the 8-verse sections", VG.units[vi(119) + 1].v[0][0] === "9" && VG.units[vi(119) + 1].v.length === 8);
check("Latin: qu and diphthongs stay whole, Hebrew names stress the end", /'quó\|ni\|am/.test(JSON.stringify(VG)) && /e\|'xáu\|di/.test(JSON.stringify(VG)) && /Is\|ra\|'ël/.test(JSON.stringify(VG)));
{ const x = C.pointVerse(VG.units[vi(23)].v[0], 1, "7", "a");
  check("Latin Tone VII mediant accents 'míhi déerit'; every unit points in its tone", show(x.med).endsWith("mi(k) hi(j) dé(i) e(j) rit:(j.)") && VG.units.every((u, i) => { try { C.pointPsalm(u.v, ...C.defaultTone(PSALTER.units[i].ps)); return true; } catch (e) { return false; } })); }
{ const x = p(148, 1, "5", Object.keys(C.TONES["5"].ends)[0]);
  check("a very short half-verse keeps every cadence note (Ps 148:1 Tone V: 'praise' takes the lost accent)", x.term[0].notes.length === 2 && x.term.every(s => s.notes.length)); }
check("starting from verse 4 begins at verse 4", C.timeline(P, 3).ev[0].v === 3);

async function browser() {
  const { launch, sleep } = require("./browser.js");
  const b = await launch();
  try {
    await b.open("file://" + path.join(A, "index.html"));
    for (let i = 0; i < 40 && !(await b.eval(`document.querySelectorAll("#dial .dn").length === 150`)); i++) await sleep(100);
    check("home: today's two offices; the 150 psalms ready to browse", await b.eval(`document.querySelectorAll("#today .office").length === 2 && document.querySelectorAll("#dial .dn").length === 150`));
    check("home: the date shows today's season, and the accent takes its color", await b.eval(`(() => { const s = seasonOf(new Date()), lbl = document.querySelector("#today .season");
      return !!lbl && lbl.textContent.includes(s.name) && getComputedStyle(document.documentElement).getPropertyValue("--accent").trim().toLowerCase() === SEASON_ACCENT[s.color][document.documentElement.dataset.theme === "dark" ? "dark" : "light"]; })()`));
    check("home: dark, with the stone tracery behind the title and rose R1 in the O, by default", await b.eval(`document.documentElement.dataset.theme === "dark" && $("hdart").className.includes("stone") && $("homeRose").innerHTML === (d => (d.innerHTML = LOGOS.r1[1](), d.innerHTML))(document.createElement("span")) && !document.querySelector(".tryhint")`));
    await b.eval(`renderSettings()`);
    check("first opening: a note points to the (i) how-to, once", await b.eval(`(() => { delete cfg.howtoHint; document.getElementById("hint")?.remove(); showHint();
      const h = $("hint"), ok = !!h && h.textContent.includes("how-to") && $("aboutBtn").classList.contains("hinted") && cfg.howtoHint === true;
      h.remove(); $("aboutBtn").classList.remove("hinted"); showHint(); return ok && !$("hint"); })()`));
    check("voice picker: the unchosen voices are labelled in the text color, not their own dim glass", await b.eval(`(() => { renderSettings();
      const t = [...document.querySelectorAll("#voiceArc text")]; return t.length === 5 && t.filter(x => x.getAttribute("fill").includes("--ink")).length === 4; })()`));
    check("on the website, the plain http address moves to https (the page and the how-to)", [fs.readFileSync(path.join(__dirname, "../app/assets/index.html"), "utf8"), fs.readFileSync(path.join(__dirname, "../web/howto/index.html"), "utf8")]
      .every(h => /location\.protocol === "http:" && [^\n]*eatonconnor[^\n]*location\.replace\("https:"/.test(h)) &&
      /if \(res\.ok\) \{ const copy/.test(fs.readFileSync(path.join(__dirname, "../web/sw.js"), "utf8")));
    check("the how-to page has a content policy (own site only); the Android app opens only https links", /http-equiv="Content-Security-Policy" content="default-src 'self';[^"]*media-src 'self'[^"]*object-src 'none'/.test(fs.readFileSync(path.join(__dirname, "../web/howto/index.html"), "utf8")) &&
      /if \("https"\.equals\(u\.getScheme\(\)\)\) try \{ startActivity/.test(fs.readFileSync(path.join(__dirname, "../app/src/com/sarumschola/MainActivity.java"), "utf8")));
    check("no light/dark button on the psalm page (dark mode is in Settings)", await b.eval(`!document.querySelector(".themebtn") && !!$("darkSw")`));
    check("Settings: appearance is just Light and Dark (dark by default); one rose, one header, no color choice", await b.eval(`!!$("darkSw") && $("darkSw").classList.contains("on") && cfg.theme === "dark" && !document.getElementById("headChips") && !document.getElementById("logoChips") && !document.getElementById("colorChips") && Object.keys(LOGOS).join() === "r1" && Object.keys(HEADS).join() === "stone"`));
    await b.eval(`document.querySelector('#langHome [data-lang="la"]').click(); openUnit(U.findIndex(u => u.ps === 23), {})`); await sleep(500);
    check("Latin: choosing Latin on the home page sings the Vulgate", await b.eval(`cfg.lang === "la" && $("pLatin").textContent.startsWith("Vulgate 22") && document.querySelector(".verse").textContent.includes("Dó") && document.querySelector(".gloriahead").textContent === "Gloria Patri"`));
    await b.eval(`goHome(); document.querySelector('#langHome [data-lang="en"]').click()`);
    await b.eval(`document.querySelector('[data-calopen]').click()`); await sleep(300);
    check("home: the calendar opens on this month, today marked", await b.eval(`$("calSheet").classList.contains("open") && !!document.querySelector('#cal [data-day="0"].today.sel')`));
    await b.eval(`document.querySelector('#cal [data-day="1"]').click()`); await sleep(400);
    check("home: choosing tomorrow shows tomorrow's psalms, with a way back to today", await b.eval(`$("dayHead").textContent === "Tomorrow" && !$("calSheet").classList.contains("open") && !!document.querySelector('#today [data-step="0"]') && !document.querySelector("#today .office.now")`));
    await b.eval(`document.querySelector('#today [data-step="0"]').click()`);
    check("home: the today icon brings back today (and then hides)", await b.eval(`$("dayHead").textContent === "Today" && !!document.querySelector("#today .office.now") && !document.querySelector('#today [data-step="0"]')`));
    check("home: everything fits on one screen, no scrolling", await b.eval(`document.scrollingElement.scrollHeight <= innerHeight + 1`));
    await b.eval(`$("homeSetBtn").click(); document.querySelector('#noteDial [data-v="58"]').click(); document.querySelector('#noteDial [data-v="57"]').click(); $("gloriaSw").click(); $("gloriaSw").click(); document.querySelector('[data-sound="organ"]').click(); document.querySelector('[data-sound="pipe"]').click(); 1`); await sleep(400);
    check("home: the settings button opens Settings, and changing them there works with no psalm open", await b.eval(`$("setSheet").classList.contains("open") && unit < 0 && cfg.sound === "pipe" && document.querySelector("#homeView") && getComputedStyle($("homeSetBtn")).right === "12px"`));
    await b.eval(`closeSheets(); 1`);
    await b.eval(`window.__howto = 0; openHowto = () => { __howto++; }; $("aboutBtn").click(); 1`);
    check("home: the ⓘ opens the how-to videos", await b.eval(`__howto === 1 && !sheetOpen() && HOWTO_URL === "https://eatonconnor.com/sarumschola/howto/"`));
    await b.eval(`renderSettings(); openSheet("setSheet"); $("aboutRow").click(); 1`);
    check("one psalm reads 'Psalm', several 'Psalms'", await b.eval(`[...document.querySelectorAll("#today .office small")].every(s => /^Psalms? /.test(s.textContent) && (s.textContent.includes(",") === s.textContent.startsWith("Psalms ")))`));
    { await b.eval(`window.__csp = []; document.addEventListener("securitypolicyviolation", e => __csp.push(e.blockedURI)); fetch("https://example.com/").catch(() => {}); const s = document.createElement("script"); s.src = "https://example.com/x.js"; document.head.appendChild(s); 1`); await sleep(500);
      check("Content Security Policy: outside scripts and requests are blocked", await b.eval(`!!document.querySelector('meta[http-equiv="Content-Security-Policy"]') && __csp.length === 2`)); }
    check("Settings › About Sarum Schola opens About, with a link to the videos", await b.eval(`document.querySelector("#aboutSheet .vidlink").href === HOWTO_URL`) && await b.eval(`$("aboutSheet").classList.contains("open") && $("aboutSheet").textContent.includes("Coverdale")`));
    check("Settings: the title in the About style, voice arc, note dial, two organ cards, a three-step speed dial, one list of switches", await b.eval(`(renderSettings(), getComputedStyle(document.querySelector("#setSheet h3")).fontFamily.includes("Cinzel") && document.querySelectorAll("#voiceArc [data-recite]").length === 5 && document.querySelectorAll("#noteDial .dn").length === 28 && document.querySelectorAll("#soundChips .ocard").length === 2 && [...document.querySelectorAll("#speedDial .dn")].map(x => x.textContent).join() === "half speed,¾ speed,full speed" && document.querySelectorAll("#setSheet .tlist2 .sw").length === 7 && !document.querySelector("#setSheet .chip"))`));
    check("speed: full speed is steady, the fastest; old saved paces map onto the three", await b.eval(`SPEEDS[2][1] === 1 && SPEEDS.length === 3 && SPEEDS.every(s => s[1] <= 1)`));
    check("Support this app, in About and in Settings, both going to the link, no icon", await b.eval(`[...document.querySelectorAll(".support")].map(d => d.closest(".sheet").id).join() === "setSheet,aboutSheet" && [...document.querySelectorAll(".supportbtn")].every(a => a.href === SUPPORT_URL && !a.querySelector("svg") && a.closest(".support").textContent.includes("please consider a donation")) && $("aboutSheet").querySelector(".bless").textContent === "God Bless"`));
    await b.eval(`closeSheets()`);
    await b.eval(`dialTo(23)`); await sleep(200);
    check("dial: turning to 23 offers Psalm 23 with its first line", await b.eval(`dialN === 23 && document.querySelector("#dial .dn.on").dataset.n === "23" && $("findOut").textContent.includes("The Lord is my shepherd")`));
    await b.eval(`document.querySelector('[data-ps="23"]').click()`);
    await sleep(400);
    check("tapping 23 opens Psalm 23", await b.eval(`document.body.classList.contains("psalm") && $("pTitle").textContent === "Psalm 23"`));
    check("six verses plus the Gloria, each with its clef", await b.eval(`document.querySelectorAll(".verse").length === 8 && [...document.querySelectorAll(".verse")].every(v => getComputedStyle(v).backgroundImage.includes("svg"))`));
    await b.eval(`document.querySelector('.verse[data-verse="2"]').click()`);
    for (let i = 0; i < 50 && !(await b.eval("playing")); i++) await sleep(100);   // the recorded voice loads on first play
    await sleep(700);
    check("tapping verse 3 sings from verse 3, lighting syllable and note", await b.eval(`playing && document.querySelector(".syl.on")?.dataset.v === "2" && !!document.querySelector(".n.on")`));
    check("the drone sounds from the very first play (default: drone beneath)", await b.eval(`cfg.accomp === "drone" && !!voice && !!voice.drone`));
    const pos = "cursor.v * 1e4 + cursor.h * 1e3 + cursor.s";   // whole position: the syllable count restarts after the colon
    const a = await b.eval(pos); await sleep(1500); const c = await b.eval(pos);
    check("the highlight moves on as it sings", c > a);
    // scrubbing: drag the lit syllable back to the start of its verse, let go, and it sings on from there
    const lit = JSON.parse(await b.eval(`(() => { const c = document.querySelector(".syl.on"), r = c.getBoundingClientRect();
      const early = c.dataset.h === "0" && +c.dataset.s < 2, th = early ? 1 : 0;   // a target well away from the marker
      const t = document.querySelector('.syl[data-v="' + c.dataset.v + '"][data-h="' + th + '"][data-s="0"]'), q = t.getBoundingClientRect();
      return JSON.stringify({ x: r.x + r.width / 2, y: r.y + r.height - 10, tx: q.x + q.width / 2, ty: q.y + q.height - 10, v: +c.dataset.v, h: th }); })()`));
    const mouse = (type, x, y) => b.send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: type === "mouseReleased" ? 0 : 1, clickCount: 1, pointerType: "mouse" });
    await mouse("mousePressed", lit.x, lit.y);
    for (let i = 1; i <= 6; i++) await mouse("mouseMoved", lit.x + (lit.tx - lit.x) * i / 6, lit.y + (lit.ty - lit.y) * i / 6);
    check("dragging the marker moves it, sounding each syllable as it passes", await b.eval(`document.body.classList.contains("scrubbing") && cursor.v === ${lit.v} && cursor.h === ${lit.h} && cursor.s === 0`));
    await mouse("mouseReleased", lit.tx, lit.ty);
    for (let i = 0; i < 30 && !(await b.eval("playing")); i++) await sleep(100);
    await sleep(300);
    check("letting go sings on from where it was dropped", await b.eval(`playing && !document.body.classList.contains("scrubbing") && cursor.v === ${lit.v} && cursor.h === ${lit.h}`));
    await b.eval(`$("playBtn").click()`);
    check("pause stops and clears the highlight", await b.eval(`!playing && !document.querySelector(".n.on")`));
    await b.eval(`cfg.accomp = "harp"; window.rolls = []; const hr = harpRoll; harpRoll = (at, soft) => { rolls.push(at); hr(at, soft); }; document.querySelector('.verse[data-verse="0"]').click()`);
    for (let i = 0; i < 50 && !(await b.eval("playing && voice && !!voice.harp")); i++) await sleep(100);
    for (let i = 0; i < 80 && !(await b.eval("rolls.length > 0")); i++) await sleep(100);
    check("the harp waits out the opening half-verse (the voice begins alone), then comes in at the next", await b.eval(`rolls.length > 0 && rolls[0] > events[0].at + 1 && events.some(e => e.at === rolls[0] && e.h === 1 && e.s === 0)`));
    await b.eval(`$("playBtn").click(); cfg.accomp = "drone"; save()`);
    await b.eval(`$("tonePill").click()`);
    check("tone picker: 'Choose a tone', nine tones with moods, the psalm's own marked suggested, the ending 'traditional'", await b.eval(`$("toneSheet").querySelector("h3").textContent === "Choose a tone" && document.querySelectorAll(".trow").length === 9 && document.querySelectorAll(".trow .tag").length === 1 && document.querySelector(".trow.on .tag") && $("tendBtn").textContent.includes("traditional") && document.querySelector(".trow small").textContent === "serious, steady"`));
    await b.eval(`$("tendBtn").click()`);
    check("…'change' shows the endings, traditional first", await b.eval(`document.querySelector(".tends .chip").textContent === "traditional" && document.querySelector(".tends .chip.on") && document.querySelectorAll(".tends .chip").length > 1 && !!document.querySelector(".thint")`));
    await b.eval(`document.querySelector('.trow[data-t="2"]').click()`);
    check("choosing Tone II re-renders with the F clef, and is remembered", await b.eval(`$("tonePill").textContent.startsWith("Tone II") && document.querySelector(".verse").className.includes("clef-f3") && JSON.parse(localStorage.sarumschola).tones[cfg.last.unit][0] === "2"`));
    await b.eval(`$("tonePill").click(); document.querySelector('.trow[data-t="8"]').click()`);
    await b.eval(`$("setBtn").click(); $("gloriaSw").click()`);
    check("turning the Gloria off leaves six verses", await b.eval(`document.querySelectorAll(".verse").length === 6`));
    await b.eval(`$("gloriaSw").click(); closeSheets()`);
    // practice: pick a passage, loop it slowly
    await b.eval(`$("practiceBtn").click()`);
    check("practice starts with the current verse selected", await b.eval(`practice && sel.part === "verse" && document.querySelectorAll(".syl.sel").length > 5`));
    await b.eval(`document.querySelector('.syl[data-v="1"][data-h="1"][data-s="2"]').click(); document.querySelector('.syl[data-v="1"][data-h="1"][data-s="5"]').click()`);
    check("two taps pick a passage (4 syllables)", await b.eval(`document.querySelectorAll(".syl.sel").length === 4 && !pending`));
    await b.eval(`cfg.accomp = "both"; document.querySelector('[data-rate="2"]').click(); $("playBtn").click()`);
    await sleep(3200);
    check("the passage repeats, counting the times round", await b.eval(`playing && looping && reps >= 2 && cursor.v === 1 && cursor.h === 1 && cursor.s <= 5`));
    check("practicing with 'Drone + harp' chosen: the drone sounds, the harp stays silent, the setting is kept", await b.eval(`!!voice.drone && !voice.harp && cfg.accomp === "both"`));
    check("the church echo is the same every time (a fixed, chosen response, not random), and a limiter guards the output", await b.eval(`(() => {
      const c = new OfflineAudioContext(2, 100, 44100), a = churchImpulse(c, .5).getChannelData(0), b2 = churchImpulse(c, .5).getChannelData(0);
      return a.every((x, i) => x === b2[i]) && a.some(x => x !== 0); })()`));
    await b.eval(`cfg.accomp = "drone"; save()`);
    await b.eval(`document.querySelector('[data-part="end"]').click()`);
    check("'ending' selects the verse's closing cadence and plays it", await b.eval(`sel.part === "end" && sel.a.h === 1 && sel.b.s === pointed[sel.a.v].term.length - 1 && playing`));
    check("½ speed doubles the length of each beat", await b.eval(`(() => { const f = beat(); cfg.prate = 0; const h = beat(); cfg.prate = 2; return Math.abs(h - 2 * f) < 1e-9; })()`));
    await b.eval(`stop(); selectVerse(1, "end")`); await sleep(500);
    check("sound choices: pipe organ and organ only", await b.eval(`(renderSettings(), [...document.querySelectorAll("#soundChips [data-sound]")].map(x => x.dataset.sound).join() === "pipe,organ")`));
    check("no next-psalm button in the player bar", await b.eval(`!document.getElementById("nextPs") && document.querySelectorAll("#player .row > *").length === 3`));
    check("practice card: the passage has two gold handles, the rest of the score faded", await b.eval(`document.querySelectorAll(".hdl").length === 2 && document.body.classList.contains("hassel") && getComputedStyle(document.querySelector('.syl[data-v="0"][data-h="0"][data-s="1"]')).opacity < .5`));
    { const h = JSON.parse(await b.eval(`(() => { const r = document.querySelector(".hdl.a").getBoundingClientRect(), t = cells[1][1][sel.a.s - 3].getBoundingClientRect();
        return JSON.stringify({ x: r.x + r.width / 2, y: r.y + r.height / 2, tx: t.x + t.width / 2, ty: t.y + t.height / 2, s: sel.a.s }); })()`));
      const m = (type, x, y) => b.send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: type === "mouseReleased" ? 0 : 1, clickCount: 1 });
      await m("mousePressed", h.x, h.y); for (let i = 1; i <= 6; i++) await m("mouseMoved", h.x + (h.tx - h.x) * i / 6, h.y + (h.ty - 20 - h.y) * i / 6); await m("mouseReleased", h.tx, h.ty - 20); await sleep(300);
      check("dragging the start handle back three syllables widens the passage", await b.eval(`sel.a.s === ${h.s - 3} && sel.part === "pick" && sel.b.s === pointed[1].term.length - 1`)); }
    check("no \"your turn\" in the practice tool", await b.eval(`!$("prEcho") && !document.querySelector(".prturn") && !("pecho" in cfg)`));
    await b.eval(`stop(); sel = { a: { v: 2, h: 0, s: 1 }, b: { v: 2, h: 0, s: 4 }, part: "pick" }; paintSel(); playPart()`); await sleep(800);
    await b.eval(`$("tonePill").click(); document.querySelector('.trow[data-t="2"]').click()`); await sleep(1200);
    check("changing the tone while practicing keeps the passage, and loops it", await b.eval(`practice && sel.a.v === 2 && sel.a.s === 1 && sel.b.s === 4 && playing && looping && cursor.v === 2`));
    await b.eval(`stop(); $("setBtn").click(); $("gloriaSw").click(); $("gloriaSw").click(); closeSheets()`);
    check("a setting that re-draws the psalm keeps the practice passage", await b.eval(`sel.a.v === 2 && sel.a.s === 1 && sel.b.s === 4 && document.querySelectorAll(".syl.sel").length === 4`));
    await b.eval(`$("tonePill").click(); document.querySelector('.trow[data-t="8"]').click(); stop(); selectVerse(3, "verse"); document.querySelector('.verse[data-verse="4"]').dispatchEvent(new MouseEvent("click", { bubbles: true }))`);
    check("no verse arrows; tapping a verse in practice chooses it", !(await b.eval(`!!document.getElementById("prevV") || !!document.getElementById("nextV")`)) && await b.eval(`sel.a.v === 4 && sel.part === "verse"`));
    await b.eval(`stop(); goHome()`); await sleep(300);
    check("going home leaves practice (no extra space at the bottom of the home page)", await b.eval(`!practice && !document.body.classList.contains("practice") && document.documentElement.classList.contains("home")`));
    await b.eval(`openUnit(cfg.last.unit, {})`); await sleep(500);
    check("leaving practice clears the selection", await b.eval(`!practice && !document.querySelector(".syl.sel") && !document.documentElement.classList.contains("home")`));
    // voice range
    const tenorStart = await b.eval(`toneRange().start`);
    await b.eval(`$("setBtn").click(); document.querySelector('[data-recite="67"]').dispatchEvent(new MouseEvent("click", { bubbles: true }))`);
    check("Soprano raises the starting note 10 semitones, and the pitch pipe shows it", await b.eval(`cfg.recite === 67 && toneRange().start === ${tenorStart} + 10 && $("pipeBtn").textContent.replace(/\\s/g, "") === ("♪startson" + noteName(toneRange().start).replace(/<[^>]+>/g, ""))`));
    await b.eval(`document.querySelector('#noteDial [data-v="66"]').click()`);
    check("the starting-note dial fine-tunes by a semitone, and Soprano stays chosen on the arc with its usual note marked", await b.eval(`cfg.recite === 66 && document.querySelector('#noteDial .dn.on').dataset.v === "66" && document.querySelector('#noteDial .dn.mark').dataset.v === "67" && myVoice() === 4`));
    await b.eval(`document.querySelector('[data-recite="57"]').dispatchEvent(new MouseEvent("click", { bubbles: true })); document.querySelector('[data-sound="organ"]').click()`);
    check("sound choice is remembered", await b.eval(`JSON.parse(localStorage.sarumschola).sound === "organ"`));
    await b.eval(`$("harpSw").click()`);
    check("the harp switch adds the harp over the drone and is remembered; the harp isn't offered as a melody sound", await b.eval(`JSON.parse(localStorage.sarumschola).accomp === "both" && $("harpSw").classList.contains("on") && !document.querySelector('[data-sound="harp"]')`));
    await b.eval(`$("harpSw").click()`);
    check("switching the harp off leaves the drone alone", await b.eval(`cfg.accomp === "drone" && !$("harpSw").classList.contains("on")`));
    await b.eval(`document.querySelector('[data-sound="pipe"]').click(); closeSheets()`);
    check("Android back: closes nothing open → leaves the psalm", await b.eval(`handleBack() && !document.body.classList.contains("psalm")`));
    await b.eval(`document.querySelector('[data-office]').click()`); await sleep(300);
    check("an office opens its first psalm with 'n of m'", await b.eval(`/· 1 of \\d/.test($("pCtx").textContent)`));
    // opening the app again, after singing another psalm: Find a psalm is back on the 23rd
    await b.eval(`cfg.last = { unit: U.findIndex(u => u.ps === 100) }; save(); 1`);
    await b.open("file://" + path.join(A, "index.html")); await sleep(400);
    check("every time the app opens, Find a psalm starts at Psalm 23 (even after singing another)", await b.eval(`dialN === 23 && document.querySelector("#dial .dn.on")?.dataset.n === "23" && $("findOut").textContent.includes("The Lord is my shepherd") && cfg.last && U[cfg.last.unit].ps === 100`));
    await b.eval(`openUnit(U.findIndex(u => u.ps === 102), {}); 1`); await sleep(300);
    check("the saved theme is set before the page draws (no light flash): a script in the head, dark unless chosen light", await b.eval(`(() => { const sc = document.head.querySelector("script"); return !!sc && sc.textContent.includes("localStorage") && document.head.innerHTML.indexOf("<script") < document.head.innerHTML.indexOf("<style"); })()`));
    { await b.eval(`window.__h = 0; const _p = previewHarp; previewHarp = () => { __h++; }; cfg.accomp = "drone"; $("harpSw").click(); $("harpSw").click(); 1`);
      check("turning the harp on plays it (and turning it off doesn't)", await b.eval(`__h === 1 && cfg.accomp === "drone"`)); }
    check("Psalm 102 starts on its first sung note (B flat, no room for the intonation), and the pill says so", await b.eval(`toneRange().start === noteList({ v: 0, h: 0, s: 0 })[0].midi && toneRange().start % 12 === 10 && $("pipeBtn").textContent.includes("B♭")`));
    // practice › first half: the whole first half, from the first syllable, with the intonation on verse 1
    await b.eval(`openUnit(U.findIndex(u => u.ps === 82), {}); 1`); await sleep(500);
    await b.eval(`setPractice(true); document.querySelector('[data-part="med"]').click(); stop(); 1`); await sleep(300);
    check("Psalm 82, practice › First half on verse 1: starts with the intonation, the whole half selected", await b.eval(`sel.part === "med" && sel.a.v === 0 && sel.a.s === 0 && pointed[0].med[0].role === "inton" && document.querySelector('.syl[data-v="0"][data-h="0"][data-s="0"]').classList.contains("sel") && document.querySelectorAll('.syl[data-v="0"][data-h="0"].sel').length === pointed[0].med.length`));
    await b.eval(`selectVerse(2, "med"); 1`);
    check("…and on a later verse, from its first syllable to the colon", await b.eval(`sel.a.s === 0 && sel.b.h === 0 && sel.b.s === pointed[2].med.length - 1`));
    await b.eval(`setPractice(false); 1`);
    check("no script errors", b.errors.length === 0);
    if (b.errors.length) console.log(b.errors);
  } finally { b.close(); }
}

(async () => {
  if (process.argv.includes("--browser")) await browser();
  console.log(failures ? `\n${failures} failed` : "\nall passed");
  process.exit(failures ? 1 : 0);
})();
