"""Render nanoIM trace files as a self-contained timeline HTML page."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any, Iterable


STREAM_FIELDS = (
    ("user_audio_state", "User audio"),
    ("user_text_delta", "User text"),
    ("model_audio_state", "Model state"),
    ("visual_event", "Visual"),
    ("background_event", "Background"),
    ("policy_event", "Policy"),
)

TARGET_FIELDS = ("target_action", "target", "label", "action")
PREDICTION_FIELDS = ("predicted_action", "prediction", "predicted", "pred")
BASELINE_FIELDS = ("baseline_action", "baseline_prediction", "transcript_prediction")


@dataclass(frozen=True)
class Example:
    """A single interaction trace plus enough metadata for rendering."""

    raw: dict[str, Any]

    @property
    def example_id(self) -> str:
        return str(_first_present(self.raw, ("example_id", "id", "name"), "example"))

    @property
    def pair_id(self) -> str:
        return str(_first_present(self.raw, ("pair_id", "alias_group_id"), "unpaired"))

    @property
    def task_family(self) -> str:
        return str(_first_present(self.raw, ("task_family", "family", "task"), "unknown"))

    @property
    def split(self) -> str:
        return str(_first_present(self.raw, ("split",), "unknown"))

    @property
    def transcript(self) -> str:
        metadata = self.raw.get("metadata")
        candidates = (
            self.raw.get("flattened_transcript"),
            self.raw.get("transcript"),
            metadata.get("flattened_transcript") if isinstance(metadata, dict) else None,
            metadata.get("transcript") if isinstance(metadata, dict) else None,
        )
        for candidate in candidates:
            if candidate not in (None, ""):
                return str(candidate)
        text = "".join(str(step.get("user_text_delta", "")) for step in self.timesteps)
        return " ".join(text.split())

    @property
    def timesteps(self) -> list[dict[str, Any]]:
        for key in ("turns", "timesteps", "micro_turns", "trace", "events", "steps"):
            value = self.raw.get(key)
            if isinstance(value, list):
                return [step for step in value if isinstance(step, dict)]
        return []

    @property
    def summary_target(self) -> str:
        value = _first_present(self.raw, TARGET_FIELDS, "")
        if value:
            return str(value)
        return _last_present_in_steps(self.timesteps, TARGET_FIELDS)

    @property
    def summary_prediction(self) -> str:
        value = _first_present(self.raw, PREDICTION_FIELDS, "")
        if value:
            return str(value)
        return _last_present_in_steps(self.timesteps, PREDICTION_FIELDS)

    @property
    def baseline_prediction(self) -> str:
        return str(_first_present(self.raw, BASELINE_FIELDS, ""))


@dataclass(frozen=True)
class Pair:
    pair_id: str
    left: Example
    right: Example


def load_pairs(path: Path) -> list[Pair]:
    """Load pairs from JSON, JSONL, or a wrapper object with examples/pairs."""

    objects = _load_objects(path)
    pairs: list[Pair] = []
    loose_examples: list[Example] = []
    for obj in objects:
        if not isinstance(obj, dict):
            continue
        if "pairs" in obj and isinstance(obj["pairs"], list):
            pairs.extend(_pairs_from_pair_objects(obj["pairs"]))
        elif "examples" in obj and isinstance(obj["examples"], list):
            loose_examples.extend(Example(item) for item in obj["examples"] if isinstance(item, dict))
        elif _looks_like_pair(obj):
            pairs.extend(_pairs_from_pair_objects([obj]))
        else:
            loose_examples.append(Example(obj))
    pairs.extend(_pairs_from_examples(loose_examples))
    if not pairs:
        raise ValueError(f"no renderable pairs found in {path}")
    return pairs


def render_html(pairs: list[Pair], source: str = "") -> str:
    body = "\n".join(_render_pair(pair, index) for index, pair in enumerate(pairs, start=1))
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>nanoIM timeline</title>
  <style>{_css()}</style>
</head>
<body>
  <header class="page-header">
    <p class="eyebrow">nanoIM trace viewer</p>
    <h1>Chat collapses time. nanoIM restores it.</h1>
    <p class="lede">Paired traces share the same flattened transcript, but their micro-turn timing can require different actions.</p>
    <dl class="source"><dt>Source</dt><dd>{escape(source or "trace file")}</dd></dl>
  </header>
  <main>
{body}
  </main>
</body>
</html>
"""


def write_html(run_path: Path, out_path: Path) -> None:
    pairs = load_pairs(run_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(pairs, source=str(run_path)), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m nanoim.viz.render",
        description="Render paired nanoIM micro-turn traces as a timeline HTML page.",
    )
    parser.add_argument("--run", required=True, type=Path, help="JSON or JSONL trace file")
    parser.add_argument("--out", required=True, type=Path, help="HTML output path")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    write_html(args.run, args.out)


def _load_objects(path: Path) -> list[Any]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"trace file is empty: {path}")
    if text[0] in "[{":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        return data if isinstance(data, list) else [data]
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _looks_like_pair(obj: dict[str, Any]) -> bool:
    return ("left" in obj and "right" in obj) or (
        "examples" in obj and isinstance(obj["examples"], list) and len(obj["examples"]) >= 2
    )


def _pairs_from_pair_objects(pair_objects: Iterable[Any]) -> list[Pair]:
    pairs: list[Pair] = []
    for item in pair_objects:
        if not isinstance(item, dict):
            continue
        if "left" in item and "right" in item:
            left_raw = item["left"]
            right_raw = item["right"]
        else:
            examples = item.get("examples")
            if not isinstance(examples, list) or len(examples) < 2:
                continue
            left_raw, right_raw = examples[0], examples[1]
        if not isinstance(left_raw, dict) or not isinstance(right_raw, dict):
            continue
        left = Example(left_raw)
        right = Example(right_raw)
        pair_id = str(item.get("pair_id") or left.pair_id or right.pair_id)
        pairs.append(Pair(pair_id=pair_id, left=left, right=right))
    return pairs


def _pairs_from_examples(examples: list[Example]) -> list[Pair]:
    groups: dict[str, list[Example]] = {}
    for example in examples:
        groups.setdefault(example.pair_id, []).append(example)
    pairs: list[Pair] = []
    for pair_id, group in groups.items():
        for index in range(0, len(group) - 1, 2):
            pairs.append(Pair(pair_id=pair_id, left=group[index], right=group[index + 1]))
    return pairs


def _render_pair(pair: Pair, index: int) -> str:
    same_transcript = pair.left.transcript == pair.right.transcript
    status = "same transcript" if same_transcript else "transcript mismatch"
    status_class = "ok" if same_transcript else "warn"
    return f"""    <section class="pair" aria-labelledby="pair-{index}">
      <div class="pair-header">
        <div>
          <p class="eyebrow">Alias pair {escape(pair.pair_id)}</p>
          <h2 id="pair-{index}">Pair {index}: {escape(pair.left.task_family)}</h2>
        </div>
        <span class="pill {status_class}">{escape(status)}</span>
      </div>
      <div class="transcript">
        <h3>Flattened transcript</h3>
        <pre>{escape(pair.left.transcript)}</pre>
      </div>
      <div class="comparison" aria-label="Model and baseline comparison">
        <h3>Model / baseline comparison</h3>
        <div class="comparison-grid">
          {_render_summary("A", pair.left)}
          {_render_summary("B", pair.right)}
        </div>
      </div>
      <div class="examples">
        {_render_example("A", pair.left)}
        {_render_example("B", pair.right)}
      </div>
    </section>"""


def _render_summary(label: str, example: Example) -> str:
    target = example.summary_target or "not recorded"
    prediction = example.summary_prediction or "not recorded"
    baseline = example.baseline_prediction or "not recorded"
    class_name = "ok" if _is_match(target, prediction) else "error"
    if prediction == "not recorded":
        class_name = "muted"
    return f"""          <dl class="summary-card {class_name}">
            <dt>Example {escape(label)}</dt>
            <dd><strong>{escape(example.example_id)}</strong> · split {escape(example.split)}</dd>
            <dt>Target</dt><dd>{escape(target)}</dd>
            <dt>Micro-turn prediction</dt><dd>{escape(prediction)}</dd>
            <dt>Transcript baseline</dt><dd>{escape(baseline)}</dd>
          </dl>"""


def _render_example(label: str, example: Example) -> str:
    rows = "\n".join(_render_step(step) for step in example.timesteps)
    return f"""        <article class="example">
          <div class="example-title">
            <h3>Example {escape(label)}: {escape(example.example_id)}</h3>
            <p>{escape(example.task_family)} · {escape(example.split)}</p>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  {''.join(f"<th>{escape(label)}</th>" for _, label in STREAM_FIELDS)}
                  <th>Target</th>
                  <th>Prediction</th>
                  <th>Transcript baseline</th>
                </tr>
              </thead>
              <tbody>
{rows}
              </tbody>
            </table>
          </div>
        </article>"""


def _render_step(step: dict[str, Any]) -> str:
    target = str(_first_present(step, TARGET_FIELDS, ""))
    prediction = str(_first_present(step, PREDICTION_FIELDS, ""))
    baseline = str(_first_present(step, BASELINE_FIELDS, ""))
    error = bool(target and prediction and target != prediction)
    baseline_error = bool(target and baseline and target != baseline)
    row_class = " class=\"error-row\"" if error else ""
    cells = "".join(_cell(step.get(field, "")) for field, _ in STREAM_FIELDS)
    return f"""                <tr{row_class}>
                  <td><span class="time">{escape(_format_time(step))}</span></td>
                  {cells}
                  {_action_cell(target, "target")}
                  {_action_cell(prediction, "prediction error" if error else "prediction")}
                  {_action_cell(baseline, "prediction error" if baseline_error else "prediction")}
                </tr>"""


def _cell(value: Any) -> str:
    text = str(value) if value not in (None, "") else "none"
    class_name = "muted-text" if text in {"none", "silent", "silence"} else ""
    return f"<td class=\"{class_name}\">{escape(text)}</td>"


def _action_cell(value: str, class_name: str) -> str:
    text = value if value else "none"
    return f"<td><span class=\"action {escape(class_name)}\">{escape(text)}</span></td>"


def _format_time(step: dict[str, Any]) -> str:
    t_ms = _coerce_int(step.get("t_ms"), 0)
    dt_ms = _coerce_int(step.get("dt_ms"), 0)
    if dt_ms:
        return f"{t_ms / 1000:.1f}s-{(t_ms + dt_ms) / 1000:.1f}s ({dt_ms}ms)"
    return f"{t_ms / 1000:.1f}s"


def _first_present(mapping: dict[str, Any], keys: Iterable[str], default: Any = None) -> Any:
    for key in keys:
        value = mapping.get(key)
        if value not in (None, ""):
            return value
    return default


def _last_present_in_steps(steps: list[dict[str, Any]], keys: Iterable[str]) -> str:
    for step in reversed(steps):
        value = _first_present(step, keys, "")
        if value:
            return str(value)
    return ""


def _is_match(target: str, prediction: str) -> bool:
    return bool(target and prediction and target == prediction)


def _coerce_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _css() -> str:
    return """
:root {
  color-scheme: light;
  --ink: #151515;
  --muted: #66696f;
  --line: #d8d8d8;
  --paper: #fafafa;
  --panel: #ffffff;
  --accent: #126b5f;
  --warn: #9a5b00;
  --error: #b42318;
  --error-bg: #fff1ef;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font: 14px/1.45 ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.page-header, main {
  width: min(1180px, calc(100vw - 32px));
  margin: 0 auto;
}
.page-header { padding: 40px 0 24px; }
.eyebrow {
  margin: 0 0 6px;
  color: var(--accent);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}
h1, h2, h3 { margin: 0; letter-spacing: 0; }
h1 { max-width: 760px; font-size: clamp(32px, 6vw, 68px); line-height: 0.98; }
h2 { font-size: 24px; }
h3 { font-size: 15px; }
.lede { max-width: 690px; color: var(--muted); font-size: 17px; }
.source { display: flex; gap: 8px; color: var(--muted); }
.source dt { font-weight: 700; color: var(--ink); }
.pair {
  border-top: 2px solid var(--ink);
  padding: 24px 0 40px;
}
.pair-header {
  align-items: start;
  display: flex;
  justify-content: space-between;
  gap: 16px;
}
.pill, .action {
  border: 1px solid var(--line);
  border-radius: 999px;
  display: inline-block;
  font-size: 12px;
  font-weight: 700;
  padding: 3px 8px;
}
.pill.ok { border-color: #7bb7ad; color: var(--accent); }
.pill.warn { border-color: #d6a44a; color: var(--warn); }
.transcript, .comparison {
  margin-top: 16px;
  padding: 14px;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
}
.transcript pre {
  margin: 8px 0 0;
  white-space: pre-wrap;
  font: 14px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.comparison-grid, .examples {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.comparison-grid { margin-top: 10px; }
.summary-card {
  border: 1px solid var(--line);
  border-radius: 8px;
  margin: 0;
  padding: 12px;
}
.summary-card.error { border-color: #f0a59e; background: var(--error-bg); }
.summary-card.ok { border-color: #9fc9c2; }
.summary-card dt { color: var(--muted); font-size: 12px; font-weight: 700; margin-top: 8px; }
.summary-card dt:first-child { margin-top: 0; }
.summary-card dd { margin: 2px 0 0; }
.examples { margin-top: 14px; }
.example {
  min-width: 0;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
}
.example-title { padding: 12px 14px; border-bottom: 1px solid var(--line); }
.example-title p { margin: 4px 0 0; color: var(--muted); }
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  min-width: 860px;
}
th, td {
  border-bottom: 1px solid var(--line);
  padding: 8px;
  text-align: left;
  vertical-align: top;
}
th {
  background: #f3f3f3;
  color: #343434;
  font-size: 12px;
  position: sticky;
  top: 0;
}
td { font-size: 13px; }
.time {
  color: #30363d;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  white-space: nowrap;
}
.muted-text, .summary-card.muted { color: var(--muted); }
.action.target { border-color: #b6b6b6; }
.action.prediction { border-color: #8fc0b8; color: var(--accent); }
.action.error { border-color: #f0a59e; color: var(--error); background: var(--error-bg); }
.error-row { background: var(--error-bg); }
@media (max-width: 860px) {
  .comparison-grid, .examples { grid-template-columns: 1fr; }
  .pair-header { display: block; }
  .pill { margin-top: 10px; }
}
"""


if __name__ == "__main__":
    main()
