"""Exercise both clients, capture the actual HTTP bodies and compare rendered results."""
import argparse
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import subprocess
from time import perf_counter

from playwright.sync_api import expect, sync_playwright

from demo import CONTROL, HERE, MODEL, catalog, lab, reply_bytes

CASES = json.loads((HERE / "cases.json").read_text(encoding="utf8"))


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def capture(page, target):
    if target == "original":
        rows = page.locator(".chat__listItem")
        text = ".chat__txt--entry"
        user = "user-message"
    else:
        rows = page.locator("#thread article")
        text = "p:first-of-type"
        user = "user"
    thread = rows.evaluate_all("""(items, fields) => items.map(row => ({
        role: row.classList.contains(fields.user) ? "user" : "assistant",
        text: row.querySelector(fields.text)?.textContent,
        error: row.querySelector(".error")?.textContent || ""
    }))""", {"user": user, "text": text})
    return {"thread": thread, "choices": page.get_by_test_id("default-question").count(),
            "input": page.get_by_test_id("question-input").input_value(),
            "ready": page.get_by_test_id("question-input").is_enabled(),
            "reset": page.get_by_test_id("chat-reset-button").is_visible()}


def exercise(browser, origin, target, steps, mutant=False):
    context = browser.new_context(service_workers="block")
    page = context.new_page()
    page.set_default_timeout(6000)
    requests, busy, external, page_errors, observations, timings = [], [], [], [], [], []
    page.on("pageerror", lambda exc: page_errors.append(str(exc)))
    tid = page.get_by_test_id
    field = tid("question-input")

    def route(r):
        req = r.request
        if not req.url.startswith(origin + "/"):
            external.append(req.url.split("?")[0])
            return r.abort()
        if req.method == "POST":
            expect(field).to_be_disabled()
            busy.append(True)
            requests.append({"method": req.method, "path": req.url[len(origin):],
                             "content_type": req.headers.get("content-type"), "body": req.post_data_json})
        if mutant and req.url == origin + "/twin/model.json":
            altered = deepcopy(MODEL)
            altered["operations"]["history"]["priorSuffix"] = ""
            return r.fulfill(json=altered)
        return r.continue_()

    page.route("**/*", route)
    page.goto(f"{origin}/{target}/")
    expect(tid("default-question")).to_have_count(3)
    expected, choices, draft = [], 3, ""
    for op, label, *args in steps:
        before = len(requests)
        prior = list(expected)
        if op == "suggest":
            tid("default-question").nth(1).click()
            draft = "What is the refund policy?"
            expect(field).to_have_value(draft)
        elif op == "reset":
            tid("chat-reset-button").click()
            expected, choices = [], 3
            expect(tid("default-question")).to_have_count(3)
        elif op == "send":
            question, answer, *error = args
            if draft:
                require(question == draft, "unexpected draft")
            else:
                field.fill(question)
            start = perf_counter()
            tid("submit-question-button").click()
            choices, draft = 0, ""
            expect(tid("default-question")).to_have_count(0)
            expect(field).to_have_value("")
            expect(field).to_be_enabled()
            if question:
                timings.append((perf_counter() - start) * 1000)
                expected.extend([{"role": "user", "text": question, "error": ""},
                                 {"role": "assistant", "text": answer, "error": error[0] if error else ""}])
                if not mutant:
                    sent = [{"role": m["role"], "content": m["text"] + "\n\n"} for m in prior]
                    sent.append({"role": "user", "content": question})
                    require(len(requests) == before + 1, label + " request count")
                    req = requests[-1]
                    require(req["method"] == "POST" and req["path"] == "/fixture/chat"
                            and req["content_type"] == "application/json"
                            and req["body"]["stream"] is True and req["body"]["messages"] == sent,
                            label + " request contract")
        elif op != "open":
            raise ValueError(op)
        if op != "send" or not args[0]:
            require(len(requests) == before, label + " unexpected request")
        now = capture(page, target)
        require(now == {"thread": expected, "choices": choices, "input": draft, "ready": True,
                        "reset": choices == 0}, (target, label, now, expected))
        observations.append({"step": label, "view": now, "requests": requests[before:]})
    require(len(requests) == len(busy) and not external and not page_errors, (external, page_errors))
    context.close()
    return observations, timings


def summary(times):
    return {"median_ms": round(statistics.median(times), 1), "max_ms": round(max(times), 1),
            "turns": len(times)}


def recordings(browser, origin, target):
    """Independent native fixtures. Compare response structure and the next outgoing request."""
    context = browser.new_context(service_workers="block")
    page = context.new_page()
    page.set_default_timeout(8000)
    reports, requests, errors = [], [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    def restrict(r):
        if not r.request.url.startswith(origin + "/"):
            errors.append("Unexpected external request")
            return r.abort()
        if r.request.method == "POST":
            requests.append(r.request.post_data_json)
        return r.continue_()
    page.route("**/*", restrict)
    page.goto(f"{origin}/{target}/")
    tid = page.get_by_test_id
    question = tid("question-input")
    expect(tid("default-question")).to_have_count(3)
    for label, query in [("partial", "/partial"), ("rental", "How to search and book rentals?"),
                         ("follow-up", "How can I cancel a confirmed booking?")]:
        if label == "rental":
            tid("chat-reset-button").click()
            tid("default-question").first.click()
        elif label == "follow-up":
            tid("followUpQuestion").first.click()
        else:
            question.fill(query)
        expect(question).to_have_value(query)
        tid("submit-question-button").click()
        expect(question).to_have_value("", timeout=40000)
        expect(question).to_be_enabled()
        view = capture(page, target)
        selector = ".items__listItem--step" if target == "original" else "article ol li"
        steps = page.locator(selector).all_text_contents()
        citations = [x.strip() for x in tid("citation").all_text_contents()]
        followups = [x.strip() for x in tid("followUpQuestion").all_text_contents()]
        if label == "partial":
            reply = view["thread"][-1]
            require(reply["text"] == "To search and book" and reply["error"] == CASES[6][4],
                    "partial reply or stop point changed")
        if label == "rental":
            require(len(steps) == 5 and citations == ["1. support.md"] and len(followups) == 3,
                    ("unexpected recorded example", len(steps), citations, followups))
        if label == "follow-up":
            require(len(requests) == 3 and len(requests[-1]["messages"]) == 3, "follow-up history")
        reports.append({"case": label, "view": view, "steps": steps, "citations": citations,
                        "questions": followups, "request": requests[-1]})
    require(not errors, errors)
    context.close()
    return reports


def compare(origin, browser, turns):
    steps = CASES + [["send", f"repeat-{i}", f"Round {i}", "Local reply."] for i in range(1, turns+1)]
    baseline, control_time = exercise(browser, origin, "original", steps)
    candidate, twin_time = exercise(browser, origin, "twin", steps)
    mutated, _ = exercise(browser, origin, "twin", CASES[:4], mutant=True)
    differences = [row["step"] for row, alt in zip(baseline, mutated) if row != alt]
    require(differences == ["follow-up"] and baseline[3]["view"] == mutated[3]["view"],
            "A history change must be detected even when the screen looks identical")
    require(baseline == candidate, [a["step"] for a, b in zip(baseline, candidate) if a != b])
    examples = recordings(browser, origin, "original")
    rebuilt = recordings(browser, origin, "twin")
    for left, right in zip(examples, rebuilt, strict=True):
        for field, expected in left.items():
            require(expected == right[field], (left["case"], field, expected, right[field]))
    proof = []
    for row in baseline:
        view, sends = row["view"], row["requests"]
        proof.append({"step": row["step"], "equal": True, "entries": len(view["thread"]),
                      "suggestions": view["choices"],
                      "messages_sent": len(sends[0]["body"]["messages"]) if sends else 0})
    return {
        "control": {**CONTROL, "tree": catalog.SOURCES[CONTROL["source"]]["tree"]},
        "environment": {"chromium": browser.version, "playwright": version("playwright"),
                        "python": platform.python_version(),
                        "node": subprocess.check_output(["node", "-v"], text=True).strip()},
        "scope": "Local browser with synthetic NDJSON and two upstream recorded responses. No Azure or live inference.",
        "checks": ["POST method, path, content type and full parsed JSON body",
                   "ordered visible roles, text, error messages, suggestion count, draft and reset availability",
                   "input disabled during request and enabled after completion", "no browser exceptions or external requests"],
        "matched": len(proof) + len(examples), "total": len(steps) + 3, "sequential_load_turns": turns,
        "observations": proof,
        "recorded_checks": [{"case": x["case"], "equal": True, "steps": len(x["steps"]),
                             "citations": x["citations"], "follow_up_choices": len(x["questions"]),
                             "messages_sent": len(x["request"]["messages"])} for x in examples],
        "recorded_frames": {q: len(reply_bytes(q).splitlines()) for q in ("/partial", "How to search and book rentals?")},
        "wire_example": {"original": baseline[3]["requests"][0], "twin": candidate[3]["requests"][0]},
        "negative_control": {"change": "Remove prior message separators in a temporary twin",
                             "detected": differences, "same_rendered_view": True,
                             "altered_request": mutated[3]["requests"][0]},
        "timings": {"metric": "Local click to ready, including browser automation. One run, no speed ranking.",
                    "original": summary(control_time), "twin": summary(twin_time)}
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", type=Path, help="Optional system Chromium executable")
    parser.add_argument("--turns", type=int, default=12, choices=range(1, 101), metavar="1..100")
    args = parser.parse_args()
    with lab() as url, sync_playwright() as pw:
        chrome = pw.chromium.launch(headless=True,
                                     executable_path=str(args.chromium.resolve()) if args.chromium else None)
        try:
            result = compare(url, chrome, args.turns)
        finally:
            chrome.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))
