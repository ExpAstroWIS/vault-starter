"""Synthesize a podcast episode from an episode folder's script.py with Piper, offline.

    python .claude/skills/podcast/scripts/build.py exports/<date>-<slug>/ [--audio audio/]
    python .claude/skills/podcast/scripts/build.py <dir> --preview      # print spoken text, no audio
    python .claude/skills/podcast/scripts/build.py --voices             # list installed voices

script.py must define TITLE (str) and SEGMENTS (list of (SPEAKER, text)); optional
VOICES (dict SPEAKER -> voice name, e.g. {"LEE": "en_US-lessac-medium"}), SAY (extra
(regex, replacement) pronunciation pairs, applied before the defaults), EPISODE (int),
PAUSE (seconds between segments, default 0.55). Voices live in ~/.local/share/piper/voices.
Outputs <dir>/<dir name>.mp3 and <dir>/transcript.md; --audio also copies the MP3 there.
Finished segments are cached in <dir>/segments/ (delete a wav to re-synthesize it).
"""
import argparse, importlib.util, pathlib, re, shutil, subprocess, sys

VOICE_DIR = pathlib.Path.home() / ".local/share/piper/voices"
DEFAULT_VOICES = {"LEE": "en_US-lessac-medium", "RYAN": "en_US-ryan-high"}
NUM = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five"}

# Default pronunciation map (written -> spoken). Episode SAY pairs run first.
SAY_DEFAULT = [
    (r"\bGaia-CRF4\b", "Gaia C R F four"), (r"\bICRF3\b", "I C R F three"),
    (r"\bGaia BH([1-3])\b", lambda m: "Gaia B H " + NUM[m.group(1)]),
    (r"\bEDR3\b", "E D R three"), (r"\bDR([1-5])\b", lambda m: "D R " + NUM[m.group(1)]),
    (r"\bBP/RP\b", "B P R P"), (r"\bRVS\b", "R V S"), (r"\bRUWE\b", "roo-wee"),
    (r"\bICRS\b", "I C R S"), (r"\bTCB\b", "T C B"), (r"\bESA\b", "E S A"), (r"\bESO\b", "E S O"),
    (r"\bNSS\b", "N S S"), (r"\bADQL\b", "A D Q L"), (r"\bTAP\b", "tap"), (r"\bCCD\b", "C C D"),
    (r"\bAGN\b", "A G N"), (r"\bMCMC\b", "M C M C"), (r"\bSED\b", "S E D"), (r"\bIFMR\b", "I F M R"),
    (r"\bAMRF\b", "A M R F"), (r"\bWD\b", "white dwarf"), (r"\bWDs\b", "white dwarfs"),
    (r"\bDWD\b", "double white dwarf"), (r"\bDWDs\b", "double white dwarfs"),
    (r"\bCV\b", "cataclysmic variable"), (r"\bCVs\b", "cataclysmic variables"),
    (r"\bSDSS\b", "S D S S"), (r"\bLAMOST\b", "lamost"), (r"\bGALAH\b", "gala"), (r"\bTESS\b", "tess"),
    (r"\bZTF\b", "Z T F"), (r"\bLSST\b", "L S S T"), (r"\bHST\b", "H S T"), (r"\bJWST\b", "J W S T"),
    (r"\bGSP-Spec\b", "G S P spec"), (r"\bGSP-Phot\b", "G S P phot"), (r"\bSEAPipe\b", "Sea Pipe"),
    (r"\bFITS\b", "fits"), (r"\bPDF\b", "P D F"), (r"\bCDS\b", "C D S"), (r"\bVizieR\b", "Vizier"),
    (r"\barXiv\b", "archive"), (r"\bL2\b", "L two"), (r"\bRR Lyrae\b", "R R Lyrae"),
    (r"\bkpc\b", "kiloparsecs"), (r"\bpc\b", "parsecs"), (r"\bmas\b", "milliarcseconds"),
    (r"\bMyr\b", "million years"), (r"\bGyr\b", "billion years"),
    (r"\bM_?sun\b|\bMsun\b", "solar masses"), (r"\bTeff\b", "effective temperature"),
    (r"\blog ?g\b", "log g"), (r"\b(II|III|IV)\b", lambda m: {"II": "two", "III": "three", "IV": "four"}[m.group(1)]), (r"\b([A-Z]{2,6})s?\b(?=.*)", None),  # placeholder, see spell_caps
    (r"\b([a-z0-9]+(?:_[a-z0-9]+)+)\b", lambda m: m.group(1).replace("_", " ")),
]

def spell_caps(m):
    """Any remaining all-caps token of 2-6 letters is read letter by letter."""
    w = m.group(1)
    return " ".join(w) + ("s" if m.group(0).endswith("s") else "")

def spoken(text, extra=()):
    for pat, rep in list(extra) + SAY_DEFAULT:
        if rep is None:
            rep = spell_caps
        text = re.sub(pat, rep, text)
    return text

def load_script(d):
    spec = importlib.util.spec_from_file_location("episode_script", d / "script.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def ffprobe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    return float(out.strip() or 0)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_dir", nargs="?", help="folder containing script.py")
    ap.add_argument("--audio", help="also copy the MP3 into this folder (e.g. the vault's audio/)")
    ap.add_argument("--preview", action="store_true", help="print the spoken text and exit")
    ap.add_argument("--voices", action="store_true", help="list installed Piper voices and exit")
    a = ap.parse_args()

    if a.voices:
        for v in sorted(VOICE_DIR.glob("*.onnx")):
            print(v.stem)
        return
    if not a.episode_dir:
        ap.error("episode_dir is required")
    d = pathlib.Path(a.episode_dir).resolve()
    s = load_script(d)
    extra = getattr(s, "SAY", [])
    voices = {**DEFAULT_VOICES, **getattr(s, "VOICES", {})}
    pause = getattr(s, "PAUSE", 0.55)
    words = sum(len(t.split()) for _, t in s.SEGMENTS)

    if a.preview:
        for who, t in s.SEGMENTS:
            print(f"[{who}] {spoken(t, extra)}\n")
        print(f"-- {len(s.SEGMENTS)} segments, {words} words, ~{words/155 + len(s.SEGMENTS)*pause/60:.0f} min", file=sys.stderr)
        return

    for who in {w for w, _ in s.SEGMENTS}:
        if who not in voices:
            sys.exit(f"speaker {who} has no voice; add VOICES = {{'{who}': '<voice>'}} to script.py")
        if not (VOICE_DIR / f"{voices[who]}.onnx").exists():
            sys.exit(f"voice {voices[who]} not installed; see SKILL.md setup")

    seg = d / "segments"; seg.mkdir(exist_ok=True)
    silence = seg / "pause.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "anullsrc=r=22050:cl=mono", "-t", str(pause), str(silence)], check=True)
    files = []
    for i, (who, text) in enumerate(s.SEGMENTS):
        wav = seg / f"{i:03d}_{who}.wav"
        if not wav.exists():
            subprocess.run(["piper", "-m", str(VOICE_DIR / f"{voices[who]}.onnx"), "-f", str(wav),
                            "--sentence-silence", "0.25"],
                           input=spoken(text, extra), text=True, check=True, capture_output=True)
        files += [wav, silence]
        print(f"{i+1}/{len(s.SEGMENTS)} {who}", flush=True)

    out = d / f"{d.name}.mp3"
    (seg / "list.txt").write_text("".join(f"file '{f}'\n" for f in files))
    meta = ["-metadata", f"title={s.TITLE}", "-metadata", "artist=Notebook podcast (Piper TTS)",
            "-metadata", "album=Notebook podcast", "-metadata", f"track={getattr(s, 'EPISODE', '')}",
            "-metadata", f"date={d.name[:4]}"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(seg / "list.txt"), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-codec:a", "libmp3lame", "-q:a", "4", *meta, str(out)], check=True)

    names = getattr(s, "NAMES", {w: w.title() for w in voices})
    (d / "transcript.md").write_text("\n".join(f"**{names.get(w, w.title())}:** {t}\n" for w, t in s.SEGMENTS))
    mins = ffprobe_duration(out) / 60
    print(f"wrote {out} ({mins:.1f} min, {words} words) and transcript.md")
    if a.audio:
        dest = pathlib.Path(a.audio); dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, dest / out.name); print(f"copied to {dest / out.name}")

if __name__ == "__main__":
    main()
