# Twin 01 · Azure OpenAI chat frontend

**27 of 27 checkpoints matched in Chromium.** The negative control changed a follow-up request without changing the visible exchange. The test detected the difference.

[Unchanged control](../../bootstrap/originals/azure-openai-chat-frontend) · [Original revision](https://github.com/Azure-Samples/azure-openai-chat-frontend/tree/617e50fd4928402c7d803311dc0545ec70b7ef0b) · [Seven operations](model.json) · [Design and limits](feature-design.md) · [Observed results](results.json)

![The Microsoft client and the independently implemented twin showing the same replies](comparison.png)

## Try the two clients locally

A12 has the smallest total tracked file size of the 13 applications and a configurable service URL. The demo checks the original tree, copies it into a temporary directory and builds it using its original lockfile. A loopback server supplies fixed replies to both clients. It reads only response bodies from two [upstream test recordings](../../bootstrap/originals/azure-openai-chat-frontend/tests/e2e/hars). No deployment or API key is needed.

Run from the repository root with Python 3.12 and Node.js 24 with npm. The first build requires npm registry access or a populated cache.

```sh
python3 -B compatibility/twin-01/demo.py
```

Open [the local comparison](http://127.0.0.1:8765) while the command runs. Use a fresh browser profile and only synthetic text. Microsoft’s client saves history in browser storage. Stop the local server with Ctrl+C.

1. Choose the refund suggestion in both clients, send it, then ask `Is there a deadline?`. Reset each conversation.
2. Choose the rental suggestion and send it. The recorded 208-frame response takes several seconds in the original. Compare the list, source and follow-up questions. Pick the first follow-up and send it.
3. Try `/partial` for the recorded interruption, `/filter` for a filtered response and `/error` for a synthetic service issue. Enter another message to check recovery.

## Reproduce the comparison

```sh
python3 -m venv .venv-chat
.venv-chat/bin/python -m pip install -r compatibility/twin-01/requirements.txt
.venv-chat/bin/python -m playwright install chromium
.venv-chat/bin/python -B compatibility/twin-01/compare.py
```

Use `--chromium /path/to/chromium` for an existing browser installation. Use `--turns 30` for a longer sequential conversation. The test writes the report to standard output. Build logs go to standard error. A mismatch exits with an error. Compare any new result with the committed [results](results.json) before adopting it.

| Check | Observed result |
|---|---|
| 12 scripted actions | Initial state, suggestion, follow-up, resets, Unicode, filter, service error, recovery and empty submit matched. |
| 12 consecutive turns | All requests and rendered histories matched. The final request contained 23 messages. |
| 3 checks with Microsoft recordings | A partial answer stopped at the same point. The rental response rendered five steps, one citation and three follow-ups. The next request matched. |
| Deliberate regression | Removing two line breaks from the twin's history changed the request. The visible conversation was identical. Counted separately. |

The timing observations cover synthetic browser turns only. The original inserts a delay per displayed chunk, and both measurements include browser automation. This comparison supports client compatibility on the tested inputs. It cannot establish Azure service performance or model quality.

The twin uses the example's prompts, error text and request defaults. Retain [Microsoft's MIT notice](../../bootstrap/originals/azure-openai-chat-frontend/LICENSE.md).
