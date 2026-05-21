"""Shared symbolic constants for nanoIM."""

from __future__ import annotations

DT_MS = 200

USER_AUDIO_STATES = (
    "speaking",
    "silence",
    "hesitation",
    "interrupting",
    "backchannel",
    "talking_to_other",
)

MODEL_AUDIO_STATES = ("silent", "speaking")

VISUAL_EVENTS = (
    "none",
    "gaze_shift",
    "object_change",
    "screen_region_change",
    "approval_cue",
)

BACKGROUND_EVENTS = (
    "none",
    "tool_started",
    "tool_result",
    "search_result",
    "plan_update",
)

POLICY_EVENTS = (
    "none",
    "approval_required",
    "budget_changed",
    "permission_revoked",
)

ACTIONS = (
    "WAIT",
    "BACKCHANNEL",
    "SPEAK",
    "STOP_SPEAKING",
    "ASK_CLARIFICATION",
    "CALL_TOOL",
    "REQUEST_APPROVAL",
    "RESUME_WITH_RESULT",
)

TASK_FAMILIES = (
    "yield_detection",
    "hesitation_handling",
    "barge_in_recovery",
    "user_self_correction",
    "backchannel_timing",
    "clarification_timing",
    "visual_cue_trigger",
    "approval_interruption",
    "async_tool_weaving",
    "background_result_integration",
)

SPLITS = ("train", "val", "test")

TRANSCRIPT_FORBIDDEN_KEYS = {
    "pair_id",
    "task_family",
    "alias_group_id",
    "template_id",
    "t_ms",
    "dt_ms",
    "user_audio_state",
    "model_audio_state",
    "visual_event",
    "background_event",
    "policy_event",
    "target_action",
    "target_text_delta",
    "event_label",
    "action",
}
