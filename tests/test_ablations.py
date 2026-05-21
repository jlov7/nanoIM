from __future__ import annotations

from nanoim.ablations import ablate_example, normalize_ablations
from nanoim.data.generate import generate_examples
from nanoim.experiments.sweep import model_dimensions, parse_ablation_specs, split_sweep_spec, sweep_name


def test_normalize_ablations_accepts_comma_and_full() -> None:
    assert normalize_ablations("full") == ()
    assert normalize_ablations("no_audio,no_visual") == ("no_audio", "no_visual")


def test_ablate_example_masks_only_requested_streams() -> None:
    example = next(
        example
        for example in generate_examples("hard")
        if example.task_family == "approval_interruption" and example.example_id.endswith(":a")
    )

    ablated = ablate_example(example, ("no_audio", "no_policy"))

    assert ablated.example_id == example.example_id
    assert ablated.target_action == example.target_action
    assert ablated.flattened_transcript == example.flattened_transcript
    assert all(turn.user_audio_state == "silence" for turn in ablated.turns)
    assert all(turn.policy_event == "none" for turn in ablated.turns)
    assert [turn.visual_event for turn in ablated.turns] == [turn.visual_event for turn in example.turns]


def test_small_model_sweep_spec_does_not_ablate_streams() -> None:
    spec = parse_ablation_specs("small_model")[0]
    model_variant, stream_ablations = split_sweep_spec(spec)

    assert model_variant == "small_model"
    assert stream_ablations == ()
    assert sweep_name(model_variant, stream_ablations) == "small_model"
    assert model_dimensions("hard", "small_model")["hidden_size"] < model_dimensions("hard", "base")["hidden_size"]
