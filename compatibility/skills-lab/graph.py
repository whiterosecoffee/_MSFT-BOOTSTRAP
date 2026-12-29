"""Direct Python and Agent Framework paths for the same deterministic operation."""
from dataclasses import dataclass
from typing import Never
from agent_framework import WorkflowBuilder, WorkflowContext, executor


def partition(demand: list[str], eligible: list[str]) -> dict[str, list[str]]:
    for keys in (demand, eligible):
        if type(keys) is not list or any(type(k) is not str or not k.strip() for k in keys):
            raise ValueError("expected lists of nonempty strings")
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate key")
    if not demand:
        raise ValueError("empty request")
    offers = set(eligible)
    return {"found": [k for k in demand if k in offers],
            "missing": [k for k in demand if k not in offers]}


@dataclass(frozen=True)
class Request:
    run: str
    demand: list[str]
    eligible: list[str]
    payload: dict


@dataclass(frozen=True)
class Parts:
    request: Request
    split: dict


@dataclass(frozen=True)
class Result:
    run: str
    value: dict


def prepare(job):
    return Parts(job, partition(job.demand, job.eligible))


def build(project=lambda parts: parts.split):
    """Bind a locally reviewed function. No code is loaded from an input record."""
    @executor(id="match")
    async def match(job: Request, ctx: WorkflowContext[Parts, str]) -> None:
        await ctx.yield_output("started")
        await ctx.send_message(prepare(job))

    @executor(id="finish")
    async def finish(parts: Parts, ctx: WorkflowContext[Never, Result]) -> None:
        await ctx.yield_output(Result(parts.request.run, project(parts)))

    return (WorkflowBuilder(start_executor=match, output_from=[finish],
                            intermediate_output_from=[match])
            .add_edge(match, finish).build())


def terminal(events, run):
    outputs = [event for event in events if event.type == "output"]
    if len(outputs) != 1 or outputs[0].executor_id != "finish":
        raise ValueError("expected exactly one output from finish")
    item = outputs[0].data
    if type(item) is not Result or item.run != run or type(item.value) is not dict:
        raise ValueError("wrong result type or run")
    return item.value


async def execute(workflow, job):
    events = await workflow.run(job)
    return terminal(events, job.run)
