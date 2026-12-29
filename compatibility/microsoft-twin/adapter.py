"""Local protocol adapter. No network transport, credentials or execution from model data."""

from assemble import check


def outbound(rule, method, path, request):
    sel, opt = rule["select"], rule["nest"]
    check(method == sel["method"] == "POST" and path == sel["from"] == "/chat", "unexpected client route")
    check(
        sel["to"] == "/chat/stream" and sel["stream"] is True and opt["into"] == "overrides",
        "invalid target",
    )
    check(
        set(request) == {"stream", "messages", "context"} and request["stream"] is True, "request fields"
    )
    turns, settings = request["messages"], request["context"]
    check(
        isinstance(turns, list) and turns and turns[-1].get("role") == "user",
        "empty or unfinished question",
    )
    for item in turns:
        check(
            set(item) == {"role", "content"}
            and item["role"] in {"user", "assistant"}
            and isinstance(item["content"], str),
            "unexpected message",
        )
    check(isinstance(settings, dict), "expected options")
    allowed = set(opt["allow"])
    check(
        allowed
        == {
            "top",
            "semantic_ranker",
            "semantic_captions",
            "retrieval_mode",
            "suggest_followup_questions",
        },
        "model option set",
    )
    check(set(settings) == allowed | set(opt["ignoreDefaults"]), "unknown or missing options")
    for k, v in opt["ignoreDefaults"].items():
        check(settings[k] == v, "unsupported nondefault option " + k)
    check(
        type(settings["top"]) is int
        and settings["top"] > 0
        and settings["retrieval_mode"] in ("hybrid", "text", "vectors"),
        "retrieval options",
    )
    check(all(type(settings[k]) is bool for k in allowed - {"top", "retrieval_mode"}), "boolean options")
    return sel["to"], {
        "messages": turns,
        "context": {opt["into"]: {k: settings[k] for k in opt["allow"]}},
    }


def inbound(rule, mime, records):
    mapping = rule["translate"]
    check(mime == rule["serve"]["contentType"] == "application/json-lines", "missing stream")
    check(mapping["destination"] == ["choices", 0, "delta", "content"], "unsupported client encoding")
    chunks = []
    for row in records:
        kind = row.get("type")
        if kind == mapping["context"]:
            # Server-only diagnostics and conversation identifiers are not user-facing text.
            meta = row.get("context")
            check(isinstance(meta, dict), "invalid context")
            check(not meta.get(mapping["followups"]), "follow-up metadata needs a separate mapping")
            sources = meta.get("data_points")
            check(
                sources is None
                or isinstance(sources, dict)
                and all(value is None or value == [] for value in sources.values()),
                "sources need a separate mapping",
            )
        elif kind == mapping["text"]:
            text = row.get(mapping["field"])
            check(isinstance(text, str), "delta must be text")
            check(
                not any(ch in text for ch in "0123456789")
                and not any(tag in text for tag in ("Next", "<", ">", "[", "]")),
                "Requires a richer renderer",
            )
            if text:
                chunks.append({"choices": [{"delta": {"content": text}}]})
        else:
            raise ValueError("unsupported record")
    check(chunks, "empty service result")
    return chunks
