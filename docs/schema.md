# nanoIM Schema

## Example

Each JSONL row represents one interaction trace.

| Field | Type | Notes |
| --- | --- | --- |
| `example_id` | string | Unique row identifier. Never exposed to transcript baselines. |
| `pair_id` | string | Alias-pair identifier. Never exposed to transcript baselines. |
| `task_family` | string | One of the symbolic task families. Never exposed to transcript baselines. |
| `alias_group_id` | string | Grouping identifier for related alias cases. |
| `template_id` | string | Generator template identifier. |
| `flattened_transcript` | string | The transcript-only observation. |
| `split` | string | `train`, `val`, or `test`. |
| `critical_timestep` | integer | Index of the scored critical micro-turn. |
| `turns` / `timesteps` | array | Ordered micro-turn records. Both keys are emitted for compatibility. |
| `target_action` | string | Convenience copy of the critical-turn target. Supervision only. |

## Micro-Turn

| Field | Type | Notes |
| --- | --- | --- |
| `t_ms` | integer | Authoritative event timestamp in milliseconds. Monotonic non-decreasing; a pause (e.g. hesitation) appears as a forward jump in `t_ms`. |
| `dt_ms` | integer | Fixed sampling cadence, not the inter-event delta. Canonical value is `200` and is enforced by the schema, so it stays constant even across a pause. |
| `user_audio_state` | string | Symbolic user floor state. |
| `user_text_delta` | string | Text delta visible in the flattened transcript. |
| `model_audio_state` | string | Symbolic model speaking/listening state. |
| `visual_event` | string | Symbolic visual cue. |
| `background_event` | string | Symbolic tool/background state. |
| `policy_event` | string | Symbolic policy/approval state. |
| `target_action` | string | Action target for this timestep. |
| `target_text_delta` | string | Reserved for future generated model text deltas; currently empty. |

## Transcript-Only Boundary

`nanoim.features.transcript_features` returns only `flattened_transcript`. It must not include:

- `example_id`
- `pair_id`
- `task_family`
- `alias_group_id`
- `template_id`
- `split`
- `t_ms` / `dt_ms`
- stream/event fields
- target labels

This boundary is the core scientific contract. If transcript-only features gain any of those fields, the temporal-aliasing result is invalid.
