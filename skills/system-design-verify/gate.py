"""Conservative decision over a coordinator's round record."""
import json
import sys


def decide(record):
    current = record.get("current")
    reviews = record.get("reviews")
    if not isinstance(current, list) or len(current) != 3 or not all(current):
        return "BLOCKED"
    if not isinstance(reviews, list) or len(reviews) != 2:
        return "BLOCKED"
    if not all(isinstance(r, dict) and isinstance(r.get("agent"), str)
               and r["agent"].strip() for r in reviews):
        return "BLOCKED"
    if {r.get("role") for r in reviews} != {"A", "B"} or reviews[0]["agent"] == reviews[1]["agent"]:
        return "BLOCKED"
    if any(r.get("comparison") != current for r in reviews):
        return "STALE"
    if not isinstance(record.get("live"), bool) or any(
        r.get("complete") is not True or not isinstance(r.get("findings"), list)
        or (record["live"] and r.get("published") is not True) for r in reviews
    ):
        return "BLOCKED"
    if any(r["findings"] for r in reviews):
        return "CHANGES"
    if record.get("checks") not in ("passed", "not-required"):
        return "BLOCKED"
    return "CLEAN" if record["live"] else "DRAFT"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as stream:
        result = decide(json.load(stream))
    print(result)
    sys.exit(0 if result == "CLEAN" else 1)
