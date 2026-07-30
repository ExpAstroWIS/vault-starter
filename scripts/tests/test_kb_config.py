from pathlib import Path

from kb_pkg import config


def test_paths_point_into_vault():
    assert config.PAPERS_DIR.name == "papers"
    assert config.NOTES_DIR.name == "obsidian"
    assert config.INDEX_DIR == config.VAULT_ROOT / "scripts" / "kb_pkg" / "index"


def test_defaults_when_key_absent(monkeypatch):
    monkeypatch.setattr(config, "_get", lambda key: None)
    assert config.embedding_model() == "BAAI/bge-large-en-v1.5"
    assert config.reranker_model() is None
    assert config.default_k() == 12


def test_config_local_override(monkeypatch):
    values = {"KB_EMBEDDING_MODEL": "intfloat/e5-large-v2", "KB_DEFAULT_K": "20"}
    monkeypatch.setattr(config, "_get", lambda key: values.get(key))
    assert config.embedding_model() == "intfloat/e5-large-v2"
    assert config.default_k() == 20
