#!/usr/bin/env python3
"""Packs real solo singers, singing one straight (vibrato-free) vowel, into app/assets/samples/<name>.js.

Source: VocalSet: A Singing Voice Dataset (Julia Wilkins, Prem Seetharaman, Alison Wahl, Bryan Pardo, 2018),
https://doi.org/10.5281/zenodo.1442513 , licensed Creative Commons Attribution 4.0
(https://creativecommons.org/licenses/by/4.0/). 20 trained singers recorded every exercise in several
techniques; these use only the "straight" technique (sung on purpose without vibrato): the long tones
(three held notes of ~2-4 s per vowel) and the arpeggios and slow scales (notes of ~0.6-1 s) that fill the
gaps between them. The derived <name>.js files are modified (retuned, lengthened, levelled; see below) and
shared under the same CC BY 4.0 licence; credit "VocalSet (Wilkins et al. 2018), CC BY 4.0".

Each voice (see VOICES) is one singer on one vowel. One note every three semitones from C2 (MIDI 36) to A5
(81), as in tools/build_samples.py. Notes inside the singer's range come from the nearest recorded note,
moved at most ~4 semitones by pitch-synchronous overlap-add (PSOLA: each glottal pulse is cut out and
re-spaced, so the vowel's formants -- the singer's mouth -- stay where they were and the voice does not
turn into a chipmunk or a giant). The same step pins the pitch to equal temperament (A=440), removes the
slow drift a held note has while keeping the voice's own cycle-to-cycle irregularity, and lengthens the
note to 3.1 s by looping its steady middle, cross-fading cycle by cycle (waveforms lined up) into the cycles
before the loop, so there is no seam, dip or click. Notes far outside the range (marked "far" in the build
log) are moved further by Rubber Band's formant-preserving pitch shifter (brew install rubberband; built
with 2.0.2), as a voice nobody would choose for that range. Then a slow gain follows the level so nothing
swells or fades; 50 Hz high-pass, mono, RMS-normalized, 96 kbps MP3, saved as JavaScript (base64) so they
load from file:// inside the Android app. The app skips the first 0.3 s and loops the rest: every note is
steady from its start.

    python3 tools/build_solo.py                     # every voice; downloads the 8 recordings it needs (~7 MB)
    python3 tools/build_solo.py solo_female         # just one
    VOCALSET=PATH python3 tools/build_solo.py       # PATH = a folder holding the VocalSet .wav files already

The recordings are read straight out of the 2 GB VocalSet11.zip on Zenodo with HTTP range requests, so only
the needed files are downloaded; each is checked against its SHA-256 below. Needs ffmpeg and rubberband.
"""
import array, base64, hashlib, json, math, os, shutil, struct, subprocess, sys, tempfile, urllib.request, zlib

ZIP_URL = "https://zenodo.org/api/records/1442513/files/VocalSet11.zip/content"
ZIP_SIZE = 2077243579                     # md5 0c09396242f946e7111ad7d8fc649b81 (as published on Zenodo)
RATE, SECONDS, TARGET_RMS_DB, KBPS = 44100, 3.1, -18.0, 96
KEEP = range(36, 82, 3)
PSOLA_MAX = 4.2                           # semitones; further than this, Rubber Band does the rest
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "assets", "samples")

# Per voice: the recorded notes used, each as the steady stretch (seconds) of one held note in one file:
# {nominal MIDI: (file, start, end, sung MIDI note, roughly)}. Every kept note is made from the recorded one
# nearest in pitch.
VOICES = {
    "solo_female": dict(
        about="Solo soprano (VocalSet singer f6), straight tone, vowel 'ah'",
        notes={
            60: ("f6_long_straight_a.wav", 0.70, 2.30, 60.4),
            63: ("f6_arpeggios_straight_a.wav", 5.90, 6.60, 64.4),
            66: ("f6_arpeggios_straight_a.wav", 4.90, 5.58, 67.4),
            72: ("f6_long_straight_a.wav", 3.10, 4.80, 72.2),
            78: ("f6_long_straight_a.wav", 5.20, 6.85, 77.4),
        }),
    "solo_female_oh": dict(
        about="Solo mezzo-soprano (VocalSet singer f8), straight tone, vowel 'oh'",
        notes={
            60: ("f8_long_straight_o.wav", 1.00, 3.85, 60.3),
            63: ("f8_arpeggios_straight_o.wav", 1.55, 2.20, 63.5),
            66: ("f8_arpeggios_straight_o.wav", 4.50, 5.20, 66.6),
            72: ("f8_long_straight_o.wav", 4.90, 8.10, 72.3),
            78: ("f8_long_straight_o.wav", 9.10, 12.40, 77.4),
        }),
    "solo_male": dict(
        about="Solo baritone (VocalSet singer m6), straight tone, vowel 'oh'",
        notes={
            48: ("m6_long_straight_o.wav", 0.85, 3.00, 48.4),
            52: ("m6_arpeggios_straight_o.wav", 1.38, 1.98, 52.5),
            55: ("m6_arpeggios_straight_o.wav", 2.27, 2.85, 55.8),
            60: ("m6_long_straight_o.wav", 4.70, 7.60, 60.3),
            65: ("m6_long_straight_o.wav", 9.75, 11.65, 65.2),
        }),
    "solo_tenor": dict(
        about="Solo tenor (VocalSet singer m3), straight tone, vowel 'ah'",
        notes={
            48: ("m3_scales_straight_a.wav", 16.35, 17.55, 47.3),
            51: ("m3_scales_straight_a.wav", 14.30, 14.98, 51.4),
            54: ("m3_scales_straight_a.wav", 12.40, 13.00, 54.2),
            57: ("m3_scales_straight_a.wav", 5.48, 6.18, 56.6),
            60: ("m3_long_straight_a.wav", 6.28, 7.20, 59.6),
            66: ("m3_long_straight_a.wav", 8.85, 11.20, 64.8),
        }),
}

SHA256 = {                                # of the .wav files inside VocalSet11.zip
    "f6_arpeggios_straight_a.wav": "50aeb12dd4cc3ae0ec15148a8fd13d135af5bf8aac5c1ef2811e2b133a60a49b",
    "f6_long_straight_a.wav": "3df1274d60014e38960eb59b21ac4bb2b56613275ec52cfbe0f3ffd4772cde1b",
    "f8_arpeggios_straight_o.wav": "fffd8c4e5837f268a4681ea05386a8fe621e1096d1418eada3c38a47e29ec577",
    "f8_long_straight_o.wav": "b6d43196be34dcd31116c16f7a48e97808b37962c970d47d8099c2268331b0d7",
    "m3_long_straight_a.wav": "0220658c4ac8b96392c2bbcc3348fa757ed6264185610d31daef87ec0399cf4f",
    "m3_scales_straight_a.wav": "f26165afe9d1589a3b08c20e615929d6ecee249850769a5b366ec9936bb9c2c3",
    "m6_arpeggios_straight_o.wav": "f213cd854e486fe4998cdee687f32273b053b127fff59add6b7ba4a1e63b662b",
    "m6_long_straight_o.wav": "d505f58c882791179bb7d2733db1c787d3b977f98e38b87fba052d60e7233bce",
}

# ---------------------------------------------------------------------------------------------- download

def remote_zip_members(names, folder):
    """Fetch `names` out of the remote VocalSet zip with HTTP range requests (central directory, then each file)."""
    def get(a, b):
        req = urllib.request.Request(ZIP_URL, headers={"Range": "bytes=%d-%d" % (a, b), "User-Agent": "build_solo"})
        with urllib.request.urlopen(req) as r:
            data = r.read()
        assert len(data) == b - a + 1, "range request not honoured"
        return data
    tail = get(ZIP_SIZE - 65536, ZIP_SIZE - 1)
    i = tail.rfind(b"PK\x06\x06")
    cd_size, cd_off = struct.unpack("<QQ", tail[i + 40:i + 56]) if i >= 0 else struct.unpack("<II", tail[tail.rfind(b"PK\x05\x06") + 12:][:8])
    cd, p, index = get(cd_off, cd_off + cd_size - 1), 0, {}
    while cd[p:p + 4] == b"PK\x01\x02":
        meth, crc, csize, usize = struct.unpack("<H", cd[p + 10:p + 12])[0], *struct.unpack("<III", cd[p + 16:p + 28])
        nl, el, cl = struct.unpack("<HHH", cd[p + 28:p + 34])
        off = struct.unpack("<I", cd[p + 42:p + 46])[0]
        name = cd[p + 46:p + 46 + nl].decode("utf-8", "replace")
        if not name.startswith("__MACOSX"):
            index[os.path.basename(name)] = (meth, crc, csize, off)
        p += 46 + nl + el + cl
    for n in names:
        meth, crc, csize, off = index[n]
        head = get(off, off + 29)
        nl, el = struct.unpack("<HH", head[26:30])
        raw = get(off + 30 + nl + el, off + 30 + nl + el + csize - 1)
        data = zlib.decompress(raw, -15) if meth == 8 else raw
        assert zlib.crc32(data) & 0xFFFFFFFF == crc, n
        with open(os.path.join(folder, n), "wb") as f:
            f.write(data)
        print("downloaded", n)

def fetch(names, folder):
    missing = [n for n in names if not os.path.exists(os.path.join(folder, n))]
    if missing:
        remote_zip_members(missing, folder)
    for n in names:
        digest = hashlib.sha256(open(os.path.join(folder, n), "rb").read()).hexdigest()
        if digest != SHA256.get(n):
            sys.exit(f"{n}: sha256 {digest} does not match the VocalSet 1.1 recording")

# ---------------------------------------------------------------------------------------------- audio i/o

def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

def read_pcm(path, tmp, af="highpass=f=50"):
    raw = os.path.join(tmp, "in.raw")
    ffmpeg("-i", path, "-af", af, "-ac", "1", "-ar", str(RATE), "-f", "s16le", raw)
    pcm = array.array("h", open(raw, "rb").read())
    if sys.byteorder != "little":
        pcm.byteswap()
    return [v / 32768.0 for v in pcm]

def write_wav(path, samples):
    peak = max(1e-9, max(abs(s) for s in samples))
    scale = 32767 * min(1.0, 0.99 / peak)
    pcm = array.array("h", (int(round(s * scale)) for s in samples))
    if sys.byteorder != "little":
        pcm.byteswap()
    raw = pcm.tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVE")
        f.write(b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16))
        f.write(b"data" + struct.pack("<I", len(raw)) + raw)
    return scale / 32767

# ---------------------------------------------------------------------------------------------- analysis

def period_at(x, centre, guess):
    """Pitch period (samples, fractional) near `centre`, by autocorrelation within 0.8 semitone of `guess`."""
    lo, hi = int(guess * 2 ** (-0.8 / 12)) - 1, int(guess * 2 ** (0.8 / 12)) + 2
    n = int(max(2048, 6 * guess))
    a = x[centre:centre + n]
    def r(lag):
        b = x[centre + lag:centre + lag + n]
        return sum(p * q for p, q in zip(a, b))
    scores = [r(lag) for lag in range(lo - 1, hi + 2)]
    k = max(range(1, len(scores) - 1), key=lambda j: scores[j])
    y0, y1, y2 = scores[k - 1], scores[k], scores[k + 1]
    off = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if y0 - 2 * y1 + y2 else 0.0
    return lo - 1 + k + off

def pitch_marks(x, a, b, period):
    """One mark per glottal cycle from sample a to b, each placed where the waveform best repeats the
    previous cycle (cross-correlation), so every mark sits at the same point of its cycle."""
    h = int(period / 2)
    start = a + max(range(int(period)), key=lambda k: x[a + k])
    marks, p = [float(start)], period
    while marks[-1] + 1.5 * p < b:
        m = int(round(marks[-1]))
        ref = x[m - h:m + h]
        d = max(2, int(0.07 * p))
        guess = int(round(marks[-1] + p))
        scores = []
        for lag in range(guess - d - 1, guess + d + 2):
            seg = x[lag - h:lag + h]
            scores.append(sum(u * v for u, v in zip(ref, seg)))
        k = max(range(1, len(scores) - 1), key=lambda j: scores[j])
        y0, y1, y2 = scores[k - 1], scores[k], scores[k + 1]
        off = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if y0 - 2 * y1 + y2 else 0.0
        new = guess - d - 1 + k + off
        step = new - marks[-1]
        if abs(step / period - 1) > 0.1:              # lost the cycle: fall back to the expected period
            new, step = marks[-1] + period, period
        marks.append(new)
        p = 0.7 * p + 0.3 * step
    return marks

# ---------------------------------------------------------------------------------------------- synthesis

def psola(x, marks, target_period, frames, fade=0.15):
    """`frames` samples of the voice at `target_period`, by pitch-synchronous overlap-add: each output cycle is
    a Hann-windowed two-cycle grain cut around an analysis mark, laid at the new spacing. The output spacing is
    the target period times each cycle's own length over the local (80 ms) mean, which pins the pitch but keeps
    the voice's cycle-to-cycle irregularity. The analysis moves forward one cycle per cycle of output (more or
    fewer when the pitch moves), so neighbouring grains are neighbouring cycles; at the end of the steady stretch
    it loops back, cross-fading grain by grain over `fade` seconds into the cycles before the loop start, so a
    short stretch makes a long note without a seam."""
    n = len(marks)
    per = [(marks[min(i + 1, n - 1)] - marks[max(i - 1, 0)]) / (min(i + 1, n - 1) - max(i - 1, 0)) for i in range(n)]
    mean = sum(per) / n
    w = max(1, int(0.04 * RATE / mean))
    smooth = [sum(per[max(0, i - w):i + w + 1]) / len(per[max(0, i - w):i + w + 1]) for i in range(n)]
    X = min(int(fade * RATE / mean), (n - 3) // 3)           # cross-fade length, in cycles
    A, B = 1 + X, n - 2                                       # the loop: cycles A..B, entered from 1..A
    out = [0.0] * (frames + 2 * int(max(per)) + 8)

    # the loop's entry cycles are laid over its last ones: line their waveforms up to the fraction of a sample
    # (a cycle's mark drifts slowly against its shape over a long stretch), so the cross-fade does not dip
    mid_b, mid_a = int(round(marks[B - X // 2])), int(round(marks[A - X // 2]))
    h, P = int(mean), int(round(mean))
    ref = x[mid_b - h:mid_b + h]
    scores = [sum(u * v for u, v in zip(ref, x[mid_a + d - h:mid_a + d + h])) for d in range(-P // 2 - 1, P // 2 + 2)]
    k = max(range(1, len(scores) - 1), key=lambda j: scores[j])
    y0, y1, y2 = scores[k - 1], scores[k], scores[k + 1]
    shift = k - P // 2 - 1 + (0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if y0 - 2 * y1 + y2 else 0.0)
    align = (mid_a + shift) - marks[A - X // 2]                # add to an entry cycle's mark

    def grain(i, t, gain, moved=0.0):
        """add x(marks[i] + moved + u) * hann(u) * gain at output t + u, for integer output samples"""
        c, L = marks[i] + moved, per[i]
        for o in range(max(0, int(math.ceil(t - L))), int(math.floor(t + L)) + 1):
            u = o - t
            s = c + u
            j = int(math.floor(s))
            f = s - j
            xm1, x0, x1, x2 = x[j - 1], x[j], x[j + 1], x[j + 2]          # Catmull-Rom interpolation
            v = x0 + 0.5 * f * (x1 - xm1 + f * (2 * xm1 - 5 * x0 + 4 * x1 - x2 + f * (3 * (x0 - x1) + x2 - xm1)))
            out[o] += v * gain * (0.5 + 0.5 * math.cos(math.pi * u / L))

    phi, t, moved = 1.0, 0.0, 0.0                             # position in the analysis, counted in cycles
    while t < frames:
        if phi >= B:                                          # loop: carry on from the entry cycles, which were
            phi = A + (phi - A) % (B - A)                     # lined up with the end by `align`
            moved += align
        i = int(round(phi))
        i = max(1, min(B - 1, i))
        if i > B - X:                                         # approaching the loop end: fade into its entry
            wgt = (i - (B - X)) / X
            grain(i, t, 1 - wgt, moved)
            grain(i - (B - A), t, wgt, moved + align)
        else:
            grain(i, t, 1.0, moved)
        gap = marks[i + 1] - marks[i]                         # this cycle's own length
        step = target_period * gap / smooth[i]
        t += step
        phi += step / gap
    return out[:frames]

def level(y, target_db=TARGET_RMS_DB):
    """Follow the loudness (frames of 46 ms, smoothed over 0.25 s) and divide it out, so nothing swells or
    fades; then scale to the target RMS."""
    hop, win = 512, 2048
    env = []
    for k in range(0, len(y), hop):
        seg = y[max(0, k - win // 2):k + win // 2]
        env.append(math.sqrt(sum(v * v for v in seg) / len(seg) + 1e-12))
    s = max(1, int(0.125 * RATE / hop))
    sm = [sum(env[max(0, i - s):i + s + 1]) / len(env[max(0, i - s):i + s + 1]) for i in range(len(env))]
    g = 10 ** (target_db / 20)
    out = []
    for k, v in enumerate(y):
        f = k / hop
        i = min(int(f), len(sm) - 2)
        e = sm[i] + (sm[i + 1] - sm[i]) * (f - i)
        out.append(v * g / e)
    return out

def rubberband(y, semitones, tmp):
    src, dst = os.path.join(tmp, "rb_in.wav"), os.path.join(tmp, "rb_out.wav")
    back = write_wav(src, y)
    subprocess.run(["rubberband", "-q", "-p", "%.4f" % semitones, "-F", src, dst], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return [v / back for v in read_pcm(dst, tmp, af="anull")]

# ---------------------------------------------------------------------------------------------- build

def make_note(m, notes, src, tmp, cache):
    # the recording closest in pitch; a short one (arpeggio, scale) only if it saves the long one ~3/4 semitone
    name, a, b, sung = min(notes.values(), key=lambda n: abs(m - n[3]) + (0.75 if n[2] - n[1] < 1.2 else 0))
    key = (name, a, b)
    if key not in cache:
        x = read_pcm(os.path.join(src, name), tmp)
        guess = RATE / (440 * 2 ** ((sung - 69) / 12))
        ia, ib = int(a * RATE), int(b * RATE)
        p = period_at(x, (ia + ib) // 2 - 2048, guess)
        marks = pitch_marks(x, ia, ib, p)
        measured = 69 + 12 * math.log2(RATE * (len(marks) - 1) / (marks[-1] - marks[0]) / 440)
        cache[key] = (x, marks, measured)
    x, marks, measured = cache[key]
    frames = int(SECONDS * RATE)
    far = m - measured
    if abs(far) <= PSOLA_MAX:
        y = psola(x, marks, RATE / (440 * 2 ** ((m - 69) / 12)), frames)
        how = f"{far:+.2f} semitones by PSOLA"
    else:
        edge = round(measured + (3.0 if far > 0 else -3.0))     # PSOLA as far as it goes well
        pre = int(0.6 * RATE)
        y = psola(x, marks, RATE / (440 * 2 ** ((edge - 69) / 12)), frames + pre + RATE // 5)
        y = rubberband(y, m - edge, tmp)[pre:pre + frames]
        how = f"{edge - measured:+.2f} by PSOLA, then {m - edge:+d} by Rubber Band (far)"
    y = level(y)
    for k in range(int(0.01 * RATE)):                       # no click at the very start
        y[k] *= k / (0.01 * RATE)
    return y, f"{name} {a:.2f}-{b:.2f} s, sung at {measured:.2f}, moved {how}"

def build(voice, src, tmp):
    spec = VOICES[voice]
    packed, cache = {}, {}
    for m in KEEP:
        y, info = make_note(m, spec["notes"], src, tmp, cache)
        wav, mp3 = os.path.join(tmp, "note.wav"), os.path.join(tmp, "note.mp3")
        write_wav(wav, y)
        ffmpeg("-i", wav, "-c:a", "libmp3lame", "-b:a", "%dk" % KBPS, "-ac", "1", mp3)
        packed[m] = base64.b64encode(open(mp3, "rb").read()).decode("ascii")
        print(f"{voice} {m}: {info}, {os.path.getsize(mp3) // 1024} KB")
    path = os.path.join(OUT, voice + ".js")
    with open(path, "w") as f:
        sung = sorted(n[3] for n in spec["notes"].values())
        f.write("// %s, from VocalSet (Wilkins, Seetharaman, Wahl & Pardo 2018; https://doi.org/10.5281/zenodo.1442513),"
                " CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); retuned, lengthened and levelled. Sung from"
                " MIDI %d to %d; notes further out are pitch-shifted. Generated by tools/build_solo.py\n"
                % (spec["about"], round(sung[0]), round(sung[-1])))
        f.write("(window.SAMPLES = window.SAMPLES || {})[%s] = %s;\n" % (json.dumps(voice), json.dumps(packed, separators=(",", ":"))))
    print(f"{voice}: {len(packed)} notes, {os.path.getsize(path) // 1024} KB")

def main():
    voices = sys.argv[1:] or list(VOICES)
    for tool in ("ffmpeg", "rubberband"):
        if not shutil.which(tool):
            sys.exit(f"needs {tool} on the PATH (brew install {tool})")
    tmp = tempfile.mkdtemp(prefix="solo-")
    src = os.environ.get("VOCALSET") or os.path.join(tmp, "vocalset")
    os.makedirs(src, exist_ok=True)
    names = sorted({n[0] for v in voices for n in VOICES[v]["notes"].values()})
    fetch(names, src)
    for v in voices:
        build(v, src, tmp)
    shutil.rmtree(tmp)

if __name__ == "__main__":
    main()
