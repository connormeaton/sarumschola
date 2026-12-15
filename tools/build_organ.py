#!/usr/bin/env python3
"""Packs a real recorded pipe organ into app/assets/samples/pipe_organ.js.

Source: Lars Palo's free GrandOrgue sample set of the Bureå Funeral Chapel organ (Sweden, 1990),
licensed CC BY-SA 2.5 (https://creativecommons.org/licenses/by-sa/2.5/se/), downloaded from
https://familjenpalo.se/vpo/download/ . The derived pipe_organ.js is therefore also CC BY-SA 2.5.

Sound: the Gedackt 8' alone, a soft, warm stopped flute. (Adding the Salicional 8' was tried, but two unison
pipes beat slowly against each other and some notes faded by 10 dB inside the short sample.)
One note every three semitones from C2 (MIDI 36) to A4 (81), as in tools/build_samples.py; each is
the pipe's own attack followed by its steady tone, held by repeating the set's own seamless loop
(never the release), fine-tuned to equal temperament (A=440), mono, RMS-normalized, 96 kbps MP3.
Saved as JavaScript (base64) so they load from file:// inside the Android app.

    python3 tools/build_organ.py                    # downloads the 92 MB set into a temporary folder
    python3 tools/build_organ.py PATH               # PATH = the downloaded .rar, or its unpacked folder

Needs ffmpeg, and `unar` (brew install unar) to unpack the RAR (macOS's built-in bsdtar can't).
"""
import array, base64, hashlib, json, math, os, struct, subprocess, sys, tempfile, urllib.request

URL = "https://familjenpalo.se/sites/default/files/sampleset/Burea_Funeral_Chapel.rar"
MD5 = "1d1a44aae37911f1f81f781b64eb668e"       # published on the download page
STOPS = [("Gedackt8", 0.0)]      # (folder, gain in dB relative to the recording); more stops are mixed together
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
KEEP = range(36, 82, 3)
RATE, SECONDS, TARGET_RMS_DB, KBPS = 44100, 3.1, -18.0, 96
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "assets", "samples", "pipe_organ.js")

def read_pipe(path):
    """Mono samples (floats), the sustain loop (start, end inclusive) and the recorded pitch in MIDI."""
    d = open(path, "rb").read()
    assert d[:4] == b"RIFF" and d[8:12] == b"WAVE", path
    i, fmt, loop, pitch, data = 12, None, None, None, None
    while i + 8 <= len(d):
        cid, size = d[i:i + 4], struct.unpack("<I", d[i + 4:i + 8])[0]
        body = d[i + 8:i + 8 + size]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"smpl":
            f = struct.unpack("<9I", body[:36])
            pitch = f[3] + f[4] / 2 ** 32
            if f[7]:
                loop = struct.unpack("<6I", body[36:60])[2:4]
        elif cid == b"data":
            data = body
        i += 8 + size + (size & 1)
    assert fmt and fmt[0] == 1 and fmt[1] == 2 and fmt[2] == RATE and fmt[5] == 16, (path, fmt)
    assert loop and pitch is not None and data, path
    pcm = array.array("h", data[:len(data) // 4 * 4])
    if sys.byteorder != "little":
        pcm.byteswap()
    mono = [(pcm[k] + pcm[k + 1]) / 65536.0 for k in range(0, len(pcm), 2)]
    return mono, loop, pitch

def sustain(mono, loop, frames):
    """Attack + steady tone, extended to `frames` by repeating the loop instead of releasing."""
    start, end = loop
    out = mono[:end + 1]
    seg = mono[start:end + 1]
    while len(out) < frames:
        out += seg
    return out[:frames]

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

def unpack(src, tmp):
    if os.path.isdir(src):
        return src if os.path.isdir(os.path.join(src, "Gedackt8")) else os.path.join(src, "Burea_Funeral_Chapel")
    h = hashlib.md5()
    with open(src, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != MD5:
        sys.exit(f"{src}: md5 {h.hexdigest()} does not match the published {MD5}")
    dest = os.path.join(tmp, "set")
    subprocess.run(["unar", "-q", "-o", dest, src], check=True)
    return os.path.join(dest, "Burea_Funeral_Chapel")

def main():
    tmp = tempfile.mkdtemp(prefix="organ-")
    src = sys.argv[1] if len(sys.argv) > 1 else None
    if not src:
        src = os.path.join(tmp, "Burea_Funeral_Chapel.rar")
        print("downloading", URL)
        urllib.request.urlretrieve(URL, src)
    root = unpack(src, tmp)
    frames = int(SECONDS * RATE)
    packed = {}
    for m in KEEP:
        name = "%03d-%s.wav" % (m, NAMES[m % 12])
        mix = [0.0] * frames
        tuning = []
        for stop, gain_db in STOPS:
            mono, loop, pitch = read_pipe(os.path.join(root, stop, name))
            assert abs(pitch - m) < 0.5, (stop, name, pitch)
            tuning.append("%s %+.0f cents" % (stop, (m - pitch) * 100))
            ratio = 2 ** ((m - pitch) / 12)                      # fine-tune to equal temperament
            held = sustain(mono, loop, int(frames / ratio) + RATE // 10)
            raw = os.path.join(tmp, "raw.wav")
            back = write_wav(raw, held)
            tuned = os.path.join(tmp, "tuned.raw")
            ffmpeg("-i", raw, "-af", "asetrate=%.4f,aresample=%d" % (RATE * ratio, RATE),
                   "-f", "s16le", "-ac", "1", tuned)
            pcm = array.array("h", open(tuned, "rb").read())
            if sys.byteorder != "little":
                pcm.byteswap()
            g = 10 ** (gain_db / 20) / back / 32768
            for k in range(frames):
                mix[k] += pcm[k] * g
        body = mix[int(0.3 * RATE):]                             # loudness of the part the app plays
        rms = math.sqrt(sum(s * s for s in body) / len(body))
        gain = 10 ** (TARGET_RMS_DB / 20) / rms
        wav, mp3 = os.path.join(tmp, "note.wav"), os.path.join(tmp, "note.mp3")
        write_wav(wav, [s * gain for s in mix])
        ffmpeg("-i", wav, "-c:a", "libmp3lame", "-b:a", "%dk" % KBPS, "-ac", "1", mp3)
        packed[m] = base64.b64encode(open(mp3, "rb").read()).decode("ascii")
        print(f"{m}: {name}, retuned {', '.join(tuning)}, {os.path.getsize(mp3) // 1024} KB")
    with open(OUT, "w") as f:
        f.write("// Bureå Funeral Chapel organ, Gedackt 8', from Lars Palo's GrandOrgue sample set"
                " (CC BY-SA 2.5, https://creativecommons.org/licenses/by-sa/2.5/se/). Generated by tools/build_organ.py\n")
        f.write("(window.SAMPLES = window.SAMPLES || {})[%s] = %s;\n" % (json.dumps("pipe_organ"), json.dumps(packed, separators=(",", ":"))))
    print(f"pipe_organ: {len(packed)} notes, {os.path.getsize(OUT) // 1024} KB")

if __name__ == "__main__":
    main()
