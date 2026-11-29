"""One hundred original independently labelled neutral-contract cases.

Labels are authored with each transformation, never obtained from the validator.
The corpus is synthetic and has no live-provider responses or credentials.
"""

from copy import deepcopy


def build_corpus() -> dict:
    """Build fifty valid cases and fifty deliberate contract violations."""
    valid_arguments = [
        {},
        {"text": "synthetic"},
        {"count": 0},
        {"active": True},
        {"missing": None},
        {"items": [1, "x", False, None]},
        {"nested": {"flag": False}},
        {"unicode": "नमस्ते"},
        {"number": 1.25},
        {"empty": [[], {}]},
    ]
    cases = []
    for batch in range(5):
        for index, args in enumerate(valid_arguments):
            call = {
                "id": f"call_{batch}_{index}",
                "name": f"tool_{batch}_{index}",
                "arguments": deepcopy(args),
            }
            cases.append(
                {
                    "id": f"valid-{batch}-{index}",
                    "expected_valid": True,
                    "category": f"valid-shape-{index}",
                    "payload": {"schema_version": 2, "calls": [call]},
                }
            )
        for index in range(10):
            call = {"id": f"bad_{batch}_{index}", "name": "lookup", "arguments": {"batch": batch}}
            payload = {"schema_version": 2, "calls": [call]}
            if index == 0:
                payload["schema_version"] = 3
            elif index == 1:
                payload["schema_version"] = True
            elif index == 2:
                call["name"] = "bad-name"
            elif index == 3:
                call["arguments"] = "{}"
            elif index == 4:
                call.pop("id")
            elif index == 5:
                payload["calls"].append(deepcopy(call))
            elif index == 6:
                call["extra"] = "not-supported"
            elif index == 7:
                call["arguments"] = []
            elif index == 8:
                call["id"] = ""
            else:
                call["name"] = "x" * 65
            cases.append(
                {
                    "id": f"invalid-{batch}-{index}",
                    "expected_valid": False,
                    "category": f"invalid-rule-{index}",
                    "payload": payload,
                }
            )
    return {"schema_version": 2, "corpus": cases}
