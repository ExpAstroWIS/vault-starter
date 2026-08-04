# Updating your vault

**To get template updates, run `git pull` in your vault folder — never
re-clone.** A fresh clone is an empty vault: your notes, papers, and
personalization live only in *your* copy.

## The update routine

1. **Commit your work first.** Ask Claude: "commit my vault" (or run
   `git add -A && git commit -m "notes"` yourself). A clean working tree is
   what makes the next step painless.
2. **Pull:**

   ```bash
   git pull
   ```

   **If git stops with** `fatal: Need to specify how to reconcile divergent
   branches` — that's normal the first time you pull after making commits of
   your own. Tell git to merge (this matches the conflict advice below) by
   running, once:

   ```bash
   git config pull.rebase false
   ```

   then `git pull` again.

That's it, most of the time.

## One-time note: the August 2026 plugin unbundling

Early copies of the template shipped the community plugins' code inside the
repository; the template now ships only their settings (see GETTING-STARTED
→ *Install the community plugins*). If your clone predates this, the pull
that brings this change in will **delete the plugin code from your vault**
(files like `.obsidian/plugins/dataview/main.js`), and Obsidian will report
the plugins as failed to load — nothing is wrong. Reinstall each plugin once
from **Settings → Community plugins → Browse** (your settings are kept), and
commit. If the pull instead stops with a *modified/deleted* conflict on one of
those files, resolve it by keeping the deletion (`git rm <file>`), then
reinstall as above.

## If you get a merge conflict

A conflict means you and the template both edited the same file — typically
`CLAUDE.md`, `obsidian/Home.md`, or a skill. Keep your half unless the
incoming change is one you actually want. The easiest way is to ask Claude:

> resolve this merge, keeping my personalization

## Files that are yours alone

These are git-ignored, so template updates can never touch or conflict with
them:

- `vault.config.yaml` — your `/setup` answers
- `scripts/config.local` — your ADS token and local settings
- `.claude/memory/` — Claude's memory of your vault
- `.claude/settings.local.json` — your personal Claude Code settings
- `.claude/setup-state.json` — the `/setup` completion marker
- `.mcp.json` — your knowledge-base server registration (if you did
  [SETUP-ADVANCED](SETUP-ADVANCED.md) section 5)
- `papers/` — your PDFs

## "I re-cloned by accident"

Nothing is lost — your old folder still has everything. Copy these from the
old folder over the new clone (the git-ignored ones are **invisible to
`git status`**, so go down this list explicitly rather than trusting it):

- `obsidian/`
- `papers/`
- `vault.config.yaml`
- `scripts/config.local`
- `.claude/memory/`
- `.claude/settings.local.json` and `.claude/setup-state.json`
- `.mcp.json` (if present)
- anything else `git -C <old-folder> status` lists as modified or untracked

Then delete the old folder only once the new one looks right in Obsidian.

## ZIP users

If you downloaded the vault as a ZIP instead of cloning, there is no `git
pull`: re-downloading gets you a *second* vault, and merging your notes into
it is manual. Strongly prefer git — you can convert any time by cloning
fresh, then following the re-clone recovery recipe above to move your notes
in.
