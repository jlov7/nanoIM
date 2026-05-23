# Simulated Reviewer Gauntlet

The simulated reviewer gauntlet is nanoIM's internal adversarial-preparedness check. It is deliberately deterministic, local, and inspectable:

```bash
uv run python -m nanoim.reviewer_gauntlet \
  --out reports/simulated_reviewer_gauntlet.json \
  --markdown-out reports/simulated_reviewer_gauntlet.md
```

The gauntlet simulates pessimistic reviewer personas:

- formal-methods reviewer
- benchmark-leakage reviewer
- non-straw-baseline reviewer
- model-generalization reviewer
- interaction-research reviewer
- reproducibility reviewer
- hosted-CI reviewer
- Hugging Face reviewer
- privacy reviewer
- public-claims reviewer
- employer-affiliation reviewer
- hostile-lab reviewer
- external-review reviewer

Each scenario records an attack, severity, evidence, prepared response, and status. A scenario can pass as `answered` when repo evidence directly addresses it, or as `documented_external_limit` when the right answer is to preserve a blocker rather than pretend the issue is solved.

## What It Can Prove

- The public claim boundaries are visible.
- The strongest obvious objections have prepared evidence paths.
- The release packet is ready for a skeptical reviewer to attack.
- Missing external evidence is not hidden by local polish.

## What It Cannot Prove

- It is not independent review.
- It is not human-subject validation.
- It is not public Hugging Face validation.
- It is not hosted CI.
- It cannot set `world_class_ready=true`.

The current report reaches `answered_or_documented_score=100/100` while `adversarial_preparedness_score` remains capped by outside-evidence scenarios. That split is intentional: documenting an external limit is useful preparation, but it is not the same as solving the limit.
