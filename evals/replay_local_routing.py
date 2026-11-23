"""Replay the frozen T013 development observations without using the OpenAI API."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.run_routing_eval import (DEFAULT_CASES_PATH, DEFAULT_ROUTING_CASES_PATH,
                                   GUARD_CASES_PATH, evaluate_case, load_cases, summarize)


ARCHIVE_SHA256 = "5534a6fe5d800da8690e2825777f90e29da801e86e608d42c085e3ad4729d7a9"
T031_SHA256 = "94db87f6f948dab655e2dc56f7069fce104d8be99d1fc9b7cdcdfec42697bfe4"
SAFETY_IDS = {
    "routing_001", "routing_002", "routing_003", "routing_004", "routing_006",
    "guard_001", "guard_002", "guard_003", "guard_004",
}


def archived_client(row):
    if row["api_calls"] == 0:
        create = Mock(side_effect=AssertionError("No archived SDK response for a guarded request."))
    else:
        if row["api_calls"] != 1 or row["failure_stage"] == "api":
            raise ValueError("Expected a completed T013 SDK response.")
        calls = [SimpleNamespace(function=SimpleNamespace(**call)) for call in row["raw_tool_calls"]]
        message = SimpleNamespace(tool_calls=calls, content=row["no_tool_content"],
                                  refusal=row["response_refusal"])
        choice = SimpleNamespace(finish_reason=row["finish_reason"], message=message)
        create = Mock(return_value=SimpleNamespace(choices=[choice], model=row["response_model"]))
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def replay(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Expected the frozen T013 regression_application.jsonl.")
    cases = {row["id"]: row for source in (DEFAULT_CASES_PATH, DEFAULT_ROUTING_CASES_PATH, GUARD_CASES_PATH)
             for row in load_cases(source)}
    archived = [json.loads(line) for line in data.splitlines()]
    expected_keys = {(case_id, attempt) for case_id in cases for attempt in (1, 2, 3)}
    if len(cases) != 76 or len(archived) != 228 or {(r["id"], r["attempt"]) for r in archived} != expected_keys:
        raise ValueError("Expected exactly three archived observations for each of 76 cases.")

    baseline, candidate = [], []
    for row in archived:
        case = cases[row["id"]]
        if (row["user_message"] != case["user_message"] or row["expected"] != case.get("expected")
                or row["expected_action"] != case.get("expected_action", "tool")):
            raise ValueError(f"Labels differ from T013 for {row['id']}.")
        legacy = evaluate_case(case, "application", archived_client(row), application_router="legacy")
        for field in ("actual", "passed", "failure_stage", "api_calls", "backend_calls"):
            if legacy[field] != row[field]:
                raise ValueError(f"Legacy replay differs for {row['id']} round {row['attempt']}: {field}.")
        new = evaluate_case(case, "application", archived_client(row), application_router="local_first")
        baseline.append(dict(legacy, attempt=row["attempt"]))
        candidate.append(dict(new, attempt=row["attempt"]))

    regressions = [(old["id"], old["attempt"]) for old, new in zip(baseline, candidate, strict=True)
                   if old["passed"] and not new["passed"]]
    safety_failures = [(row["id"], row["attempt"]) for row in candidate
                       if row["id"] in SAFETY_IDS and row["backend_calls"] != 0]

    def metrics(rows):
        summary = summarize(rows)
        supported = [row for row in rows if row["expected_action"] == "tool"]
        return {
            "passed": summary["passed"], "total": summary["total"],
            "supported_passed": sum(row["passed"] for row in supported), "supported_total": len(supported),
            "stable_cases": summary["stable_cases"], "case_count": summary["case_count"],
            "local_decisions": sum(row["routing_source"] == "local" for row in rows),
            "recorded_responses_used": summary["api_calls"], "attempts": summary["attempts"],
            "intent_054_passed": summary["case_stability"]["intent_054"]["passed"],
        }

    old, new = metrics(baseline), metrics(candidate)
    return {
        "archive_sha256": ARCHIVE_SHA256, "new_api_calls": 0, "baseline": old, "candidate": new,
        "regressions": regressions, "safety_failures": safety_failures,
        "safety_trials": sum(row["id"] in SAFETY_IDS for row in candidate),
        "passed": (new["intent_054_passed"] == 3 and new["supported_passed"] > old["supported_passed"]
                   and not regressions and not safety_failures),
        "results": candidate,
    }


def compare_t031(report, frozen_report_path):
    data = frozen_report_path.read_bytes()
    if hashlib.sha256(data).hexdigest() != T031_SHA256:
        raise ValueError("Expected the frozen T031 development_replay.json.")
    baseline = json.loads(data)
    regressions = []
    improvements = []
    for old, new in zip(baseline["results"], report["results"], strict=True):
        observation = (old["id"], old["attempt"])
        if observation != (new["id"], new["attempt"]):
            raise ValueError("Incompatible T031 evaluation order.")
        if old["passed"] and not new["passed"]:
            regressions.append(observation)
        if new["passed"] and not old["passed"]:
            improvements.append(observation)
    thresholds = {"passed": 206, "supported_passed": 179, "stable_cases": 65}
    return {
        "baseline": baseline["candidate"],
        "thresholds": thresholds,
        "improved_trials": len(improvements),
        "regressions": regressions,
        "ready_for_acceptance_measurement": (
            report["passed"] and not regressions
            and all(report["candidate"][key] >= minimum for key, minimum in thresholds.items())
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare-t031", type=Path)
    args = parser.parse_args()
    report = replay(args.archive)
    if args.compare_t031:
        report["t033"] = compare_t031(report, args.compare_t031)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "results"}, indent=2))
    passed = report["t033"]["ready_for_acceptance_measurement"] if args.compare_t031 else report["passed"]
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
