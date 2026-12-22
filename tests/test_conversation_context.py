from app.conversation.context import ConversationContextBuilder, estimate_tokens


def test_estimate_tokens_handles_chinese_and_english():
    assert estimate_tokens("hello world") > 0
    assert estimate_tokens("维修预约") == 4


def test_context_builder_keeps_latest_contiguous_messages_within_budget():
    builder = ConversationContextBuilder(max_tokens=512, summary_reserve=64)
    messages = [
        {"role": "user", "content": "old " * 700},
        {"role": "assistant", "content": "middle " * 700},
        {"role": "user", "content": "latest request"},
    ]
    selection = builder.build(messages, "short summary")
    assert selection.messages[-1]["content"] == "latest request"
    assert selection.omitted_messages >= 1
    assert selection.estimated_tokens <= 512


def test_context_builder_preserves_order():
    builder = ConversationContextBuilder(max_tokens=2000)
    selection = builder.build([
        {"role": "user", "content": "first"},
        {"role": "assistant", "content": "second"},
    ])
    assert [item["content"] for item in selection.messages] == ["first", "second"]


def test_context_builder_bounds_chinese_summary():
    builder = ConversationContextBuilder(max_tokens=512, summary_reserve=64)
    selection = builder.build([], "维修政策与客户历史" * 100)
    assert selection.estimated_tokens <= 64
