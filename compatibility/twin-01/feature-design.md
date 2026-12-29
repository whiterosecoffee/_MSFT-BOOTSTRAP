# What Twin 01 models

A chat client can show the correct text while sending a different conversation to the next operation. This comparison takes a sequence of browser actions plus fixed response bodies and checks both sides of the application boundary.

## Components

[The model](model.json) records the seven operations and maps each one to a Microsoft source path. The twin uses [its own controller](engine.js), [response formatter](format.js) and [view](panel.js). These modules import no Microsoft client code. The control uses the unchanged A12 source and its documented backend URL setting. Both clients use the same local service.

| Operation | Input | Result checked |
|---|---|---|
| Intake | Suggestion, typed text or empty input | Draft value, visible choices and whether a request is sent |
| History | Current user and assistant entries | Ordered roles and content, including the two newlines after previous plain messages |
| Request | History, current question and context | POST path, stream flag, retrieval settings and full parsed request body |
| Stream | Ordered newline-delimited JSON records | Accumulated text and disabled input while awaiting the response |
| Format | A recorded response with steps and references | Five ordered steps, one unique citation and three clickable suggestions |
| Failure | Filter, partial filter or service error | Correct visible error, preserved partial text and readiness to try again |
| Reset | Current session | Empty thread, restored prompts and a next request without stale history |

The test drives the actual controls. It compares text, roles, request bodies, visible errors and selected interface state. It ignores timestamps, random message identifiers, visual style and transport packet boundaries. It checks the request from selecting a follow-up after the recorded list. It does not exercise every formatting pattern.

## Counterexample

The negative control changes only the history separator in a temporary browser response. With identical synthetic replies both views still match, but the second request changes. [The evidence](results.json) includes the two matching requests and the altered request. The test fails if the alteration goes undetected.

## Limits

The twin covers the selected streaming chat behavior in a single session. Stored conversation recovery, voice input, cancellation, citation previews, untrusted markup, nonstreaming requests and full accessibility equivalence remain outside the measured surface. The protocol fixtures provide no evidence of answer quality, retrieval quality, cloud identity, live throughput or service costs. The next isolated experiment is history after reload.
