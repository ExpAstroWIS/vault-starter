import numpy as np

from kb_pkg.embed import Embedder


class FakeEncoder:
    def __init__(self, dim=4):
        self._dim = dim
        self.calls = []

    def encode(self, texts, normalize_embeddings=True):
        self.calls.append(list(texts))
        # deterministic vector based on text length
        return np.array([[float(len(t))] * self._dim for t in texts])

    def get_sentence_embedding_dimension(self):
        return self._dim


def test_embed_passages_shape():
    emb = Embedder(model_name="fake", encoder=FakeEncoder(dim=4))
    vecs = emb.embed_passages(["a", "bb"])
    assert len(vecs) == 2 and len(vecs[0]) == 4
    assert emb.dim == 4


def test_embed_query_adds_bge_instruction():
    enc = FakeEncoder()
    emb = Embedder(model_name="BAAI/bge-large-en-v1.5", encoder=enc)
    emb.embed_query("white dwarfs")
    assert enc.calls[-1][0].startswith("Represent this sentence")


def test_embed_query_no_instruction_for_non_bge():
    enc = FakeEncoder()
    emb = Embedder(model_name="intfloat/e5-large-v2", encoder=enc)
    emb.embed_query("white dwarfs")
    assert enc.calls[-1][0] == "white dwarfs"
