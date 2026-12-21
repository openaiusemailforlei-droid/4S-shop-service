import pytest

from app.knowledge.service import KnowledgeService


class FakeEmbeddingProvider:
    def __init__(self):
        self.calls = []

    async def embed(self, texts):
        self.calls.append(list(texts))
        return [[float(len(text)), 0.0] for text in texts]


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("", []),
        ("   ", []),
        ("hello world", ["hello ", "lo wor", "world"]),
        ("abcdefghij", ["abcdef", "defghi", "ghij"]),
    ],
)
def test_chunk_text(content, expected):
    assert KnowledgeService.chunk_text(content, size=6, overlap=3) == expected


def test_chunk_text_rejects_invalid_overlap():
    with pytest.raises(ValueError, match="overlap"):
        KnowledgeService.chunk_text("some text", size=10, overlap=10)


@pytest.mark.asyncio
async def test_embedding_batches_are_bounded_and_keep_order():
    provider = FakeEmbeddingProvider()
    service = KnowledgeService(
        session=None, embedding_provider=provider, embedding_batch_size=2
    )

    vectors = await service._embed_in_batches(["a", "bb", "ccc", "dddd", "eeeee"])

    assert [len(call) for call in provider.calls] == [2, 2, 1]
    assert vectors == [[1.0, 0.0], [2.0, 0.0], [3.0, 0.0], [4.0, 0.0], [5.0, 0.0]]


@pytest.mark.asyncio
async def test_embedding_is_skipped_when_provider_is_not_configured():
    service = KnowledgeService(session=None)
    assert await service._embed_in_batches(["one", "two"]) == []
