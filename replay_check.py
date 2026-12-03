"""Standalone preflight for mutually exclusive replay expectations."""
import argparse
import json
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import unicodedata


class InputError(ValueError):
    """Malformed replay manifest."""


@dataclass(frozen=True, order=True)
class Case:
    workflow: str
    scope: str
    case: str
    policy_revision: str


FIELDS = (
    "id", "workflow", "scope", "case", "policy_revision",
    "expected_action", "status", "reviewer", "source",
)
SLUG = re.compile(r"[a-z][a-z0-9_-]*\Z")


def reject_duplicates(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise InputError(f"duplicate JSON key {name!r}")
        result[name] = value
    return result


def reject_constant(value):
    raise InputError(f"invalid JSON constant {value!r}")


def parse(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=reject_duplicates, parse_constant=reject_constant)


def checked_text(data, name, i):
    value = data.get(name)
    if (not isinstance(value, str) or not value.strip()
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in value)):
        raise InputError(f"row {i}: {name} must be a nonempty printable string")
    return value.strip()


def match_label(s):
    """Labels are human-readable; never use this to normalize logical IDs."""
    return unicodedata.normalize("NFC", " ".join(s.split()).casefold())


def audit(doc):
    if not isinstance(doc, list):
        raise InputError("input must be a JSON array of fixture records")
    groups, ids = {}, set()
    pending = 0
    for i, raw in enumerate(doc, 1):
        if not isinstance(raw, dict):
            raise InputError(f"row {i}: must be an object")
        if set(raw) != set(FIELDS):
            raise InputError(f"row {i}: expected fields: {', '.join(FIELDS)}")
        row = {name: checked_text(raw, name, i) for name in FIELDS}
        ident, action, status = row["id"], row["expected_action"], row["status"]
        if ident in ids:
            raise InputError(f"row {i}: duplicate fixture id {ident!r}")
        ids.add(ident)
        if not SLUG.fullmatch(action):
            raise InputError(f"row {i}: expected_action must be a lowercase action slug")
        if status not in {"approved", "pending"}:
            raise InputError(f"row {i}: status must be approved or pending")
        if status == "pending":
            pending += 1
            continue
        # Policy revisions are identifiers, not free-text labels.
        key = Case(*(match_label(row[k]) for k in ("workflow", "scope", "case")),
                   row["policy_revision"])
        actions = groups.setdefault(key, {})
        actions.setdefault(action, []).append({
            "id": ident, "reviewer": row["reviewer"], "source": row["source"]
        })
    conflicts = []
    for key, actions in sorted(groups.items()):
        if len(actions) > 1:
            conflicts.append({
                "key": vars(key),
                "actions": {
                    action: sorted(evidence, key=lambda item: item["id"])
                    for action, evidence in sorted(actions.items())
                },
            })
    return {
        "status": "BLOCK" if conflicts else "CLEAR" if groups else "REVIEW",
        "approved": len(doc) - pending,
        "pending_excluded": pending,
        "groups_checked": len(groups),
        "conflict_count": len(conflicts),
        "conflicts": conflicts,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="JSON array of review fixtures (local file)")
    args = parser.parse_args(argv)
    try:
        result = audit(parse(args.manifest))
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        print(f"Invalid replay manifest: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return {"CLEAR": 0, "REVIEW": 1, "BLOCK": 1}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
