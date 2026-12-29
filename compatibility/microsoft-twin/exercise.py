"""Send real client requests through selected Microsoft routes and compare visible results."""

import argparse
import asyncio
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

import control
from adapter import inbound, outbound
from assemble import check, resolve
from project import restore

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "twin-01"))
from compare import capture
from demo import MODEL, catalog, lab

HERE = Path(__file__).resolve().parent


def guard_cases(rules, example):
    corrected = {"type": "response.output_text.delta", "delta": "test"}
    unknown = {"type": "unexpected"}
    probes = {
        "unknown field": lambda: outbound(rules, "POST", "/chat", dict(example, extra=True)),
        "client identity": lambda: outbound(
            rules, "POST", "/chat", dict(example, context=dict(example["context"], auth_claims={}))
        ),
        "custom prompt": lambda: outbound(
            rules,
            "POST",
            "/chat",
            dict(example, context=dict(example["context"], prompt_template="alter")),
        ),
        "unknown frame": lambda: inbound(rules, "application/json-lines", [corrected, unknown]),
        "numeric delta": lambda: inbound(
            rules, "application/json-lines", [dict(corrected, delta="Case 42")]
        ),
        "empty output": lambda: inbound(rules, "application/json-lines", []),
        "unmapped citations": lambda: inbound(
            rules,
            "application/json-lines",
            [corrected, {"type": "response.context", "context": {"data_points": {"texts": ["doc"]}}}],
        ),
        "unmapped suggestions": lambda: inbound(
            rules,
            "application/json-lines",
            [corrected, {"type": "response.context", "context": {"followup_questions": ["next"]}}],
        ),
        "wrong type": lambda: inbound(rules, "application/json", [corrected]),
    }
    passed = []
    for k, probe in probes.items():
        try:
            probe()
        except ValueError:
            passed.append(k)
        else:
            raise AssertionError(k)
    return passed


def session(browser, url, model, client, adapt, pool):
    ctx = browser.new_context(service_workers="block")
    page = ctx.new_page()
    page.set_default_timeout(6000)
    requests, traces, errors, outcomes = [], [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    rule = model["adapter"]

    def intercept(route):
        request = route.request
        if not request.url.startswith(url + "/"):
            errors.append("network attempt")
            return route.abort()
        if request.url == url + "/twin/model.json":
            return route.fulfill(json=model["client"])
        if request.method != "POST":
            return route.continue_()
        try:
            body = request.post_data_json
            requests.append(body)
            path = request.url.removeprefix(url + "/fixture")
            target, data = outbound(rule, request.method, path, body) if adapt else (path, body)
            status, mime, rows, obs = pool.submit(asyncio.run, control.call(target, data)).result(
                timeout=6
            )
            check(status == 200 and obs["identity_from_host"], "control transport")
            check(obs["messages"] == body["messages"], "history changed")
            frames = inbound(rule, mime, rows) if adapt else rows
            traces.append(
                dict(
                    route=target,
                    status=status,
                    mime=mime,
                    frames=[x.get("type", "object") for x in rows],
                    settings=obs["options"],
                    messages=len(obs["messages"]),
                    server_stream=obs["stream"],
                )
            )
            text = "".join(json.dumps(row) + "\n" for row in frames)
            if adapt:
                check("local-only-" not in text, "metadata in client result")
                selected = {k: body["context"][k] for k in rule["nest"]["allow"]}
                check(obs["options"] == selected and obs["stream"] is True, "settings dropped")
            return route.fulfill(
                status=200, content_type="application/x-ndjson" if adapt else mime, body=text
            )
        except Exception as err:
            errors.append(str(err))
            return route.abort()

    page.route("**/*", intercept)
    page.goto(url + "/" + client + "/")
    tid = page.get_by_test_id
    field = tid("question-input")
    expect(tid("default-question")).to_have_count(3)
    steps = ["Initial question", "Follow up", "Fresh question"] if adapt else ["Initial question"]
    for i, q in enumerate(steps):
        if i == 2:
            tid("chat-reset-button").click()
            expect(tid("default-question")).to_have_count(3)
        field.fill(q)
        tid("submit-question-button").click()
        expect(field).to_have_value("")
        expect(field).to_be_enabled()
        check(not errors, errors)
        view = capture(page, client)
        last = view["thread"][-1]
        check(last["role"] == "assistant" and len(requests) == i + 1, "missing reply")
        outcomes.append({"answer": last["text"], "error": last["error"], "entries": len(view["thread"])})
        if adapt:
            check(
                last["text"] == ("History received." if i == 1 else "Local answer.")
                and not last["error"],
                "adapted reply mismatch",
            )
        else:
            check(
                not last["text"]
                and last["error"]
                and traces[0]["settings"] == {}
                and traces[0]["server_stream"] is False,
                "expected direct incompatibility not reproduced",
            )
    if adapt:
        check([t["messages"] for t in traces] == [1, 3, 1], "reset did not clear prior context")
        check(
            requests[1]["messages"][1] == {"role": "assistant", "content": "Local answer.\n\n"},
            "separator mismatch",
        )
    ctx.close()
    return {"http": traces, "ui": outcomes}, requests


def recorded_case(browser, url, rules):
    raw = (HERE / "fixtures/chat-followup.jsonlines").read_bytes()
    check(
        hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        == "11b8267b010a136e14c92d7e2ba1ec6dcc01cee2",
        "A04 fixture changed",
    )
    rows = [json.loads(line) for line in raw.splitlines()]
    text = "".join(row.get("delta", "") for row in rows)
    questions = rows[-1]["context"]["followup_questions"]
    citations = rows[0]["context"]["data_points"]["citations"]
    try:
        inbound(rules, "application/json-lines", rows)
    except ValueError as exc:
        hold = str(exc)
    else:
        raise AssertionError("review changed scope of the adapter")
    # Counterexample only. Translate the envelope, discard context, and observe loss.
    ctx = browser.new_context(service_workers="block")
    page = ctx.new_page()
    failures = []

    def route(r):
        if not r.request.url.startswith(url + "/"):
            failures.append("outbound request")
            return r.abort()
        if r.request.method == "POST":
            return r.fulfill(
                content_type="application/x-ndjson",
                body=json.dumps({"choices": [{"delta": {"content": text}}]}) + "\n",
            )
        return r.continue_()

    page.route("**/*", route)
    page.on("pageerror", lambda e: failures.append(str(e)))
    page.goto(url + "/original/")
    tid = page.get_by_test_id
    field = tid("question-input")
    field.fill("Recorded example")
    tid("submit-question-button").click()
    expect(field).to_have_value("")
    expect(field).to_be_enabled()
    view = capture(page, "original")
    check(not failures, failures)
    last = view["thread"][-1]
    facts = {
        "visible_answer": last["text"] if last["role"] == "assistant" else "",
        "citations": tid("citation").count(),
        "suggestions": tid("followUpQuestion").count(),
    }
    check(
        text and len(citations) == 1 and len(questions) == 1 and not facts["visible_answer"],
        "review numeric delta",
    )
    # Hold the envelope and frame boundaries fixed. Change one character in memory only.
    original = text
    text = text.replace("Options-2.pdf", "Options-X.pdf")
    check(
        sum(a != b for a, b in zip(original, text)) == 1 and len(original) == len(text), "changed control"
    )
    tid("chat-reset-button").click()
    expect(tid("default-question")).to_have_count(3)
    field.fill("Recorded example")
    tid("submit-question-button").click()
    expect(field).to_have_value("")
    expect(field).to_be_enabled()
    edited = capture(page, "original")["thread"][-1]
    check(not failures and edited["role"] == "assistant" and "Paris" in edited["text"], "numeric probe")
    probe = {
        "change": "2 to X in the citation filename, single frame",
        "visible_answer": edited["text"],
        "citations": tid("citation").count(),
        "suggestions": tid("followUpQuestion").count(),
    }
    ctx.close()
    return {
        "input": {"answer": original, "citations": len(citations), "suggestions": len(questions)},
        "envelope_only": facts,
        "counterfactual": probe,
        "adapter": "held",
        "reason": hold,
    }


def run(chromium):
    graph = restore(
        json.loads((HERE / "handoff.json").read_bytes()), json.loads((HERE / "objects.json").read_bytes())
    )
    model = resolve(graph)
    check(model == json.loads((HERE / "model.json").read_bytes()), "stale assembly")
    check(model["client"] == MODEL, "client changed")
    check(
        model["server"]["revision"] == catalog.SOURCES["azure-search-openai-demo"]["sha"],
        "server revision",
    )
    with lab() as url, sync_playwright() as pw, ThreadPoolExecutor(max_workers=1) as pool:
        b = pw.chromium.launch(executable_path=str(chromium.resolve()) if chromium else None)
        try:
            raw, raw_req = session(b, url, model, "original", False, pool)
            joined, a = session(b, url, model, "original", True, pool)
            rebuilt, t = session(b, url, model, "twin", True, pool)
            check(raw_req[0] == a[0] and a == t and joined == rebuilt, "request or response parity")
            # Change one intent field in an isolated copy, then check the actual
            # request from the browser and the options seen inside the A04 approach.
            changed = deepcopy(graph)
            changed["field-request-context-top"]["value"] = 2
            variant = resolve(changed)
            check(
                variant["adapter"] == model["adapter"] and variant["server"] == model["server"],
                "sibling drift",
            )
            altered, requests = session(b, url, variant, "twin", True, pool)
            expected_requests, expected_http = deepcopy((t, rebuilt))
            for event, turn in zip(expected_http["http"], expected_requests, strict=True):
                check(turn["context"]["top"] == event["settings"]["top"] == 3, "unexpected control")
                event["settings"]["top"] = turn["context"]["top"] = 2
            check(
                requests == expected_requests and altered == expected_http,
                "changed outside the requested field",
            )
            probe = {
                "field": "field-request-context-top",
                "before": 3,
                "after": 2,
                "client": [x["context"]["top"] for x in requests],
                "handler": [x["settings"]["top"] for x in altered["http"]],
                "remaining_request_and_result_equal": True,
            }
            replay = recorded_case(b, url, model["adapter"])
            blocked = guard_cases(model["adapter"], a[0])
        finally:
            b.close()
    return {
        "control": "Unmodified A12 build and selected functions from pinned A04 in a local Quart host",
        "scope": "Synthetic identity, session and final provider. No deployed backend, search, streaming model or Azure identity.",
        "pins": [model["client"]["control"], model["server"]],
        "selected_blobs": control.FILES,
        "direct": {"compatible": False, **raw},
        "adapted": {"compatible": True, **joined},
        "model_reconstruction": {
            "same_requests": True,
            "same_http_and_rendered_results": True,
            "turns": len(t),
            "variant": probe,
        },
        "refused": blocked,
        "recorded": replay,
        "boundaries": {
            "test-raw": ["select", "nest", "translate"],
            "test-fit": [
                "intake",
                "history",
                "request",
                "select",
                "nest",
                "serve",
                "translate",
                "stream",
                "reset",
            ],
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chromium", type=Path)
    print(json.dumps(run(p.parse_args().chromium), indent=2))
