"""
Retire feedback records of the given types from the GAME_ANALYTICS_CTX context.

Records can't be hard-deleted. Each one is retired by its current state:
  - active          -> remove-feedback  (becomes expired; no longer served to agents)
  - needs_feedback  -> reject-feedback  (becomes rejected; never went live)
Records already expired, rejected or superseded are left alone. This can't be undone:
to bring a rule back, record it again (scripts/record_feedback.py --only "<concept>").

The rules stay in RECORDS in scripts/record_feedback.py, so a full install records them
again unless they're removed there too.

Usage:
  python3 scripts/remove_feedback.py                                   # procedural, retrieval_steer, annotation
  python3 scripts/remove_feedback.py --types procedural,annotation
  python3 scripts/remove_feedback.py --concepts "genre revenue,monthly revenue"   # specific rules, by first concept
  python3 scripts/remove_feedback.py --dry-run                         # list what would be retired
  python3 scripts/remove_feedback.py --context <name>
"""
import json
import os
import subprocess
import sys
import tempfile

DB = "CORTEX_SENSE_DEMO"
SCHEMA = "CONTEXTS"
CONTEXT = "GAME_ANALYTICS_CTX"  # override with --context <name>
CONNECTION = os.environ.get("SNOWFLAKE_CONNECTION_NAME", "CORTEX_SENSE_DEMO_CONN")
DEFAULT_TYPES = ["procedural", "retrieval_steer", "annotation"]
ACTION_BY_STATE = {"active": "remove-feedback", "needs_feedback": "reject-feedback"}


def call(action, **params):
    """One SYSTEM$CORTEX_AGENT_CORTEX_CONTEXT_BUILDER call; returns (response_structured, error)."""
    payload = json.dumps({"action": action, "parameters": {
        "name": CONTEXT, "database_name": DB, "schema_name": SCHEMA, **params}})
    fd, sql_path = tempfile.mkstemp(suffix=".sql")
    with os.fdopen(fd, "w") as f:
        f.write(f"SELECT SYSTEM$CORTEX_AGENT_CORTEX_CONTEXT_BUILDER($${payload}$$) AS result;")
    try:
        r = subprocess.run(["snow", "sql", "-c", CONNECTION, "--enable-templating", "NONE",
                            "--format", "json", "-f", sql_path], capture_output=True, text=True, timeout=180)
    finally:
        os.unlink(sql_path)
    if r.returncode != 0:
        return None, (r.stderr or r.stdout).strip()
    return json.loads(json.loads(r.stdout)[0]["RESULT"]).get("response_structured", {}), None


def label(rec):
    return ((rec.get("targets") or {}).get("concepts") or [rec["type"]])[0]


def main():
    global CONTEXT
    if "--context" in sys.argv:
        CONTEXT = sys.argv[sys.argv.index("--context") + 1]
    types = sys.argv[sys.argv.index("--types") + 1].split(",") if "--types" in sys.argv else DEFAULT_TYPES
    # --concepts limits retirement to records whose first concept matches (one rule each), across all types
    concepts = set(sys.argv[sys.argv.index("--concepts") + 1].split(",")) if "--concepts" in sys.argv else None
    if concepts and "--types" not in sys.argv:
        types = ["procedural", "retrieval_steer", "annotation", "association"]
    dry_run = "--dry-run" in sys.argv

    targets = []
    for t in types:
        res, err = call("list-feedback", type=t, limit=500)
        if err:
            print(f"ERROR listing {t}: {err[:300]}")
            return 1
        targets += [r for r in res.get("records", []) if r["lifecycle_state"] in ACTION_BY_STATE
                    and (concepts is None or label(r) in concepts)]
    scope = f"concept {', '.join(sorted(concepts))}" if concepts else f"type {', '.join(types)}"
    print(f"{len(targets)} record(s) of {scope} to retire in {DB}.{SCHEMA}.{CONTEXT}"
          + (" (dry run)" if dry_run else ""))

    errors = 0
    for i, rec in enumerate(targets, 1):
        action = ACTION_BY_STATE[rec["lifecycle_state"]]
        line = f"  [{i}/{len(targets)}] {rec['type']}: {label(rec)} ({rec['lifecycle_state']} -> {action})"
        if dry_run:
            print(line)
            continue
        res, err = call(action, feedback_id=rec["feedback_id"])
        if err:
            errors += 1
            print(f"{line} ERROR: {err.replace(chr(10), ' ')[:200]}")
        else:
            print(f"{line} OK, now {res.get('lifecycle_state', '?')}")

    if not dry_run:
        print(f"\nDone: {len(targets) - errors} retired, {errors} failed")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
