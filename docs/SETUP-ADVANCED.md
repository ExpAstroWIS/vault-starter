# Advanced setup — the machinery layer

The baseline skills work with nothing but Obsidian and Claude Code. Six
skills need more: `/newpaper`, `/arxiv-digest`, `/citations`, and `/export`
run Python scripts, `/ask` needs a local semantic index, and `/podcast`
needs a local speech synthesizer. This page sets
all of that up. Do the sections in order; stop whenever you have what you
need (the SciX-dependent skills work after section 4; `/ask` needs section 5;
`/export` extras are section 6; `/podcast` is section 7).

One tip up front: the skills call `python` directly, so launch `claude` from
a shell where the `astro` environment is active (`conda activate astro`; on
Windows, use the Anaconda Prompt).

## 1. Install conda

Install either [Miniconda](https://www.anaconda.com/download/success) or
[Miniforge](https://conda-forge.org/download/):

- **Linux / macOS** — download the installer script and run it in a terminal,
  accepting the shell initialization it offers.
- **Windows** — run the graphical installer, then use the **Anaconda Prompt**
  from the Start menu for all `conda` commands below. (Prefer PowerShell? Run
  `conda init powershell` once in the Anaconda Prompt, then reopen
  PowerShell.)

## 2. Create the two environments

From any terminal with conda available:

```bash
conda create -n astro python=3.12
conda run -n astro python -m pip install requests pyyaml pymupdf
```

(That package list is what the vault's scripts import: `requests` for
ADS/arXiv calls, `pyyaml` for config and frontmatter, and `pymupdf` for PDF
annotation checks.)

Then the second, heavier environment used only by the knowledge-base index:

```bash
conda create -n kb python=3.12
conda run -n kb python -m pip install -r scripts/kb_pkg/requirements.txt
```

Run the `pip install -r` line from the vault folder (so the
`scripts/kb_pkg/requirements.txt` path resolves).

## 3. SciX (ADS) API token

`/newpaper`, `/arxiv-digest`, and `/citations` talk to the API of SciX, the
successor of NASA ADS. An existing ADS account and token keep working.

1. Create a free account at [scixplorer.org](https://scixplorer.org), then
   open [Settings → API Token](https://scixplorer.org/user/settings/token)
   and generate one.
2. In the vault folder, copy the config template:
   - Linux / macOS: `cp scripts/config.local.example scripts/config.local`
   - Windows: `copy scripts\config.local.example scripts\config.local`
3. Open `scripts/config.local` and paste your token into the `ADS_DEV_KEY`
   line. The file is git-ignored — your key never leaves your machine.

## 4. Verify

From the vault folder:

```bash
conda run -n astro python scripts/newpaper.py --help
```

If you see the usage text, the machinery layer is working — `/newpaper`,
`/arxiv-digest`, and `/citations` are ready.

## 5. The knowledge-base index (for `/ask`)

`/ask` answers questions from your own notes and papers via a local semantic
index. Everything is on-device: the index and the servers below never leave
`127.0.0.1`.

### Build the index

From the vault folder:

```bash
cd scripts
conda run -n kb python -m kb_pkg.index
```

The first build embeds every note and PDF — on CPU (the default) this can
take a long time with a large library. If you have an NVIDIA GPU, add
`KB_DEVICE = "auto"` to `scripts/config.local` and see
`scripts/kb_pkg/README.md` for making sure the CUDA-enabled `torch` is
installed. Re-run the same command any time to pick up new papers and notes —
it's incremental.

### Register the search server with Claude Code

Claude reaches the index through an MCP server. Create a file named
`.mcp.json` at the vault root (it isn't shipped because the paths in it are
specific to your machine) containing — with `<vault>` replaced by the full
path to your vault folder:

```json
{
  "mcpServers": {
    "notebook-kb": {
      "command": "conda",
      "args": ["run", "-n", "kb", "--no-capture-output",
               "python", "-m", "kb_pkg.server"],
      "cwd": "<vault>/scripts"
    }
  }
}
```

(If `conda` isn't on your PATH — common on Windows — set `"command"` to the
full path of the `kb` environment's `python` instead, with
`"args": ["-m", "kb_pkg.server"]`; find it with `conda run -n kb python -c
"import sys; print(sys.executable)"`.)

The paths in this file are absolute: if you ever rename or move the vault
folder, update `.mcp.json` to match — otherwise `/ask` silently stops
working.

Restart `claude` and approve the new MCP server when prompted. `/ask` now
works.

### Optional: the "Related (KB)" footer

Paper notes in Obsidian show a *Related (KB)* footer — nearest neighbors from
the index. It's backed by a small local HTTP server; when the server isn't
running the footer is **silently absent** (nothing breaks). Start it manually
with:

```bash
cd scripts
conda run -n kb python -m kb_pkg.http_server   # 127.0.0.1:8765
```

To start it automatically at login:

- **Linux** (systemd user unit):

  > **Check before you write.** If
  > `~/.config/systemd/user/kb-related.service` already exists, look at it first
  > — `ls -l` it. Some setups make that path a **symlink into a vault**, and
  > writing "the file" then overwrites the real unit inside that vault (and
  > repoints a working server at the wrong folder). Remove or rename the old
  > entry deliberately instead of clobbering it.

  Save as `~/.config/systemd/user/kb-related.service` (adjust the two paths;
  find your env's python with `conda run -n kb which python`):

  ```ini
  [Unit]
  Description=KB related-notes HTTP endpoint (127.0.0.1 only)

  [Service]
  WorkingDirectory=<vault>/scripts
  Environment=KB_DEVICE=cpu
  ExecStart=<kb-env-python> -m kb_pkg.http_server --port 8765
  Restart=on-failure

  [Install]
  WantedBy=default.target
  ```

  Then `systemctl --user daemon-reload && systemctl --user enable --now
  kb-related.service`.

- **macOS** (launchd) — save a plist as
  `~/Library/LaunchAgents/local.kb-related.plist` with
  `ProgramArguments` = [`<kb-env-python>`, `-m`, `kb_pkg.http_server`],
  `WorkingDirectory` = `<vault>/scripts`, and `RunAtLoad` = true; then
  `launchctl load ~/Library/LaunchAgents/local.kb-related.plist`.

- **Windows** (Task Scheduler) — in an Anaconda Prompt:

  ```bat
  schtasks /create /tn "KB related server" /sc onlogon ^
    /tr "cmd /c cd /d <vault>\scripts && conda run -n kb python -m kb_pkg.http_server"
  ```

## 6. Export extras (for `/export`)

`/export` turns vault content into slides and documents. It degrades
gracefully — missing tools just remove the corresponding output formats — so
install only what you'll use:

- **pandoc** (DOCX/ODT/PPTX/Beamer) — Linux: `sudo apt install pandoc`;
  macOS: `brew install pandoc`; Windows: installer from
  [pandoc.org](https://pandoc.org/installing.html).
- **A LaTeX distribution** (PDF output) — Linux:
  `sudo apt install texlive-xetex`; macOS: [MacTeX](https://tug.org/mactex/);
  Windows: [MiKTeX](https://miktex.org/download).
- **Marp CLI** (Marp slide decks) — any OS with Node.js:
  `npm install -g @marp-team/marp-cli`.
- **Chrome or Chromium** (PDF, the default document format) —
  `/export` renders the document to HTML with pandoc and prints it to PDF
  with a headless browser; it looks for `google-chrome`, `chromium`, or
  `chromium-browser` on your PATH. The HTML page needs only pandoc.

## 7. Speech synthesis (for `/podcast`)

`/podcast` writes a two-host script from your notes and reads it aloud with
Piper (`piper-tts`), a text-to-speech engine
that runs entirely on your machine — no note content is sent anywhere. It
needs `ffmpeg` on your PATH (Linux: `sudo apt install ffmpeg`; macOS:
`brew install ffmpeg`; Windows: `winget install ffmpeg`) and two voices:

```bash
pip install piper-tts
mkdir -p ~/.local/share/piper/voices && cd ~/.local/share/piper/voices
python -m piper.download_voices en_US-lessac-medium en_US-ryan-high
```

Install `piper-tts` into the Python environment you launch `claude` from, so
that the `piper` command is on your PATH. Episodes land in `exports/` and a
copy of each MP3 in `audio/`; both folders are git-ignored.
