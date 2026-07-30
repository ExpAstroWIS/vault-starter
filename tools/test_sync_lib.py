# tools/test_sync_lib.py
# Fixtures use only synthetic names (Jane Doe, Vex, O'Hara) so that the
# privacy gate (--check) over this committed tree can never self-flag.
from pathlib import Path
import sync_lib


RULES = [("/data/vault/scripts", "scripts"), ("Jane", "the user"), ("Doe", "Author")]


def test_apply_rules_in_order_all_occurrences():
    out = sync_lib.apply_rules("Jane Doe ran /data/vault/scripts twice: /data/vault/scripts", RULES)
    assert out == "the user Author ran scripts twice: scripts"


def test_load_rules_and_denylist(tmp_path):
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - find: \"A\"\n    replace: \"B\"\n", encoding="utf-8")
    (tmp_path / "denylist.txt").write_text("# c\nSecret\n\nName\n", encoding="utf-8")
    assert sync_lib.load_rules(tmp_path / "rules.yaml") == [("A", "B")]
    assert sync_lib.load_denylist(tmp_path / "denylist.txt") == ["Secret", "Name"]


def _mini_vault(tmp_path):
    v = tmp_path / "vault"
    (v / ".claude/skills/demo").mkdir(parents=True)
    (v / ".claude/skills/demo/SKILL.md").write_text("Jane's skill", encoding="utf-8")
    (v / ".claude/sync").mkdir()
    (v / ".claude/sync/rules.yaml").write_text("rules: []", encoding="utf-8")
    (v / "scripts").mkdir()
    (v / "scripts/ok.py").write_text("print('hi')", encoding="utf-8")
    (v / "scripts/config.local").write_text("KEY = 'secret'", encoding="utf-8")
    (v / "scripts/flagme.py").write_text("proposal deadlines", encoding="utf-8")
    return v


MANIFEST = {
    "copy": [".claude/skills", "scripts"],
    "strip": ["scripts/config.local", ".claude/sync"],
    "flag": ["scripts/flagme.py"],
}


def test_plan_copies_strips_and_flags(tmp_path):
    v = _mini_vault(tmp_path)
    plans, missing = sync_lib.plan_copies(MANIFEST, v)
    assert missing == []
    rels = {str(p["dest"]) for p in plans}
    assert ".claude/skills/demo/SKILL.md" in rels
    assert "scripts/ok.py" in rels
    assert "scripts/config.local" not in rels
    assert ".claude/sync/rules.yaml" not in rels
    flagged = {str(p["dest"]) for p in plans if p["flagged"]}
    assert flagged == {"scripts/flagme.py"}


def test_missing_copy_entry_reported(tmp_path):
    v = _mini_vault(tmp_path)
    manifest = dict(MANIFEST, copy=MANIFEST["copy"] + ["obsidian/NoSuch.base"])
    plans, missing = sync_lib.plan_copies(manifest, v)
    assert missing == ["obsidian/NoSuch.base"]
    assert not any("NoSuch" in str(p["dest"]) for p in plans)
    t = tmp_path / "template"
    t.mkdir()
    report = sync_lib.run_sync(manifest, v, t, [])
    assert report["missing"] == ["obsidian/NoSuch.base"]


def test_run_sync_applies_rules_and_reports(tmp_path):
    v = _mini_vault(tmp_path)
    t = tmp_path / "template"
    t.mkdir()
    report = sync_lib.run_sync(MANIFEST, v, t, [("Jane's", "the user's")])
    assert (t / ".claude/skills/demo/SKILL.md").read_text(encoding="utf-8") == "the user's skill"
    assert not (t / "scripts/config.local").exists()
    assert [str(f) for f in report["flagged"]] == ["scripts/flagme.py"]
    assert report["missing"] == []


def test_privacy_scan_hits_and_clean(tmp_path):
    root = tmp_path / "t"
    (root / "sub").mkdir(parents=True)
    (root / "sub/a.md").write_text("mentions Doe here", encoding="utf-8")
    (root / ".git").mkdir()
    (root / ".git/x").write_text("Doe", encoding="utf-8")
    hits = sync_lib.privacy_scan(root, ["Doe"], skip_dirs={".git"})
    assert hits == [(root / "sub/a.md", "Doe")]
    (root / "sub/a.md").write_text("clean", encoding="utf-8")
    assert sync_lib.privacy_scan(root, ["Doe"], skip_dirs={".git"}) == []
    # Amendment: word-boundary, case-insensitive matching.
    (root / "sub/b.md").write_text("convex", encoding="utf-8")
    assert sync_lib.privacy_scan(root, ["Vex"], skip_dirs={".git"}) == []
    (root / "sub/c.md").write_text("DOE", encoding="utf-8")
    assert (root / "sub/c.md", "doe") in sync_lib.privacy_scan(
        root, ["doe"], skip_dirs={".git"})
    (root / "sub/d.md").write_text("O'Hara", encoding="utf-8")
    assert (root / "sub/d.md", "O'Hara") in sync_lib.privacy_scan(
        root, ["O'Hara"], skip_dirs={".git"})


def test_privacy_scan_compound_entry_matches_inside_path(tmp_path):
    # Regression: a mixed-case compound entry (e.g. a mount-point name like
    # "VexP1") must fire on a path-like string — "/" is a word boundary on
    # both sides, so the lookarounds anchor. The plain surname ("Vex") must
    # NOT fire there: "P1" makes it one word, which is why the compound needs
    # its own denylist entry.
    root = tmp_path / "t"
    root.mkdir()
    (root / "a.md").write_text("see /mnt/VexP1/x for data", encoding="utf-8")
    assert sync_lib.privacy_scan(root, ["VexP1"], skip_dirs=set()) == \
        [(root / "a.md", "VexP1")]
    assert sync_lib.privacy_scan(root, ["Vex"], skip_dirs=set()) == []


def test_scan_text_word_boundary_case_insensitive():
    text = "diff: +cd /mnt/VexP1/x\n+convex hull\n+DOE was here\n"
    assert sync_lib.scan_text(text, ["VexP1", "Vex", "doe", "O'Hara"]) == \
        ["VexP1", "doe"]
    assert sync_lib.scan_text("all clean", ["Vex"]) == []
