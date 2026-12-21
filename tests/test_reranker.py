import httpx
import pytest

from app.retrieval.reranker import CohereCompatibleReranker, rerank_candidates


class MockAsyncClient:
    def __init__(self, handler):
        self.handler = handler

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def post(self, url, **kwargs):
        request = httpx.Request(
            "POST",
            url,
            json=kwargs.get("json"),
            headers=kwargs.get("headers"),
        )
        return await self.handler(request)


class FakeReranker:
    async def rerank(self, query, documents, top_n):
        return [
            {"index": 1, "score": 0.95},
            {"index": 0, "score": 0.20},
        ][:top_n]


@pytest.mark.asyncio
async def test_cohere_compatible_reranker_sends_expected_payload(monkeypatch):
    async def handler(request):
        assert request.url.path == "/v2/rerank"
        assert request.read()
        assert request.headers["Authorization"] == "Bearer test-key"
        return httpx.Response(
            200,
            request=request,
            json={"results": [{"index": 1, "relevance_score": 0.9}]},
        )

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: MockAsyncClient(handler))
    provider = CohereCompatibleReranker("test-key", "https://rerank.example/v2")
    result = await provider.rerank("brake noise", ["doc a", "doc b"], 1)
    assert result == [{"index": 1, "score": 0.9}]


@pytest.mark.asyncio
async def test_rerank_candidates_reorders_and_keeps_scores():
    candidates = [{"content": "first"}, {"content": "second"}]
    result = await rerank_candidates(
        "query", candidates, FakeReranker(), lambda item: item["content"], 2
    )
    assert [item["content"] for item in result] == ["second", "first"]
    assert result[0]["rerank_score"] == 0.95


@pytest.mark.asyncio
async def test_rerank_candidates_falls_back_to_rrf_order_on_provider_error():
    class BrokenReranker:
        async def rerank(self, *_args):
            raise RuntimeError("provider unavailable")

    candidates = [{"content": "first"}, {"content": "second"}]
    result = await rerank_candidates(
        "query", candidates, BrokenReranker(), lambda item: item["content"], 1
    )
    assert result == candidates[:1]


@pytest.mark.asyncio
async def test_reranker_rejects_invalid_result_index(monkeypatch):
    async def handler(request):
        return httpx.Response(
            200,
            request=request,
            json={"results": [{"index": 4, "relevance_score": 0.9}]},
        )

    monkeypatch.setattr(httpx, "AsyncClient", lambda **_kwargs: MockAsyncClient(handler))
    provider = CohereCompatibleReranker("test-key", "https://rerank.example/v2")
    with pytest.raises(ValueError, match="invalid or duplicate"):
        await provider.rerank("query", ["only one"], 1)
