"""Feature extraction with explicit transcript anti-leakage boundaries."""

from __future__ import annotations

import re
from typing import Any

from nanoim.schema import Example

TOKEN_RE = re.compile(r"[a-z0-9']+")


def normalize_transcript(text: str) -> str:
    return " ".join(TOKEN_RE.findall(text.lower()))


def transcript_features(example: Example) -> dict[str, Any]:
    """Return the only fields a transcript-only baseline may observe."""
    normalized = normalize_transcript(example.flattened_transcript)
    return {
        "flattened_transcript": normalized,
        "tokens": tuple(normalized.split()) if normalized else (),
    }


def microturn_features(example: Example) -> dict[str, Any]:
    """Return non-label micro-turn inputs for rule/model baselines."""
    return {
        "flattened_transcript": normalize_transcript(example.flattened_transcript),
        "turns": tuple(
            {
                "relative_step": idx,
                "t_ms": turn.t_ms,
                "user_audio_state": turn.user_audio_state,
                "user_text_delta": turn.user_text_delta,
                "model_audio_state": turn.model_audio_state,
                "visual_event": turn.visual_event,
                "background_event": turn.background_event,
                "policy_event": turn.policy_event,
            }
            for idx, turn in enumerate(example.turns)
        ),
        "critical_timestep": example.critical_timestep,
    }


def transcript_feature_text(example: Example) -> str:
    return transcript_features(example)["flattened_transcript"]
