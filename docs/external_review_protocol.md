# External Review Protocol

nanoIM separates internal adversarial preparation from actual outside scrutiny.
`reports/simulated_reviewer_gauntlet.json` can show that the repository has prepared answers, but it cannot satisfy the external-review gate.

Actual review evidence lives under `external_review/reviews/*.json` and is validated with:

```bash
uv run python -m nanoim.external_review --out reports/external_review_validation.json
```

The command intentionally exits non-zero until a valid external review or independent replication packet exists. `nanoim.world_class` also runs the validator and records the failing report without converting it into a passing gate.

## Packet Schema

Each packet must be JSON with this shape:

```json
{
  "schema_version": "nanoim.external_review.v1",
  "reviewer": {
    "name": "External Reviewer",
    "role": "research engineer"
  },
  "reviewer_is_internal": false,
  "simulated": false,
  "conflict_statement": "No employment, authorship, or financial conflict with this repository.",
  "commit_sha": "current git commit sha",
  "commands_run": [
    "uv sync --dev",
    "uv run pytest",
    "uv run python -m nanoim.reviewer_gauntlet",
    "uv run python -m nanoim.world_class --reports-dir reports",
    "uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md"
  ],
  "artifacts_reviewed": [
    "reports/frontier_judgement.json",
    "reports/critical_acclaim_audit.json",
    "reports/simulated_reviewer_gauntlet.json",
    "CLAIM_LEDGER.md"
  ],
  "result": {
    "tests_passed": true,
    "symbolic_release_reproduced": true,
    "world_class_ready_observed": false,
    "verdict": "replicated_with_limits"
  }
}
```

## Passing Conditions

- The packet must name a real reviewer or public handle and role.
- `reviewer_is_internal` and `simulated` must both be false.
- `commit_sha` must match the current repository `HEAD`.
- The reviewer must have run the required command fragments.
- The packet must review the claim ledger, frontier judgement, critical-acclaim sidecar, and simulated gauntlet.
- The verdict must be `replicated`, `replicated_with_limits`, or `reviewed_with_limits`.

This protocol records replication evidence. It does not imply endorsement, acclaim, employment affiliation, or natural human-event validity.
