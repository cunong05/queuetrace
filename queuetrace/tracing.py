"""Manual Sentry Agent Tracing instrumentation (sentry-sdk 3.x).

Span tree per run:
  invoke_agent QueueTrace            gen_ai.invoke_agent
   |- chat <model>                   gen_ai.chat
   |- execute_tool <tool>            gen_ai.execute_tool
   |- chat <model>                   gen_ai.chat
   ...
Model and tool spans are siblings under the agent root, so model latency
never includes tool time. Token usage comes from the provider response.

Attribute shapes follow the official Sentry Python Agent Tracing manual
instrumentation docs (checked 21 Dec 2026): complex values are parsable
JSON strings, messages use the {role, parts} format, the system prompt
goes in gen_ai.system_instructions (not gen_ai.input.messages), and
child chat/tool spans carry gen_ai.agent.name. Truncation always happens
on the content BEFORE json.dumps, never on the dumped string, so the
JSON stays parsable even when buggy mode resends long notes.
"""
import json
import os
import sys

import sentry_sdk
import sentry_sdk.ai

AGENT_NAME = "QueueTrace"
_MAX_CONTENT_CHARS = 4000
_MAX_VALUE_CHARS = 1000


def _truncate(text, limit=_MAX_CONTENT_CHARS):
    text = text if isinstance(text, str) else json.dumps(text)
    if len(text) <= limit:
        return text
    return text[:limit] + "...[truncated]"


def _truncate_value(value, limit=_MAX_VALUE_CHARS):
    if isinstance(value, str):
        return _truncate(value, limit)
    if isinstance(value, dict):
        return {k: _truncate_value(v, limit) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_truncate_value(v, limit) for v in value]
    return value


def encode_messages(messages):
    """Split chat messages into (system_instructions, input_messages_json).

    System messages go to gen_ai.system_instructions; the rest use the
    documented {role, parts} format. Content is truncated before dumps
    so the returned JSON string is always parsable.
    """
    system_parts = []
    encoded = []
    for message in messages or []:
        role = message.get("role", "user")
        content = _truncate(message.get("content", ""))
        if role == "system":
            system_parts.append(content)
            continue
        encoded.append({
            "role": role,
            "parts": [{"type": "text", "content": content}],
        })
    system_instructions = "\n".join(system_parts) or None
    return system_instructions, json.dumps(encoded)


def encode_output(text):
    return json.dumps([{
        "role": "assistant",
        "parts": [{"type": "text", "content": _truncate(text or "", 2000)}],
    }])


def encode_json_value(value):
    return json.dumps(_truncate_value(value))


def init_sentry(release="queuetrace@0.1.0"):
    dsn = os.environ.get("SENTRY_DSN") or None
    sentry_sdk.init(
        dsn=dsn,
        traces_sample_rate=1.0,
        release=release,
        data_collection={"gen_ai": {"inputs": True, "outputs": True}},
    )
    return bool(dsn)


def set_conversation(conversation_id):
    try:
        sentry_sdk.ai.set_conversation_id(conversation_id)
    except Exception as exc:  # keep the run alive, but stay diagnosable
        print(f"warning: set_conversation_id failed: {exc}",
              file=sys.stderr)


def agent_span(name, conversation_id):
    return sentry_sdk.start_span(
        name=f"invoke_agent {name}",
        attributes={
            "sentry.op": "gen_ai.invoke_agent",
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": name,
            "gen_ai.conversation.id": conversation_id,
        },
    )


def chat_span(model, provider, messages, conversation_id):
    system_instructions, input_messages = encode_messages(messages)
    attributes = {
        "sentry.op": "gen_ai.chat",
        "gen_ai.operation.name": "chat",
        "gen_ai.provider.name": provider,
        "gen_ai.request.model": model,
        "gen_ai.agent.name": AGENT_NAME,
        "gen_ai.conversation.id": conversation_id,
        "gen_ai.input.messages": input_messages,
    }
    if system_instructions:
        attributes["gen_ai.system_instructions"] = system_instructions
    return sentry_sdk.start_span(name=f"chat {model}",
                                 attributes=attributes)


def finish_chat(span, response_model, usage, output_text, finish_reason):
    span.set_attributes({
        "gen_ai.response.model": response_model or "",
        "gen_ai.usage.input_tokens": int(usage.get("prompt_tokens", 0)),
        "gen_ai.usage.output_tokens": int(usage.get("completion_tokens", 0)),
        "gen_ai.usage.total_tokens": int(usage.get("total_tokens", 0)),
        "gen_ai.response.finish_reasons": json.dumps([finish_reason or "stop"]),
        "gen_ai.output.messages": encode_output(output_text),
    })


def tool_span(tool_name, arguments, conversation_id):
    return sentry_sdk.start_span(
        name=f"execute_tool {tool_name}",
        attributes={
            "sentry.op": "gen_ai.execute_tool",
            "gen_ai.operation.name": "execute_tool",
            "gen_ai.agent.name": AGENT_NAME,
            "gen_ai.tool.name": tool_name,
            "gen_ai.tool.call.arguments": encode_json_value(arguments),
            "gen_ai.conversation.id": conversation_id,
        },
    )


def finish_tool(span, result):
    span.set_attribute("gen_ai.tool.call.result", encode_json_value(result))


def fail_tool(span, exc):
    span.status = "error"  # sentry-sdk 3.x: status is a plain attribute
    span.set_attributes({
        "error.type": type(exc).__name__,
        "sentry.status.message": str(exc)[:500],
    })
