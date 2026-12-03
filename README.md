# Replay Conflict Preflight

Independent portfolio prototype inspired by [Thirdlayer's company-specific evaluation workflow](https://www.thirdlayer.inc/), not affiliated with or integrated into Thirdlayer. Thirdlayer already describes producing regression tests from human corrections and replaying historical work. This project explores one small check for a manually curated replay suite **before** promotion: two approved fixtures should not expect different next actions for the same case, scope and policy revision.

## Try it

Requires Python 3.9+ and no dependencies.

```sh
python replay_check.py demo.json
python -m unittest discover -v
```

The synthetic returns demo checks six approved fixtures across four groups, excludes one pending fixture, and blocks one conflict. Under the same **US retail / opened item / v3** case, one approval expects `accept_return` while two expect `route_to_review`. The report exposes each fixture, reviewer and source. It keeps EU retail, revision v2 and unopened items separate. See the [recorded CLI result](demo-result.json).

## Input contract

Pass a UTF-8 JSON array of flat records. Every row requires the nine string fields used in [demo.json](demo.json): `id`, `workflow`, `scope`, `case`, `policy_revision`, `expected_action`, `status`, `reviewer`, and `source`. IDs must be unique after trimming. Status is exactly `approved` or `pending`. Specify the single mutually exclusive next action as a lowercase ASCII slug; hyphens and underscores are intentionally distinct. Use a consistent action vocabulary.

Keys group by workflow, scope, case and policy revision. The first three labels are whitespace-folded, case-folded and NFC-normalized; policy revision is trimmed but remains case-sensitive. Use distinct case labels for differences in permissions, inputs, or other relevant state. This prototype does not infer equivalence between natural-language cases, verify reviewer identities or source claims, interpret rule hierarchies, support acceptable alternative actions, or operate against real systems. Pending records are validated but excluded from the release judgment.

## Exit codes

- **0 / CLEAR:** approved fixtures exist and no conflicting expected action was found.
- **1 / BLOCK:** at least one conflict; reconcile the evidence rather than declaring a winning action.
- **1 / REVIEW:** no approved fixtures; absence of conflicts does not clear promotion.
- **2:** malformed input or unreadable file, with error on stderr.
