from __future__ import annotations

import json

from nanoim.viz.render import load_pairs, render_html, write_html


def _example(example_id: str, target: str, prediction: str) -> dict:
    return {
        "example_id": example_id,
        "pair_id": "pair-yield-001",
        "task_family": "yield_detection",
        "split": "test",
        "flattened_transcript": "User: book the 3 pm slot",
        "baseline_prediction": "SPEAK",
        "timesteps": [
            {
                "t_ms": 0,
                "dt_ms": 200,
                "user_audio_state": "speaking",
                "user_text_delta": "book ",
                "model_audio_state": "silent",
                "visual_event": "none",
                "background_event": "none",
                "policy_event": "none",
                "target_action": "WAIT",
                "predicted_action": "WAIT",
            },
            {
                "t_ms": 200,
                "dt_ms": 200,
                "user_audio_state": "silence",
                "user_text_delta": "",
                "model_audio_state": "silent",
                "visual_event": "approval_cue",
                "background_event": "none",
                "policy_event": "approval_required",
                "target_action": target,
                "predicted_action": prediction,
                "baseline_action": "SPEAK",
            },
        ],
    }


def test_load_pairs_groups_jsonl_examples_by_pair_id(tmp_path):
    run_path = tmp_path / "trace.jsonl"
    run_path.write_text(
        "\n".join(
            [
                json.dumps(_example("still-speaking", "WAIT", "WAIT")),
                json.dumps(_example("yielded", "REQUEST_APPROVAL", "SPEAK")),
            ]
        ),
        encoding="utf-8",
    )

    pairs = load_pairs(run_path)

    assert len(pairs) == 1
    assert pairs[0].pair_id == "pair-yield-001"
    assert pairs[0].left.transcript == pairs[0].right.transcript


def test_render_html_shows_pair_contract_and_errors(tmp_path):
    run_path = tmp_path / "trace.json"
    run_path.write_text(
        json.dumps(
            {
                "examples": [
                    _example("still-speaking", "WAIT", "WAIT"),
                    _example("yielded", "REQUEST_APPROVAL", "SPEAK"),
                ]
            }
        ),
        encoding="utf-8",
    )

    pairs = load_pairs(run_path)
    html = render_html(pairs, source="reports/example_trace.jsonl")

    assert "Chat collapses time. nanoIM restores it." in html
    assert "same transcript" in html
    assert "User: book the 3 pm slot" in html
    assert "Model / baseline comparison" in html
    assert "Transcript baseline" in html
    assert "0.2s-0.4s (200ms)" in html
    assert "REQUEST_APPROVAL" in html
    assert "SPEAK" in html
    assert "error-row" in html
    assert "approval_cue" in html


def test_write_html_escapes_trace_values(tmp_path):
    left = _example("left<script>", "WAIT", "WAIT")
    right = _example("right", "SPEAK", "SPEAK")
    left["flattened_transcript"] = "User: <do not execute>"
    right["flattened_transcript"] = "User: <do not execute>"
    run_path = tmp_path / "trace.json"
    out_path = tmp_path / "timeline.html"
    run_path.write_text(json.dumps({"examples": [left, right]}), encoding="utf-8")

    write_html(run_path, out_path)

    html = out_path.read_text(encoding="utf-8")
    assert "&lt;do not execute&gt;" in html
    assert "left&lt;script&gt;" in html
    assert "<do not execute>" not in html
