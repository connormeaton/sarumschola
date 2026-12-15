#!/usr/bin/env python3
"""Packs a real recorded choir into app/assets/samples/choir.js.

Source: the chorus of the Sonatina Symphonic Orchestra (SSO), created by Mattias Westlund (2011),
now maintained at https://github.com/peastman/sso . Licensed under Creative Commons Sampling Plus 1.0
(https://creativecommons.org/licenses/sampling+/1.0/): free for non-commercial sharing, not for
advertising, credit required. The derived choir.js is shared on the same terms.

Sound: a real mixed chorus sustaining one soft, dark open vowel (between "ah" and "oh") with no audible
vibrato, recorded in a natural room. Men (SSO male chorus, G2-F#4) up to MIDI 66, women (female chorus,
G4-C6) from 69. One note every three semitones from C2 (MIDI 36) to A5 (81), as in tools/build_samples.py.
Every note but the lowest three is its own recording; 42, 39 and 36 are the men's G2 lowered by 1, 4 and
7 semitones, since the chorus was not sampled lower.

Each sample keeps the choir's own first 0.3 s, then crossfades into the steadiest 2.8 s of the sustain
(the app skips 0.3 s and loops the rest, so nothing there swells or fades), fine-tuned to equal
temperament (A=440) from its measured pitch, folded to mono, RMS-normalized, 96 kbps MP3.
Saved as JavaScript (base64) so they load from file:// inside the Android app.

    python3 tools/build_choir.py            # downloads the 14 recordings (~20 MB) into a temporary folder
    python3 tools/build_choir.py PATH       # PATH = a folder holding the chorus-*.wav files already

Needs ffmpeg.
"""
import array, base64, hashlib, json, math, os, shutil, struct, subprocess, sys, tempfile, urllib.parse, urllib.request

COMMIT = "825e240ee518103e11903c49f42983914ed713cc"
URL = "https://raw.githubusercontent.com/peastman/sso/" + COMMIT + "/Sonatina%20Symphonic%20Orchestra/Samples-looped/Chorus/"
SHA256 = {
    "chorus-male-g2.wav": "4cca22b1421287a04b70a0c302b240fd7097f1dfd82516c96b0f9a3944ab396b",
    "chorus-male-a2.wav": "b2aa704e7fb268e27950eb26755f08a6bfbc67c89fe64dcde9b48062a330ff70",
    "chorus-male-c3.wav": "462c7e494cf3215d843f0541b0a60096911c29313576511eef3488b36de91430",
    "chorus-male-d#3.wav": "8dd2956eb23b82fd539aa634aeaac098d4945845ebb4e62d73bcb119f28e2fed",
    "chorus-male-f#3.wav": "46bacee838ecb03b13763aa1fdaa5f81306396eecb52c21183fc49f9c1826cba",
    "chorus-male-a3.wav": "cb3fee69c7e4a588ae621c2190b2abd653a85d25ccca482b19a7a01e837581ea",
    "chorus-male-c4.wav": "a2fc952a07699769f9d66752ec7596f41f10967cad4cf2e6bcf9e5af26ed3fe4",
    "chorus-male-d#4.wav": "8178ad56cf9b8d4872273fd6d3beeb14842e7b96a4dd4f2221ee591ce92408ca",
    "chorus-male-f#4.wav": "89a2da889d2c8b939e9ff41296b55eed53d3120b8341fbee5542949a7c058646",
    "chorus-female-a4.wav": "fca1bd83ad4dc8499cfbbedd6e177851503c0e52e25761e759f005205c884a9a",
    "chorus-female-c5.wav": "1e49a6d5327cf6213d2ea85f595cca8ac41d5b8f909f0d14f3311a5229ce23af",
    "chorus-female-d#5.wav": "7f3e99f7202205de4add1d396bf585596058aa1c4326b86010b6a8d40ffcbcad",
    "chorus-female-f#5.wav": "5ebdf5fd4250d1536d2b351092299f9a1c62f0d713a3f40c10d284365e8ba87e",
    "chorus-female-a5.wav": "04b1d93a97c024b4036d0bfa69b8b117274d751c9dbbc68f5379035984814791",
}
NAMES = ["c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b"]
KEEP = range(36, 82, 3)
MALE, FEMALE = range(43, 67), range(67, 85)       # what SSO recorded (G2-F#4 men, G4-C6 women)
RATE, SECONDS, ONSET, XFADE, TARGET_RMS_DB, KBPS = 44100, 3.1, 0.3, 0.08, -18.0, 96
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "assets", "samples", "choir.js")

def source_for(m):
    """(file name, recorded MIDI note) to make note m from: the men below 67, the women above."""
    rec = m if (m in MALE or m in FEMALE) else MALE[0]
    voice = "male" if rec in MALE else "female"
    return "chorus-%s-%s%d.wav" % (voice, NAMES[rec % 12], rec // 12 - 1), rec

def read_mono(path):
    d = open(path, "rb").read()
    assert d[:4] == b"RIFF" and d[8:12] == b"WAVE", path
    i, fmt, data = 12, None, None
    while i + 8 <= len(d):
        cid, size = d[i:i + 4], struct.unpack("<I", d[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", d[i + 8:i + 24])
        elif cid == b"data":
            data = d[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    assert fmt and fmt[0] == 1 and fmt[1] == 2 and fmt[2] == RATE and fmt[5] == 16 and data, (path, fmt)
    pcm = array.array("h", data[:len(data) // 4 * 4])
    if sys.byteorder != "little":
        pcm.byteswap()
    return [(pcm[k] + pcm[k + 1]) / 65536.0 for k in range(0, len(pcm), 2)]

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

def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

def measure_pitch(x, midi):
    """Median pitch (fractional MIDI) of the sustain, by autocorrelation near the expected period."""
    period = RATE / (440 * 2 ** ((midi - 69) / 12))
    lo, hi = int(period * 2 ** (-0.6 / 12)) - 1, int(period * 2 ** (0.6 / 12)) + 2
    n = max(2048, int(8 * period))
    found = []
    for start in range(int(1.0 * RATE), len(x) - n - hi - 1, int(0.25 * RATE)):
        a = x[start:start + n]
        def r(lag):
            b = x[start + lag:start + lag + n]
            return sum(p * q for p, q in zip(a, b))
        scores = [r(lag) for lag in range(lo - 1, hi + 2)]
        k = max(range(1, len(scores) - 1), key=lambda j: scores[j])
        y0, y1, y2 = scores[k - 1], scores[k], scores[k + 1]
        off = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if y0 - 2 * y1 + y2 else 0.0
        found.append(69 + 12 * math.log2(RATE / (lo - 1 + k + off) / 440))
    found.sort()
    return found[len(found) // 2]

def steadiest(x, length, earliest):
    """Start (in samples) of the `length`-sample stretch after `earliest` whose loudness varies least.
    The stretch will sit at ONSET - XFADE in the finished note."""
    hop = RATE // 20
    db = [10 * math.log10(sum(s * s for s in x[k:k + hop]) / hop + 1e-12) for k in range(0, len(x) - hop, hop)]
    win = length // hop
    at = lambda t: int(round((t - (ONSET - XFADE)) * RATE / hop))     # note time -> frame within the stretch
    mean = lambda v: sum(v) / len(v)
    best = None
    for f in range(earliest // hop, len(db) - win):
        seg = db[f:f + win]
        avg = mean(seg)
        spread = math.sqrt(sum((v - avg) ** 2 for v in seg) / win)
        half = win // 2
        tilt = abs(mean(seg[:half]) - mean(seg[half:]))
        # the app cross-fades the note's last 0.3 s (ending 0.15 s early) into 0.3-0.6 s: keep those alike
        seam = abs(mean(seg[at(0.3):at(0.6)]) - mean(seg[at(SECONDS - 0.45):at(SECONDS - 0.15)]))
        score = spread + 2 * tilt + seam                 # penalise any swell or fade across the loop
        if best is None or score < best[0]:
            best = (score, f * hop)
    return best[1]

def fetch(folder):
    for name, digest in SHA256.items():
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            print("downloading", name)
            urllib.request.urlretrieve(URL + urllib.parse.quote(name), path)
        if hashlib.sha256(open(path, "rb").read()).hexdigest() != digest:
            sys.exit(f"{path}: sha256 does not match the SSO {COMMIT[:7]} recording")

def main():
    tmp = tempfile.mkdtemp(prefix="choir-")
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tmp, "sso")
    os.makedirs(src, exist_ok=True)
    fetch(src)
    frames, head, fade = int(SECONDS * RATE), int(ONSET * RATE), int(XFADE * RATE)
    packed = {}
    for m in KEEP:
        name, rec = source_for(m)
        x = read_mono(os.path.join(src, name))
        pitch = measure_pitch(x, rec)
        ratio = 2 ** ((m - pitch) / 12)                  # to m in equal temperament, from what was sung
        raw, shifted = os.path.join(tmp, "raw.wav"), os.path.join(tmp, "shifted.raw")
        back = write_wav(raw, x)
        ffmpeg("-i", raw, "-af", "asetrate=%.4f,aresample=%d" % (RATE * ratio, RATE),
               "-f", "s16le", "-ac", "1", shifted)
        pcm = array.array("h", open(shifted, "rb").read())
        if sys.byteorder != "little":
            pcm.byteswap()
        y = [v / 32768 / back for v in pcm]
        # the choir's own attack, then (crossfaded with equal power, the two takes being unrelated)
        # the steadiest stretch of the sustain, at least a second in, so nothing swells or fades later
        body = frames - head
        s = steadiest(y, body + fade, int(1.0 * RATE))
        out = y[:head]
        for k in range(fade):
            t = (k + 0.5) / fade
            j = head - fade + k
            out[j] = out[j] * math.cos(t * math.pi / 2) + y[s + k] * math.sin(t * math.pi / 2)
        out += y[s + fade:s + fade + body]
        assert len(out) == frames, (m, len(out))
        for k in range(int(0.005 * RATE)):                # no click at the very start
            out[k] *= k / (0.005 * RATE)
        tail = out[head:]                                # loudness of the part the app plays
        rms = math.sqrt(sum(v * v for v in tail) / len(tail))
        gain = 10 ** (TARGET_RMS_DB / 20) / rms
        wav, mp3 = os.path.join(tmp, "note.wav"), os.path.join(tmp, "note.mp3")
        write_wav(wav, [v * gain for v in out])
        ffmpeg("-i", wav, "-c:a", "libmp3lame", "-b:a", "%dk" % KBPS, "-ac", "1", mp3)
        packed[m] = base64.b64encode(open(mp3, "rb").read()).decode("ascii")
        moved = m - pitch
        print(f"{m}: {name} sung at {pitch:.2f}, shifted {moved:+.2f} semitones, sustain from {s / RATE:.2f} s,"
              f" {os.path.getsize(mp3) // 1024} KB")
    with open(OUT, "w") as f:
        f.write("// Sonatina Symphonic Orchestra chorus (Mattias Westlund; github.com/peastman/sso), men below MIDI 67,"
                " women above, CC Sampling Plus 1.0 (https://creativecommons.org/licenses/sampling+/1.0/),"
                " non-commercial use only. Generated by tools/build_choir.py\n")
        f.write("(window.SAMPLES = window.SAMPLES || {})[%s] = %s;\n" % (json.dumps("choir"), json.dumps(packed, separators=(",", ":"))))
    print(f"choir: {len(packed)} notes, {os.path.getsize(OUT) // 1024} KB")
    shutil.rmtree(tmp)

if __name__ == "__main__":
    main()
