"""Manual Sentry Agent Tracing instrumentation (sentry-sdk 3.x).

Span tree per run:
  invoke_agent QueueTrace            gen_ai.invoke_agent
   |- chat <model>                   gen_ai.chat
   |- execute_tool <tool>            gen_ai.execute_tool
   |- chat <model>                   gen_ai.chat
   ...
Model and tool spans are siblings under the agent root, so model latency
never includes tool time. Token usage comes from the provider response.
"""
import json
import os

import sentry_sdk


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
    except Exception:
        pass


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
    return sentry_sdk.start_span(
        name=f"chat {model}",
        attributes={
            "sentry.op": "gen_ai.chat",
            "gen_ai.operation.name": "chat",
            "gen_ai.provider.name": provider,
            "gen_ai.request.model": model,
            "gen_ai.agent.name": "QueueTrace",
            "gen_ai.conversation.id": conversation_id,
            "gen_ai.input.messages": json.dumps(messages)[:8000],
        },
    )


def finish_chat(span, response_model, usage, output_text, finish_reason):
    span.set_attributes({
        "gen_ai.response.model": response_model or "",
        "gen_ai.usage.input_tokens": int(usage.get("prompt_tokens", 0)),
        "gen_ai.usage.output_tokens": int(usage.get("completion_tokens", 0)),
        "gen_ai.usage.total_tokens": int(usage.get("total_tokens", 0)),
        "gen_ai.response.finish_reasons": json.dumps([finish_reason or "stop"]),
        "gen_ai.output.messages": json.dumps(
            [{"role": "assistant", "content": (output_text or "")[:2000]}]),
    })


def tool_span(tool_name, arguments, conversation_id):
    return sentry_sdk.start_span(
        name=f"execute_tool {tool_name}",
        attributes={
            "sentry.op": "gen_ai.execute_tool",
            "gen_ai.operation.name": "execute_tool",
            "gen_ai.tool.name": tool_name,
            "gen_ai.tool.call.arguments": json.dumps(arguments)[:4000],
            "gen_ai.conversation.id": conversation_id,
        },
    )


def finish_tool(span, result):
    span.set_attribute("gen_ai.tool.call.result", json.dumps(result)[:4000])


def fail_tool(span, exc):
    span.status = "error"  # sentry-sdk 3.x: status is a plain attribute
    span.set_attributes({
        "error.type": type(exc).__name__,
        "sentry.status.message": str(exc)[:500],
    })
