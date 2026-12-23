"""A bounded agent for questions that need more than one lookup.

It splits a compound question, answers each part, carries the subject of the
first answer into later parts that leave it out, and retries an uncertain part
once with that subject. Every action is recorded in a trace and the number of
steps is capped, so a question can never cause unlimited work.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

from .engine import Answer, Engine
from .guard import clean_question
from .tokenize import terms

MAX_STEPS = 6
MAX_PARTS = 3
_SPLIT = re.compile(
    r"\s*[؟?]\s*(?=\S)|\s+(?=و(?:متى|أين|اين|كم|من هو|من هي|ما هو|ما هي|ماذا|لماذا|كيف)\s)"
)


@dataclass(frozen=True, slots=True)
class Step:
    action: str
    input: str
    result: str


@dataclass(slots=True)
class AgentResult:
    question: str
    answers: list[Answer] = field(default_factory=list)
    trace: list[Step] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answers": [a.to_dict() for a in self.answers],
            "trace": [
                {"action": s.action, "input": s.input, "result": s.result} for s in self.trace
            ],
        }


def split_question(question: str) -> list[str]:
    parts = [p.strip(" ؟?") for p in _SPLIT.split(question)]
    parts = [p for p in parts if p]
    # Only a part that opened with a joining "و" loses it; "والد" stays intact.
    cleaned = [parts[0]] if parts else []
    cleaned += [p[1:] if re.match(r"و(متى|أين|اين|كم|من|ما|ماذا|لماذا|كيف)\s", p) else p
                for p in parts[1:]]
    return cleaned[:MAX_PARTS]


class Agent:
    def __init__(self, engine: Engine, on_step: Callable[[Step], None] | None = None) -> None:
        self.engine = engine
        self.on_step = on_step

    def run(self, question: str) -> AgentResult:
        question = clean_question(question)
        result = AgentResult(question)
        parts = split_question(question)
        self._record(result, Step("plan", question, f"{len(parts)} part(s)"))
        subject = ""
        for part in parts:
            # A follow-up such as "وأين توفي" has too few words to stand alone.
            query = f"{part} {subject}".strip() if subject and len(terms(part)) <= 2 else part
            answer = self._ask(result, query)
            if answer is None:
                break
            if answer.status != "confident" and subject and subject not in query:
                retry = self._ask(result, f"{part} {subject}")
                if retry is not None and retry.status == "confident":
                    answer = retry
            result.answers.append(answer)
            if answer.evidence and not subject:
                subject = answer.evidence[0].passage.title
        return result

    def _ask(self, result: AgentResult, query: str) -> Answer | None:
        if len(result.trace) >= MAX_STEPS:
            return None
        answer = self.engine.ask(query[:500])
        source = answer.evidence[0].passage.id if answer.evidence else "none"
        self._record(result, Step("ask", query, f"{answer.status}, source {source}"))
        return answer

    def _record(self, result: AgentResult, step: Step) -> None:
        result.trace.append(step)
        if self.on_step:
            self.on_step(step)
