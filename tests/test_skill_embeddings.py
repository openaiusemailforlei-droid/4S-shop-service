import httpx
import pytest

from app.skills.embeddings import OpenAICompatibleEmbeddingProvider


class MockAsyncClient:
    def __init__(self, handler):
        self.handler = handler

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def post(self, url, **kwargs):
        request = httpx.Request("POST", url, json=kwargs.get("json"))
        return await self.handler(request)


@pytest.mark.asyncio
async def test_embedding_provider_parses_and_orders_vectors(monkeypatch):
    async def handler(request):
        assert request.url.path == "/v1/embeddings"
        return httpx.Response(
            200,
            request=request,
            json={
                "data": [
                    {"index": 1, "embedding": [0.2, 0.3]},
                    {"index": 0, "embedding": [0.1, 0.2]},
                ]
            },
        )

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: MockAsyncClient(handler))
    provider = OpenAICompatibleEmbeddingProvider(
        "test-key", "https://embedding.example/v1", dimensions=2
    )
    vectors = await provider.embed(["first", "second"])
    assert vectors == [[0.1, 0.2], [0.2, 0.3]]


@pytest.mark.asyncio
async def test_embedding_provider_rejects_dimension_mismatch(monkeypatch):
    async def handler(request):
        return httpx.Response(
            200, request=request, json={"data": [{"index": 0, "embedding": [0.1]}]}
        )

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: MockAsyncClient(handler))
    provider = OpenAICompatibleEmbeddingProvider(
        "test-key", "https://embedding.example/v1", dimensions=2
    )
    with pytest.raises(ValueError, match="dimension mismatch"):
        await provider.embed(["query"])
