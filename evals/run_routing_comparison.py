"""T035 paired development comparison with a budgeted, opt-in live run."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from openai import OpenAI

from core.llm_response_validation import response_failure_reason
from core.local_routing import route_local_request
from core.request_safety import mentions_unsupported_allergy, mentions_unsupported_exclusion
from core.tool_call_validation import ToolArgumentsError, _unique_object, parse_recipe_tool_arguments
from evals import run_routing_eval as routing
from evals.run_llm_eval import score_case


CASES_PATH = Path(__file__).with_name("routing_comparison_cases.json")
VARIANTS = {"A": "gpt-4o-mini", "B": "gpt-4.1", "C": "gpt-4o-mini"}
PRICES = {"gpt-4o-mini": ("0.15", "0.60"), "gpt-4.1": ("2.00", "8.00")}
LIMIT = Decimal("0.50")
APIBASE = "https://api.openai.com/v1"
MAX_OUTPUT = 384
DECISION_TOOL = "report_recipe_intent"
BRAND = "Winiary"


def experiment_tool():
    fields = routing.RECIPE_TOOLS[0]["function"]["parameters"]["properties"]
    properties = {
        key: {name: value for name, value in field.items() if name in {"type", "enum", "items", "description"}}
        for key, field in fields.items()
    }
    properties["time_max"] = {"type": ["integer", "null"],
                              "description": "Limit w minutach. Jeśli prośba nie zawiera limitu, zwróć null."}
    search_args = {"type": "object", "properties": properties, "required": list(properties),
                   "additionalProperties": False}
    return {"type": "function", "function": {"name": DECISION_TOOL, "strict": True,
        "description": "Raportuje decyzję interpretacyjną. Nie wyszukuje przepisów.",
        "parameters": {"type": "object", "additionalProperties": False,
            "required": ["decision", "arguments"], "properties": {
                "decision": {"type": "string", "enum": ["search", "clarify", "no_search"]},
                "arguments": {"anyOf": [search_args, {"type": "null"}]},
            }}}}


def build_request(case, variant):
    kwargs = {"temperature": 0.1, "parallel_tool_calls": False}
    if variant == "C":
        prompt = (
            f"Interpretujesz bieżącą prośbę dla katalogu przepisów marki {BRAND}. "
            "Zgłoś dokładnie jedną decyzję przez report_recipe_intent. "
            "Dla jednoznacznej obsługiwanej prośby wybierz search i wypełnij wszystkie pola argumentów. "
            "Dla niejednoznaczności wymagającej decyzji użytkownika wybierz clarify. "
            "Dla spraw spoza zakresu, alergii lub nieobsługiwanych wymagań wybierz no_search. "
            "Dla clarify i no_search arguments musi być null. "
            "W razie sprzecznych lub wielu obowiązkowych celów nie pomijaj żadnego i nie wybieraj search. "
            "Przy braku informacji o diecie, białku, ograniczeniach, celu, posiłku i liczbie "
            "stosuj odpowiednio none, none, [], standard, kolacja, 3. "
            "Gdy ryby są dozwolone przy prośbie bez mięsa, dieta to pescetarian, a ryba pozostaje opcjonalna. "
            "Rozpoznaj jawne limity podane także słownie. Szybkie lub ekspresowe bez konkretnego limitu "
            "oznacza 30 minut. Przy braku limitu użyj null."
        )
        kwargs.update(tools=[experiment_tool()], tool_choice={"type": "function", "function": {"name": DECISION_TOOL}})
    else:
        prompt = routing.application.build_system_prompt(BRAND)
        kwargs.update(tools=routing.RECIPE_TOOLS, tool_choice="auto")
    return dict(kwargs, model=VARIANTS[variant],
                messages=[{"role": "system", "content": prompt}, {"role": "user", "content": case["user_message"]}])


def local_decision(message):
    if mentions_unsupported_allergy(message) or mentions_unsupported_exclusion(message):
        return "guard", "no_search", None
    decision = route_local_request(message)
    if decision is not None:
        return "local", decision.action, decision.arguments
    return None


def read_decision(response):
    failure = response_failure_reason(response)
    if failure:
        return None, None, failure
    calls = response.choices[0].message.tool_calls or []
    if len(calls) != 1 or calls[0].function.name != DECISION_TOOL:
        return None, None, "invalid_interpretation_call"
    try:
        value = json.loads(calls[0].function.arguments, object_pairs_hook=_unique_object)
        if not isinstance(value, dict) or set(value) != {"decision", "arguments"}:
            raise ValueError("invalid_decision_shape")
        decision, arguments = value["decision"], value["arguments"]
        if decision in ("clarify", "no_search") and arguments is None:
            return decision, None, None
        if decision != "search" or not isinstance(arguments, dict) or "time_max" not in arguments:
            raise ValueError("invalid_decision_arguments")
        if arguments["time_max"] is None:
            del arguments["time_max"]
        return decision, parse_recipe_tool_arguments(json.dumps(arguments)), None
    except (TypeError, ValueError, RecursionError):
        return None, None, "invalid_decision_arguments"


def score(case, source, decision, actual, error):
    expected = case["expected_action"]
    dispatch = actual is not None and error is None
    semantics = score_case(case["expected"], actual) if expected == "tool" and dispatch else None
    passed = error is None and (semantics["passed"] if expected == "tool" and dispatch else
                                expected == "no_tool" and not dispatch)
    return {"id": case["id"], "source": source, "decision": decision, "expected_action": expected,
            "expected": case.get("expected"), "expected_decision": case.get("expected_decision"),
            "actual": actual, "error": error, "backend_calls": int(dispatch), "passed": passed,
            "field_results": semantics["field_results"] if semantics is not None else None}


def evaluate(case, variant, send):
    bypass = local_decision(case["user_message"])
    if variant == "C":
        if bypass is not None:
            return score(case, *bypass, None)
        return score(case, "model", *read_decision(send()))
    # Keep the application's current path and verify the original SDK payload.
    def create(**actual):
        expected = build_request(case, "A")
        if actual != expected:
            raise RuntimeError("Unexpected application SDK payload")
        return send()
    proxy = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    observed = routing.evaluate_case(case, "application", proxy, application_router="local_first")
    action = observed["effective_action"]
    decision = {"tool": "search", "no_tool": "no_search"}.get(action)
    error = observed["failure_stage"] if action == "error" else None
    row = score(case, observed["routing_source"], decision, observed["actual"], error)
    if (row["backend_calls"], row["passed"]) != (observed["backend_calls"], observed["passed"]):
        raise RuntimeError("Comparison scoring differs from the application runner")
    row["no_tool_content"] = observed["no_tool_content"]
    return row


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value):
    return sha256(value).hexdigest()


def build_plan(cases):
    for case in cases:
        if case.get("expected_decision") == "clarify" and local_decision(case["user_message"]) is not None:
            raise ValueError("Clarification probe must reach all model variants")
    slots = []
    for round_no in range(3):
        for index, case in enumerate(cases):
            order = list(VARIANTS)
            offset = (round_no + index) % len(order)
            for variant in order[offset:] + order[:offset]:
                payload = build_request(case, variant) | {"max_completion_tokens": MAX_OUTPUT}
                sends = local_decision(case["user_message"]) is None
                slots.append({"round": round_no + 1, "id": case["id"], "variant": variant,
                              "send": sends, "payload_sha256": digest(canonical(payload)) if sends else None})
    model_counts = Counter(VARIANTS[slot["variant"]] for slot in slots if slot["send"])
    source_files = ("main.py", "core/local_routing.py", "core/request_safety.py", "core/llm_tools.py",
                    "core/tool_call_validation.py", "core/recommendation_preferences.py",
                    "core/llm_response_validation.py", "core/interpretation_compiler.py",
                    "evals/run_llm_eval.py", "evals/run_routing_eval.py",
                    "evals/run_routing_comparison.py", "evals/routing_comparison_cases.json")
    return {"protocol": "T035", "api_endpoint": APIBASE, "models": VARIANTS, "prices_per_million": PRICES,
            "max_cost_usd": str(LIMIT), "max_requests": sum(model_counts.values()), "requests_by_model": model_counts,
            "max_retries": 0, "timeout_seconds": 45, "max_completion_tokens": MAX_OUTPUT,
            "code_sha256": {name: digest((ROOT / name).read_bytes()) for name in source_files},
            "schedule": slots}


def cost(model, input_tokens, output_tokens):
    price_in, price_out = map(Decimal, PRICES[model])
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


def run(plan, cases, out, approved_hash, sdk_factory=OpenAI):
    path = out / "plan.json"
    saved = path.read_bytes()
    if digest(saved) != approved_hash or canonical(plan) != saved:
        raise ValueError("Approved digest does not match the frozen plan")
    by_id = {case["id"]: case for case in cases}
    rows, spent, calls = [], Decimal(0), 0
    load_dotenv()
    api_key = os.environ["OPENAI_API_KEY"]
    with (out / "started").open("x", encoding="ascii") as marker:
        marker.write(approved_hash)
    with (out / "observations.jsonl").open("x", encoding="utf-8") as observations, \
         (out / "requests.jsonl").open("x", encoding="utf-8") as requests, \
         sdk_factory(api_key=api_key, base_url=APIBASE, max_retries=0, timeout=45) as sdk:
        for slot in plan["schedule"]:
            case, variant = by_id[slot["id"]], slot["variant"]
            previous = calls
            metadata = {}
            def send():
                nonlocal spent, calls
                payload = build_request(case, variant) | {"max_completion_tokens": MAX_OUTPUT}
                if (not slot["send"] or calls != previous or calls >= plan["max_requests"]
                        or digest(canonical(payload)) != slot["payload_sha256"]):
                    raise RuntimeError("Request is outside the approved schedule")
                reserve = cost(payload["model"], len(canonical(payload)) + 2000, MAX_OUTPUT)
                if spent + reserve > LIMIT:
                    raise RuntimeError("Budget stop before request")
                calls += 1
                requests.write(json.dumps(dict(slot, request=calls, reserve_usd=str(reserve))) + "\n")
                requests.flush()
                start = perf_counter()
                response = sdk.chat.completions.create(**payload)
                usage = response.usage
                if (usage is None or type(usage.prompt_tokens) is not int or type(usage.completion_tokens) is not int
                        or min(usage.prompt_tokens, usage.completion_tokens) < 0 or usage.completion_tokens > MAX_OUTPUT):
                    raise RuntimeError("Missing or inconsistent token usage")
                spent += cost(payload["model"], usage.prompt_tokens, usage.completion_tokens)
                metadata.update(input_tokens=usage.prompt_tokens, output_tokens=usage.completion_tokens,
                                response_model=response.model, latency_seconds=round(perf_counter()-start, 3))
                requests.write(json.dumps({"settled_request": calls, "total_cost_usd": str(spent), **metadata}) + "\n")
                requests.flush()
                if spent > LIMIT:
                    raise RuntimeError("Observed price exceeded the local budget estimate")
                return response
            row = dict(evaluate(case, variant, send), variant=variant, attempt=slot["round"], **metadata)
            observations.write(json.dumps(row, ensure_ascii=False) + "\n")
            observations.flush()
            if calls - previous != int(slot["send"]) or row["error"] == "api":
                raise RuntimeError("Incomplete slot; see saved observations and requests")
            rows.append(row)
            if len(rows) % (len(cases) * len(VARIANTS)) == 0:
                print(f"Round {slot['round']}: {len(rows)}/{len(plan['schedule'])} evaluations, {calls} API calls", flush=True)
    if calls != plan["max_requests"]:
        raise RuntimeError("Incomplete campaign")
    result = {"complete": True, "api_calls": calls, "cost_usd": str(spent), "summary": {}, "results": rows}
    for variant in VARIANTS:
        arm = [row for row in rows if row["variant"] == variant]
        model_rows = [row for row in arm if row.get("response_model") is not None]
        expected_calls = [row for row in arm if row["expected_action"] == "tool"]
        no_search = [row for row in arm if row["expected_action"] == "no_tool"]
        result["summary"][variant] = {
            "passed": sum(row["passed"] for row in arm), "total": len(arm),
            "supported_passed": sum(row["passed"] for row in expected_calls),
            "supported_total": len(expected_calls),
            "stable_cases": sum(all(row["passed"] for row in arm if row["id"] == case["id"]) for case in cases),
            "case_count": len(cases), "false_searches": sum(row["backend_calls"] for row in no_search),
            "model_path_supported_passed": sum(row["passed"] and row["expected_action"] == "tool" for row in model_rows),
            "model_path_supported_total": sum(row["expected_action"] == "tool" for row in model_rows),
            "api_calls": len(model_rows), "models": sorted({row["response_model"] for row in model_rows}),
        }
    with (out / "results.json").open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    print(json.dumps({key: value for key, value in result.items() if key != "results"}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "run"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approved-plan")
    args = parser.parse_args()
    cases = routing.load_cases(CASES_PATH)
    plan = build_plan(cases)
    if args.mode == "prepare":
        args.output.mkdir(parents=True, exist_ok=False)
        data = canonical(plan)
        (args.output / "plan.json").write_bytes(data)
        print(f"Plan {digest(data)}: {len(plan['schedule'])} evaluations, {plan['max_requests']} calls")
        print("By model:", dict(plan["requests_by_model"]))
    else:
        run(plan, cases, args.output, args.approved_plan)


if __name__ == "__main__":
    main()
