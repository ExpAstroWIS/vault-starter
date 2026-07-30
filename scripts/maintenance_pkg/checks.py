"""Vault consistency checks. Findings are data: {kind, path, detail}."""
import re
from pathlib import Path

from newpaper_pkg import config
from enrich_pkg import parse, links, concepts

CATEGORIES = {"work", "code ideas", "ideas", "observing", "group", "students", "proposals", "writing", "reading"}
_LINK = re.compile(r"\[\[([^\]]+?)\]\]")

# A [[target]] that is not actually a note link: external URLs (migrated
# TiddlyWiki notes use [[url|label]]), attachment/embed files, paths, and bare
# hostnames. These must not be reported as broken note links.
_URL = re.compile(r"^(?:[a-z][a-z0-9+.\-]*://|www\.|mailto:|tel:)", re.I)
_EMBED_EXT = re.compile(r"\.(?:pdf|png|jpe?g|gif|svg|webp|bmp|tiff?|mp4|mov|"
                        r"canvas|html?|base)$", re.I)
_BARE_HOST = re.compile(r"^[\w-]+(?:\.[\w-]+)+$")  # e.g. shorturls.redwerks.org


def _is_note_link(t: str) -> bool:
    """True only for targets that could plausibly resolve to a vault note."""
    if not t:
        return False
    if "://" in t or _URL.match(t):
        return False
    if "/" in t:                       # a path or URL; note titles never have '/'
        return False
    if _EMBED_EXT.search(t):           # PDF/image/canvas/base embed, not a note
        return False
    if _BARE_HOST.match(t):            # bare hostname like foo.bar.org
        return False
    return True


def _link_targets(body: str) -> list[str]:
    out = []
    for raw in _LINK.findall(body):
        # `\|` is the alias separator escaped for markdown tables — split on it
        # first so the target doesn't keep a trailing backslash.
        t = raw.split("\\|", 1)[0].split("|", 1)[0].split("#", 1)[0].strip()
        if t:
            out.append(t)
    return out


def _extra_titles() -> set:
    """Note targets that live outside obsidian/ (vault root + docs/)."""
    out = set()
    root = config.VAULT_ROOT
    for md in root.glob("*.md"):
        out.add(md.stem)
    docs = root / "docs"
    if docs.is_dir():
        for md in docs.glob("*.md"):
            out.add(md.stem)
    return out


def legitimate_targets() -> set:
    legit = set(links.all_titles()) | set(links._aliases())
    legit |= set(concepts.readable_titles())
    legit |= _extra_titles()
    return legit


def broken_links(path: Path, legit: set) -> list:
    body = path.read_text(encoding="utf-8")
    return [{"kind": "broken-link", "path": str(path), "detail": t}
            for t in _link_targets(body)
            if _is_note_link(t) and t not in legit]


def frontmatter_issues(path: Path) -> list:
    text = path.read_text(encoding="utf-8")
    fm, _ = parse.split(text)
    tags = parse._block_list(fm, "tags")
    out = []

    def need(key, kind):
        if parse._scalar(fm, key) is None:
            out.append({"kind": kind, "path": str(path), "detail": key})

    for key in ("created", "modified"):
        need(key, f"missing-{key}")
    if "Project" in tags:
        need("status", "missing-status")
        need("category", "missing-category")
    if {"todo", "task"} & set(tags):
        need("status", "missing-status")
        if "Inbox" not in tags:
            need("project", "missing-project")
            need("category", "missing-category")
        if "done" in tags and parse._scalar(fm, "completed") is None:
            out.append({"kind": "done-no-completed", "path": str(path), "detail": "completed"})
    cat = parse._scalar(fm, "category")
    if cat is not None and cat not in CATEGORIES:
        out.append({"kind": "unknown-category", "path": str(path), "detail": cat})
    return out


def integrity_issues(notes: list) -> list:
    titles = {p.stem for p in config.NOTES_DIR.rglob("*.md")}
    out = []
    for p in notes:
        text = p.read_text(encoding="utf-8")
        fm, _ = parse.split(text)
        tags = parse._block_list(fm, "tags")
        if not ({"todo", "task"} & set(tags)):
            continue
        proj = parse._scalar(fm, "project")
        if proj:
            m = _LINK.search(proj)
            if m:
                target = m.group(1).split("|", 1)[0].split("#", 1)[0].strip()
            else:
                target = proj.strip()
            if target and target not in titles:
                out.append({"kind": "dangling-project", "path": str(p), "detail": target})
        status = parse._scalar(fm, "status")
        if status == "done" and "done" not in tags:
            out.append({"kind": "status-tag-mismatch", "path": str(p), "detail": "done status, no done tag"})
        if "done" in tags and status != "done":
            out.append({"kind": "status-tag-mismatch", "path": str(p), "detail": "done tag, status not done"})
    return out


_UNSAFE = re.compile(r"[/\\:|#^\[\]]")


def _sanitize(name: str) -> str:
    """Sanitize a project name into a folder name (mirrors the board's addTask)."""
    return re.sub(r"\s+", " ", _UNSAFE.sub("-", name)).strip()


def _task_project_title(fm: str) -> str | None:
    """The project note title a task points at, from its `project:` frontmatter."""
    proj = parse._scalar(fm, "project")
    if not proj:
        return None
    m = _LINK.search(proj)
    target = m.group(1) if m else proj
    target = target.split("|", 1)[0].split("#", 1)[0].strip()
    return target or None


def misfiled_tasks(notes: list) -> list:
    """`todo` notes not under obsidian/tasks/<Project>/ (or obsidian/tasks/ when
    the project is empty/unresolved)."""
    tasks_dir = config.NOTES_DIR / "tasks"
    out = []
    for p in notes:
        text = p.read_text(encoding="utf-8")
        fm, _ = parse.split(text)
        if not ({"todo", "task"} & set(parse._block_list(fm, "tags"))):
            continue
        proj = _task_project_title(fm)
        want = tasks_dir / _sanitize(proj) if proj else tasks_dir
        if p.parent.resolve() != want.resolve():
            rel = want.relative_to(config.VAULT_ROOT)
            out.append({"kind": "misfiled-task", "path": str(p), "detail": str(rel)})
    return out


def orphans(notes: list) -> list:
    # build inbound link set across the whole vault
    linked_to = set()
    for p in config.NOTES_DIR.rglob("*.md"):
        for t in _link_targets(p.read_text(encoding="utf-8")):
            linked_to.add(t)
    out = []
    for p in notes:
        outbound = _link_targets(p.read_text(encoding="utf-8"))
        if not outbound and p.stem not in linked_to:
            out.append({"kind": "orphan", "path": str(p), "detail": p.stem})
    return out
