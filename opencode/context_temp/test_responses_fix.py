import json
from types import SimpleNamespace

from astrbot.core.provider.sources.openai_responses_source import (
    ProviderOpenAIResponses,
)

fake = SimpleNamespace(
    client=SimpleNamespace(base_url=SimpleNamespace(host="api.example.test")),
    provider_config={},
    provider_settings={},
    preserve_reasoning_items=False,
    _REASONING_STATE_TYPE=ProviderOpenAIResponses._REASONING_STATE_TYPE,
    _MAX_OUTPUT_TOKENS=ProviderOpenAIResponses._MAX_OUTPUT_TOKENS,
)
state = json.dumps(
    {
        "type": ProviderOpenAIResponses._REASONING_STATE_TYPE,
        "items": [{"type": "reasoning", "content": [], "summary": []}],
    }
)
messages = [
    {
        "role": "assistant",
        "content": [
            {"type": "think", "think": "internal", "encrypted": state},
            {"type": "text", "text": "answer"},
        ],
    }
]
converted = ProviderOpenAIResponses._convert_chat_messages_to_response_input(
    fake, messages
)
print("converted:", converted)
assert converted == [
    {"type": "message", "role": "assistant", "content": "answer"}
], "reasoning item leaked into Responses input"

for extra in [{}, {"max_output_tokens": 999999}, {"max_output_tokens": 4096}]:
    snap = dict(extra)
    ProviderOpenAIResponses._apply_output_token_cap(fake, extra)
    print("cap", snap, "->", extra)
    expected = (
        16384
        if not snap or snap["max_output_tokens"] > 16384
        else snap["max_output_tokens"]
    )
    assert extra["max_output_tokens"] == expected
print("OK")
