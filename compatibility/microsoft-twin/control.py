"""Isolate selected byte-pinned Microsoft functions in a local Quart test application."""

import ast
import dataclasses
import hashlib
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from functools import wraps
from pathlib import Path
from typing import Any, AsyncGenerator, Awaitable, cast

from quart import Blueprint, Quart, current_app, jsonify, make_response, request

BASE = Path(__file__).resolve().parents[2] / "bootstrap/originals/azure-search-openai-demo/app/backend"
FILES = {
    "app.py": "001d2df2a4f733e56ff8c4606f93bd0488a40847",
    "approaches/chatreadretrieveread.py": "7647fe5f85abf32d7b4fa9d137261e045b7bd53a",
}


def definitions(path, names, class_name=None):
    # The model cannot supply a path, symbol, expression or dependency.
    data = (BASE / path).read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != FILES[path]:
        raise ValueError("review the changed original before running it")
    items = ast.parse(data).body
    if class_name:
        items = next(n for n in items if isinstance(n, ast.ClassDef) and n.name == class_name).body
    chosen = [
        n
        for n in items
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name in names
    ]
    if {n.name for n in chosen} != set(names):
        raise ValueError("entry point mismatch")
    return compile(
        ast.Module(body=chosen, type_ignores=[]),
        str(BASE / path),
        "exec",
        flags=__import__("__future__").annotations.compiler_flag,
        dont_inherit=True,
    )


@dataclass
class DataPoints:
    texts: list | None = None
    citation_activity_details: list | None = None


@dataclass
class Meta:
    thoughts: list = field(default_factory=lambda: ["local-only-metadata"])
    data_points: DataPoints = field(default_factory=DataPoints)
    followup_questions: list = field(default_factory=list)


@dataclass
class Response:
    output_text: str


# Fixed host dependencies. No Azure clients are constructed.
def identity_fixture(fn):
    @wraps(fn)
    async def bound():
        return await fn({"oid": "test-only-subject"})

    return bound


async def call(path, body):
    observed = {}

    async def fixed_provider(self, messages, overrides, auth_claims, should_stream):
        observed.update(
            messages=messages,
            options=overrides,
            stream=should_stream,
            identity_from_host=auth_claims == {"oid": "test-only-subject"},
        )

        async def answer():
            return Response("Local answer." if len(messages) == 1 else "History received.")

        return Meta(), answer()

    def fail(error, *args):
        raise error

    # Compile only the unmodified selected declarations, decorators and method bodies.
    # Inject the service, authentication and session fixtures at their dependency boundaries.
    bp = Blueprint("test", __name__)
    scope = dict(
        __name__=__name__,
        asdict=asdict,
        Any=Any,
        AsyncGenerator=AsyncGenerator,
        Awaitable=Awaitable,
        cast=cast,
        current_app=current_app,
        dataclasses=dataclasses,
        json=json,
        jsonify=jsonify,
        make_response=make_response,
        re=re,
        request=request,
        Response=Response,
        DataPoints=DataPoints,
        logging=logging,
        bp=bp,
        authenticated=identity_fixture,
        Approach=object,
        CONFIG_CHAT_APPROACH="approach",
        CONFIG_CHAT_HISTORY_COSMOS_ENABLED="cosmos",
        CONFIG_CHAT_HISTORY_BROWSER_ENABLED="browser",
        create_session_id=lambda *_: "local-only-session",
        error_response=fail,
        error_dict=fail,
    )
    handlers = ("JSONEncoder", "format_as_ndjson", "chat", "chat_stream")
    exec(definitions("app.py", handlers), scope)
    names = (
        "extract_followup_questions",
        "run",
        "run_stream",
        "run_with_streaming",
        "run_without_streaming",
    )
    exec(definitions("approaches/chatreadretrieveread.py", names, "ChatReadRetrieveReadApproach"), scope)
    methods = {k: scope[k] for k in names}
    approach = type(
        "LocalApproach", (), dict(methods, run_until_final_call=fixed_provider, include_token_usage=False)
    )()
    app = Quart(__name__)
    app.config.update(TESTING=True, approach=approach, cosmos=False, browser=False)
    app.register_blueprint(bp)
    response = await app.test_client().post(path, json=body)
    text = (await response.get_data()).decode()
    return (
        response.status_code,
        response.mimetype,
        [json.loads(line) for line in text.splitlines()],
        observed,
    )
