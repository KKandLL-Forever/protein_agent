import json
from typing import TypedDict, Literal, Any


class ServerEvent(TypedDict, total=False):
    type: Literal[
        "token",
        "reasoning_token",
        "reasoning_done",
        "tool_call",
        "tool_result",
        "plan",
        "message_done",
        "error",
        "done",
    ]
    content: str
    id: str
    name: str
    args: dict[str, Any]
    result: dict[str, Any]
    plan: dict[str, Any]
    error: str
    message: str


def encode_sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
