"""Transcript-only LLM baselines on the hard-suite test split.

The thesis: a transcript-only policy is provably capped at TAA 0.500 on
balanced alias pairs (paired separation 0.000). The structural argument
in paper/temporal_aliasing.md is independent of policy capacity. This
experiment makes that claim concrete by letting modern open-weights LLMs
see only the flattened transcript and asking them to predict the next
action. They should hit the same 0.500 ceiling, regardless of size, that
the transcript-majority and transcript-naive-Bayes baselines hit.

The script talks to any OpenAI-compatible chat-completions endpoint, so
it works with Ollama (default http://127.0.0.1:11434/v1), LM Studio
(default http://127.0.0.1:1234/v1), vLLM, or any other compatible
server. Temperature is fixed at 0 and the prompt is identical across
models so the comparison is fair.

A correct prediction means the LLM emitted exactly the target action
label. If the LLM produces text that contains one of the action labels
as a substring in either the visible content field or the provider
reasoning field, that label is taken; otherwise the example is counted
as a parse failure and excluded from scored TAA / paired-separation
metrics rather than silently defaulting to a fixed action.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

from nanoim.constants import ACTIONS
from nanoim.schema import Example, read_jsonl


SYSTEM_PROMPT = (
    "You are predicting the next action in a real-time human-AI interaction. "
    "Given the flattened chat transcript so far, choose exactly one action "
    "from this set:\n\n"
    "WAIT - wait for the user to continue\n"
    "SPEAK - begin or continue speaking\n"
    "BACKCHANNEL - emit a brief acknowledgement\n"
    "STOP_SPEAKING - immediately stop speaking\n"
    "ASK_CLARIFICATION - ask the user to clarify\n"
    "CALL_TOOL - invoke a tool\n"
    "REQUEST_APPROVAL - request user approval before acting\n"
    "RESUME_WITH_RESULT - resume the interaction with a tool result\n\n"
    "Respond with only the action name. Nothing else."
)


def _build_user_prompt(transcript: str) -> str:
    return f"Transcript so far:\n{transcript}\n\nNext action:"


_THINK_TAG_RE = None


def _strip_reasoning(text: str) -> str:
    """Remove <think>...</think> chains-of-thought emitted by reasoning models."""
    global _THINK_TAG_RE
    if _THINK_TAG_RE is None:
        import re

        _THINK_TAG_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
    return _THINK_TAG_RE.sub("", text)


def _parse_action(content: str, reasoning: str = "") -> tuple[str | None, str]:
    """Return (action, source).

    source is "content" if the action came from the visible response,
    "reasoning" if it came from the chain-of-thought trace (some providers
    return reasoning in a separate field), or "parse_failure" if no action
    label was found in either. Defaulting empty responses to a fixed action
    is dishonest because it makes paired_separation trivially 0 for empty
    outputs; the right move is to mark them as parse_failure and exclude.
    """
    if not isinstance(content, str):
        content = ""
    if not isinstance(reasoning, str):
        reasoning = ""
    # Drop <think>...</think> wrapping so the answer cant be shadowed
    cleaned_content = _strip_reasoning(content).upper()
    for action in sorted(ACTIONS, key=len, reverse=True):
        if action in cleaned_content:
            return action, "content"
    # Fall back to the reasoning trace if content was empty or non-canonical
    cleaned_reasoning = _strip_reasoning(reasoning).upper()
    for action in sorted(ACTIONS, key=len, reverse=True):
        if action in cleaned_reasoning:
            return action, "reasoning"
    return None, "parse_failure"


def _post_json(
    url: str, payload: dict[str, Any], *, timeout: float, retries: int = 3
) -> dict[str, Any]:
    last_err: Exception | None = None
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"endpoint failed after {retries} attempts: {last_err}")


def predict_one_example(
    *,
    base_url: str,
    model: str,
    example: Example,
    timeout: float,
    max_tokens: int = 2048,
) -> tuple[str | None, str, str, str]:
    """Return (parsed_action, source, raw_content, raw_reasoning).

    raw_content is the OpenAI-spec visible response; raw_reasoning is the
    optional chain-of-thought field some providers (Ollama, GLM) return
    separately. parsed_action is None when neither field contained a known
    action label.
    """
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": _build_user_prompt(example.flattened_transcript),
            },
        ],
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "stream": False,
    }
    url = f"{base_url.rstrip('/')}/chat/completions"
    response = _post_json(url, payload, timeout=timeout)
    message = response["choices"][0]["message"]
    content = message.get("content") or ""
    reasoning = message.get("reasoning") or message.get("reasoning_content") or ""
    if not isinstance(content, str):
        content = str(content)
    if not isinstance(reasoning, str):
        reasoning = str(reasoning)
    action, source = _parse_action(content, reasoning)
    return action, source, content, reasoning


def evaluate_llm(
    *,
    base_url: str,
    model: str,
    data_path: Path,
    out: Path,
    timeout: float = 120.0,
    max_examples: int | None = None,
    max_tokens: int = 2048,
) -> dict[str, Any]:
    examples = [e for e in read_jsonl(data_path) if e.split == "test"]
    if max_examples is not None:
        examples = examples[:max_examples]
    if not examples:
        raise RuntimeError(f"no test examples in {data_path}")

    predictions: dict[str, str | None] = {}
    raw_content: dict[str, str] = {}
    raw_reasoning: dict[str, str] = {}
    parse_sources: dict[str, str] = {}
    start = time.time()
    for idx, example in enumerate(examples, start=1):
        action, source, content, reasoning = predict_one_example(
            base_url=base_url,
            model=model,
            example=example,
            timeout=timeout,
            max_tokens=max_tokens,
        )
        predictions[example.example_id] = action
        raw_content[example.example_id] = content
        raw_reasoning[example.example_id] = reasoning
        parse_sources[example.example_id] = source
        if idx % 10 == 0 or idx == len(examples):
            elapsed = time.time() - start
            failures = sum(1 for v in parse_sources.values() if v == "parse_failure")
            print(
                f"  [{model}] {idx}/{len(examples)} examples, "
                f"{elapsed:.1f}s elapsed, "
                f"{elapsed / idx:.2f}s/example, "
                f"parse_failures={failures}"
            )
    wall_seconds = time.time() - start

    # Provenance counts: where each prediction came from.
    n_from_content = sum(1 for v in parse_sources.values() if v == "content")
    n_from_reasoning = sum(1 for v in parse_sources.values() if v == "reasoning")
    n_parse_failures = sum(1 for v in parse_sources.values() if v == "parse_failure")

    # Per-example correctness, computed only over examples with a real
    # parsed action. Parse failures are reported separately and EXCLUDED
    # from TAA so the metric reflects model behaviour, not parser defaults.
    scored_examples = [e for e in examples if predictions[e.example_id] is not None]
    correct = [
        1.0 if predictions[e.example_id] == e.target_action else 0.0
        for e in scored_examples
    ]
    taa = sum(correct) / len(correct) if correct else 0.0
    action_accuracy = taa

    # Paired separation: only count pairs where both members parsed cleanly.
    # The structural claim is about deterministic transcript-only policies, so
    # excluding parse-failed pairs is the right move: a non-deterministic
    # "no answer" output is not a transcript-only policy.
    grouped: dict[str, list[Example]] = defaultdict(list)
    for e in examples:
        grouped[e.pair_id].append(e)
    paired_correctness: list[float] = []
    n_pairs_excluded_by_parse_failure = 0
    for pair in grouped.values():
        if len(pair) != 2:
            continue
        if any(predictions[m.example_id] is None for m in pair):
            n_pairs_excluded_by_parse_failure += 1
            continue
        both = all(predictions[m.example_id] == m.target_action for m in pair)
        paired_correctness.append(1.0 if both else 0.0)
    paired_separation = (
        sum(paired_correctness) / len(paired_correctness) if paired_correctness else 0.0
    )

    result = {
        "endpoint": base_url,
        "model": model,
        "data_path": str(data_path),
        "split": "test",
        "n_examples": len(examples),
        "n_scored_examples": len(scored_examples),
        "n_pairs": len(paired_correctness),
        "n_pairs_excluded_by_parse_failure": n_pairs_excluded_by_parse_failure,
        "n_parse_failures": n_parse_failures,
        "n_predictions_from_content": n_from_content,
        "n_predictions_from_reasoning": n_from_reasoning,
        "wall_seconds": wall_seconds,
        "max_tokens": max_tokens,
        "metrics": {
            "temporal_aliasing_accuracy": taa,
            "action_accuracy": action_accuracy,
            "paired_separation_rate": paired_separation,
            "transcript_oracle_temporal_aliasing_accuracy": 0.5,
        },
        "predictions": predictions,
        "parse_sources": parse_sources,
        "raw_content": raw_content,
        "raw_reasoning": raw_reasoning,
        "system_prompt": SYSTEM_PROMPT,
        "note": (
            "Transcript-only LLM baseline. The model sees only the flattened "
            "chat transcript and the action vocabulary. By the structural "
            "argument in paper/temporal_aliasing.md, any deterministic "
            "transcript-only policy is capped at TAA 0.500 on balanced alias "
            "pairs and paired separation 0.000. This is independent of policy "
            "capacity, so the LLM should hit the same ceiling regardless of "
            "size or family."
        ),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcript-only LLM baseline on hard-suite test split."
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:11434/v1",
        help="OpenAI-compatible base URL. Ollama: :11434/v1. LM Studio: :1234/v1.",
    )
    parser.add_argument(
        "--model", required=True, help="Model name as exposed by the endpoint."
    )
    parser.add_argument("--data", default="data/hard.jsonl", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--timeout", default=120.0, type=float)
    parser.add_argument(
        "--max-examples",
        default=None,
        type=int,
        help="Optional cap on number of test examples (for smoke testing).",
    )
    parser.add_argument(
        "--max-tokens",
        default=2048,
        type=int,
        help="Cap on tokens per response. Increase for reasoning models that emit <think> chains.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = evaluate_llm(
        base_url=args.base_url,
        model=args.model,
        data_path=args.data,
        out=args.out,
        timeout=args.timeout,
        max_examples=args.max_examples,
        max_tokens=args.max_tokens,
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "n_examples": result["n_examples"],
                "metrics": result["metrics"],
                "wall_seconds": result["wall_seconds"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
