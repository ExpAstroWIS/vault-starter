# scripts/tests/test_maintenance_checks.py
from pathlib import Path
from maintenance_pkg import checks


def test_broken_links_flags_unknown_target(tmp_path):
    p = tmp_path / "n.md"
    p.write_text("see [[Real Note]] and [[Nope Missing]]")
    legit = {"Real Note"}
    out = checks.broken_links(p, legit)
    assert [f["detail"] for f in out] == ["Nope Missing"]


def test_broken_links_strips_alias_and_heading(tmp_path):
    p = tmp_path / "n.md"
    p.write_text("[[Real Note|shown]] [[Real Note#Section]]")
    assert checks.broken_links(p, {"Real Note"}) == []


def test_broken_links_ignores_external_urls(tmp_path):
    """Migrated TiddlyWiki notes use [[url|label]] for external links."""
    p = tmp_path / "n.md"
    p.write_text("[[https://example.com/x|label]] [[http://a.b/c]] [[www.foo.com]]")
    assert checks.broken_links(p, set()) == []


def test_broken_links_ignores_embeds_and_paths(tmp_path):
    p = tmp_path / "n.md"
    p.write_text("![[paper.pdf]] [[vault.canvas]] [[Papers.base]] "
                 "[[img.PNG]] [[some/path/file]]")
    assert checks.broken_links(p, set()) == []


def test_broken_links_ignores_bare_domain(tmp_path):
    p = tmp_path / "n.md"
    p.write_text("[[shorturls.redwerks.org]]")
    assert checks.broken_links(p, set()) == []


def test_broken_links_still_flags_real_wikilink(tmp_path):
    p = tmp_path / "n.md"
    p.write_text("[[Author et al (2020) - BibTeX]] and [[https://ok.com|x]]")
    out = checks.broken_links(p, set())
    assert [f["detail"] for f in out] == ["Author et al (2020) - BibTeX"]


def test_extra_titles_includes_root_and_docs(tmp_path, monkeypatch):
    (tmp_path / "obsidian").mkdir()
    (tmp_path / "CLAUDE.md").write_text("x")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "DECISIONS.md").write_text("x")
    monkeypatch.setattr(checks.config, "VAULT_ROOT", tmp_path)
    extra = checks._extra_titles()
    assert "CLAUDE" in extra and "DECISIONS" in extra


def test_frontmatter_task_missing_project(tmp_path):
    p = tmp_path / "t.md"
    p.write_text('---\ntitle: T\ntags:\n  - todo\nstatus: todo\ncategory: work\n'
                 'created: "x"\nmodified: "y"\n---\n')
    kinds = {f["kind"] for f in checks.frontmatter_issues(p)}
    assert "missing-project" in kinds


def test_frontmatter_unknown_category(tmp_path):
    p = tmp_path / "t.md"
    p.write_text('---\ntitle: T\ntags:\n  - Project\nstatus: active\n'
                 'category: bogus\ncreated: "x"\nmodified: "y"\n---\n')
    kinds = {f["kind"] for f in checks.frontmatter_issues(p)}
    assert "unknown-category" in kinds


def test_integrity_dangling_project(tmp_path, monkeypatch):
    """todo task whose project: points at a non-existent note → dangling-project."""
    task = tmp_path / "My Task.md"
    task.write_text(
        '---\ntitle: My Task\ntags:\n  - todo\nstatus: todo\ncategory: work\n'
        'project: "[[Missing Project]]"\ncreated: "x"\nmodified: "y"\n---\n'
    )
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    out = checks.integrity_issues([task])
    assert len(out) == 1
    assert out[0]["kind"] == "dangling-project"
    assert out[0]["detail"] == "Missing Project"


def test_integrity_status_tag_mismatch(tmp_path, monkeypatch):
    """todo task with status: done but no done tag → status-tag-mismatch."""
    task = tmp_path / "My Task.md"
    task.write_text(
        '---\ntitle: My Task\ntags:\n  - todo\nstatus: done\ncategory: work\n'
        'project: "[[Some Project]]"\ncreated: "x"\nmodified: "y"\n---\n'
    )
    proj = tmp_path / "Some Project.md"
    proj.write_text('---\ntitle: Some Project\ntags:\n  - Project\n---\n')
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    out = checks.integrity_issues([task])
    kinds = [f["kind"] for f in out]
    assert "status-tag-mismatch" in kinds
    assert "dangling-project" not in kinds


def test_integrity_no_finding_for_existing_project(tmp_path, monkeypatch):
    """todo task whose project: [[Real Project]] exists → no dangling-project."""
    task = tmp_path / "My Task.md"
    task.write_text(
        '---\ntitle: My Task\ntags:\n  - todo\nstatus: todo\ncategory: work\n'
        'project: "[[Real Project]]"\ncreated: "x"\nmodified: "y"\n---\n'
    )
    proj = tmp_path / "Real Project.md"
    proj.write_text('---\ntitle: Real Project\ntags:\n  - Project\n---\n')
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    out = checks.integrity_issues([task])
    assert all(f["kind"] != "dangling-project" for f in out)


def test_orphan_detection(tmp_path, monkeypatch):
    lonely = tmp_path / "Lonely.md"
    lonely.write_text("---\ntitle: Lonely\n---\nno links here")
    linker = tmp_path / "Linker.md"
    linker.write_text("---\ntitle: Linker\n---\nsee [[Something Else]]")
    monkeypatch.setattr(checks.config, "NOTES_DIR", tmp_path)
    out = checks.orphans([lonely, linker])
    assert {Path(f["path"]).name for f in out} == {"Lonely.md"}
