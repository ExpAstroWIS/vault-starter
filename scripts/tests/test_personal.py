import personal


def _write(tmp_path, text):
    cfg = tmp_path / "vault.config.yaml"
    cfg.write_text(text, encoding="utf-8")
    return cfg


def test_parse_scalars_and_quotes(tmp_path, monkeypatch):
    cfg = _write(tmp_path, 'author_surname: "Author"\ninstitution: Synthetic Institute\n')
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.load() == {"author_surname": "Author", "institution": "Synthetic Institute"}
    assert personal.author_surname() == "Author"


def test_parse_inline_list_and_comments(tmp_path, monkeypatch):
    cfg = _write(tmp_path, "# comment\nresearch_areas: [white dwarfs, 'DWDs', \"IFMR\"]\n\n")
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.load()["research_areas"] == ["white dwarfs", "DWDs", "IFMR"]


def test_missing_file_gives_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(personal, "CONFIG_PATH", tmp_path / "nope.yaml")
    assert personal.load() == {}
    assert personal.author_surname() == ""
    assert personal.creator() == ""


def test_creator(tmp_path, monkeypatch):
    cfg = _write(tmp_path, 'creator: "Jane"\n')
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.creator() == "Jane"


def test_topic_queries_inline_list_with_ads_syntax(tmp_path, monkeypatch):
    cfg = _write(tmp_path, 'topic_queries: [abs:"white dwarfs", exoplanet atmospheres]\n')
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.topic_queries() == ['abs:"white dwarfs"', "exoplanet atmospheres"]


def test_topic_queries_defaults_to_empty_list(tmp_path, monkeypatch):
    monkeypatch.setattr(personal, "CONFIG_PATH", tmp_path / "nope.yaml")
    assert personal.topic_queries() == []
    cfg = _write(tmp_path, 'author_surname: "Doe"\n')
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.topic_queries() == []


def test_topic_queries_scalar_value_treated_as_unset(tmp_path, monkeypatch):
    cfg = _write(tmp_path, "topic_queries: oops-not-a-list\n")
    monkeypatch.setattr(personal, "CONFIG_PATH", cfg)
    assert personal.topic_queries() == []
