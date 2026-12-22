---
name: podcast
description: Make an audio podcast episode (MP3) from vault content — a topic, note, paper, project, deck or digest — for listening while driving or walking. Use when the user says "make a podcast / audio episode about ...", "turn this into audio", "something I can listen to", or wants to review a topic or talk by ear. Audio is synthesized offline with Piper; nothing leaves the machine.
---

# Podcast

Turn vault content into a spoken two-host episode: a script written for the
ear, synthesized **offline with Piper** (`piper-tts`, base conda env) and
stitched into one MP3 by `scripts/build.py`. Never use a cloud TTS service
for note content (privacy rule in `CLAUDE.md`). Script prose is generated at
the Opus/Fable tier, like digests.

## 1. Gather the content

Same input types as the **digest** skill (topic, named notes, meeting note,
project, time window), plus **a deck**: its speaker notes
(`exports/<date>-<slug>/notes.js` or the `::: notes` blocks) are the best
source for reviewing a talk. For vault-wide synthesis run the digest skill
first (ephemeral) and script from its output. Every fact in the script must
trace to a note, paper or deck; keep the DR3-vs-DR4-style caveats the
sources carry.

Ask only what is genuinely open: target length (default 15–20 min;
**~155 words per minute** spoken, so 3,000 words ≈ 20 min) and, if the
sources are mixed, which thread to follow.

## 2. Write the script

Create `exports/<YYYY-MM-DD>-<slug>/script.py` (the folder name becomes the
MP3 name), in this shape:

```python
TITLE = "What's new in Gaia DR4"
EPISODE = 1                              # next free number in the vault's "Notebook podcast N" notes
NAMES = {"LEE": "Lee", "RYAN": "Ryan"}   # display names in the transcript
SAY = [(r"\bHD 114762\b", "H D one one four seven six two")]  # episode-specific pronunciations
SEGMENTS = [("LEE", "..."), ("RYAN", "..."), ...]
```

Writing for the ear:

- Two hosts, **LEE** (`en_US-lessac-medium`) asks and frames, **RYAN**
  (`en_US-ryan-high`) explains; add `VOICES = {"X": "<voice>"}` for others.
- Short spoken sentences; numbers as words ("two point eight billion",
  "sixty-six months"), dates spoken out, no symbols, no markdown, no URLs.
- Acronyms stay written normally (`DR4`, `BP/RP`, `RVS`): `build.py` reads
  known ones aloud and spells any remaining all-caps token letter by letter.
  Add odd names (catalogue IDs, package names) to `SAY`.
- Keep table names in `snake_case`; they are read with spaces.
- Open with what the episode covers and close with the takeaways; the
  source-specific caveats ("not released yet", "numbers from the DR3 docs")
  belong in the script, not only in the note.
- Hebrew: a Hebrew voice, `he_IL-saspeech-medium`, is available (see Setup).
  For a Hebrew speaker add `VOICES = {"X": "he_IL-saspeech-medium"}` and write
  that speaker's lines in Hebrew, with numbers and dates as Hebrew words.
  Unvocalized text may be mispronounced (add niqqud to a word that comes out
  wrong), and `build.py`'s pronunciation rules are English-only and untested on
  Hebrew, so run `--preview` and listen to a segment before a full build. For a
  one-off reading, pipe the text straight to
  `python -m piper -m ~/.local/share/piper/voices/he_IL-saspeech-medium.onnx -f out.wav`.
  In an English episode, still paraphrase Hebrew passages in English and keep
  the Hebrew verbatim in the note's transcript if it matters.

Check the length and the pronunciations before synthesizing:

```bash
python .claude/skills/podcast/scripts/build.py exports/<date>-<slug> --preview
```

## 3. Synthesize

```bash
python .claude/skills/podcast/scripts/build.py exports/<date>-<slug> --audio audio/
```

Run it in the background: `en_US-ryan-high` does ~10 segments a minute on
a desktop CPU (a 100-segment episode takes ~15 min). Segments are cached in
`segments/`; delete a wav to redo one line after editing it. The script
writes `<slug>.mp3` (ID3-tagged, loudness-normalized) and `transcript.md`
next to the script and copies the MP3 into the vault's git-ignored `audio/`.

## 4. Write the vault note and link it

`obsidian/Notebook podcast N - <Title>.md`, following any earlier
episode note: frontmatter (`tags: Podcast`
+ topic tags, `episode`, `voices`), the AI-generated callout naming the
sources, a one-paragraph intro with the duration and links to the companion
notes, the embed `![[<slug>.mp3]]`, a regenerate line, an *Episode
structure* list, the transcript (paste `transcript.md`, turning paper
mentions into `[[wikilinks]]`), and the changelog callout. Add backlinks
from the source notes (deck/tutorial/concept notes), marked per
`CLAUDE.md` when the note is the user's own. Then send the MP3 to the user
(SendUserFile) and say where it lives.

## Setup (once per machine)

```bash
pip install piper-tts           # base conda env; needs ffmpeg on PATH
mkdir -p ~/.local/share/piper/voices && cd ~/.local/share/piper/voices
python -m piper.download_voices en_US-lessac-medium en_US-ryan-high he_IL-saspeech-medium
```

`build.py --voices` lists what is installed.
