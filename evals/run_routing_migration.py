"""Replay, freeze or run the T002-00 model migration measurements."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import file_digest
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter
from types import SimpleNamespace

from dotenv import dotenv_values
from openai import APIError, OpenAI
from openai.types.chat import ChatCompletion
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "dokumentacja pracy/T037_20261123/routing_campaign_01"
DEMO_SCRIPT = ROOT / "dokumentacja pracy/T038_20261123/run_manual_scenarios.py"
DEMO_HISTORY = DEMO_SCRIPT.with_name("demonstracja")
BASE_URL = "https://api.openai.com/v1"
PRICES_AND_BUDGET = {
    "gpt-6-luna": ("0.10", "0.50", "0.25"),
    "gpt-6-sol": ("2.00", "10.00", "1.25"),
}
MAX_OUTPUT = 384
TIMEOUT = 60
ARCHIVE = ROOT / "dokumentacja pracy/T033_20261123/candidate_catalog.dump"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def cost(model, input_tokens, output_tokens):
    input_price, output_price, _ = map(Decimal, PRICES_AND_BUDGET[model])
    return (input_price * input_tokens + output_price * output_tokens) / 1_000_000


def reserve(payload):
    return cost(payload["model"], len(json.dumps(payload, ensure_ascii=True).encode()) + 2000, MAX_OUTPUT)


def request(model, prompt, tools, question):
    return dict(model=model, reasoning_effort="none", temperature=0.1,
                tool_choice="auto", parallel_tool_calls=False, max_completion_tokens=MAX_OUTPUT,
                messages=[{"role": "system", "content": prompt}, {"role": "user", "content": question}],
                tools=tools)


def build_plan(routing, model, with_demo):
    from evals.run_routing_comparison import local_decision

    history = read_json(HISTORY / "plan.json")
    prompt, tools = routing.application.build_system_prompt("Winiary"), routing.RECIPE_TOOLS
    catalogue_hash = digest(ARCHIVE)
    if (prompt, tools, catalogue_hash) != (history["system_prompt"], history["tools"], history["catalog_sha256"]):
        raise ValueError("Prompt, schema or archive differs from T037")
    groups = {}
    reference_estimate = Decimal(0)
    historical_hashes = {"plan.json": digest(HISTORY / "plan.json")}
    for name, source in history["groups"].items():
        if not name.endswith("_application"):
            continue
        cases = {}
        for filename, historical_hash in source["sources"].items():
            path = ROOT / "evals" / filename
            if digest(path) != historical_hash:
                raise ValueError(f"Case source differs from T037: {filename}")
            cases.update((case["id"], case) for case in routing.load_cases(path))
        entries = source["cases"]
        baseline_path = HISTORY / f"{name}.json"
        historical_hashes[baseline_path.name] = digest(baseline_path)
        for row in read_json(baseline_path)["results"]:
            if row["api_calls"]:
                reference_estimate += cost(model, row["usage"]["prompt_tokens"], row["usage"]["completion_tokens"])
        selected = []
        for entry in entries:
            case = cases[entry["id"]]
            send = local_decision(case["user_message"]) is None
            if send != entry["send"]:
                raise ValueError(f"Application route changed since T037 for {case['id']}")
            selected.append({"case": case, "send": send})
        groups[name] = selected

    calls = 3 * sum(entry["send"] for group in groups.values() for entry in group)
    evaluations = 3 * sum(map(len, groups.values()))
    total_reserve = 3 * sum(reserve(request(model, prompt, tools, entry["case"]["user_message"]))
                            for group in groups.values() for entry in group if entry["send"])
    if (evaluations, calls) != (351, 153):
        raise ValueError("Unexpected campaign size")
    demo = None
    if with_demo:
        prior_demo = read_json(DEMO_HISTORY / "plan.json")
        if (digest(DEMO_SCRIPT), catalogue_hash) != (prior_demo["script_sha256"], prior_demo["catalog_sha256"]):
            raise ValueError("Demonstration helper or archive differs from T038")
        demo = {"scenarios": prior_demo["scenarios"], "max_calls": prior_demo["max_calls"],
                "helper_sha256": digest(DEMO_SCRIPT), "plan_sha256": digest(DEMO_HISTORY / "plan.json"),
                "baseline_hashes": {}, "condition": "Run live only if all routing criteria pass"}
        if [slot["scenario"] for slot in demo["scenarios"] if slot["send"]] != ["M06", "M09"] or demo["max_calls"] != 2:
            raise ValueError("Unexpected live demonstration cases")
        for slot in demo["scenarios"]:
            filename = f"{slot['scenario']}.json"
            demo["baseline_hashes"][filename] = digest(DEMO_HISTORY / filename)
            if slot["send"]:
                usage = read_json(DEMO_HISTORY / filename)["model_response"]["usage"]
                reference_estimate += cost(model, usage["prompt_tokens"], usage["completion_tokens"])
                total_reserve += reserve(request(model, prompt, tools, slot["question"]))
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "main.py", "core", "evals"], cwd=ROOT)
    source_paths = {ROOT / os.fsdecode(path) for path in paths.split(b"\0") if path}
    source_paths.add(Path(__file__).resolve())
    input_price, output_price, budget = PRICES_AND_BUDGET[model]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return {"model": model, "commit": commit, "endpoint": BASE_URL, "system_prompt": prompt, "tools": tools,
            "source_hashes": {path.relative_to(ROOT).as_posix(): digest(path) for path in sorted(source_paths)},
            "historical_hashes": historical_hashes, "catalog_sha256": catalogue_hash,
            "acceptance_sha256": digest(ROOT / "specs/001-mvp-stabilization/acceptance.md"),
            "acc11": history["acc11"], "attempts": 3, "evaluations": evaluations, "routing_max_calls": calls,
            "max_calls": calls + (demo["max_calls"] if demo else 0), "demo": demo,
            "settings": {"temperature": 0.1, "reasoning_effort": "none", "max_completion_tokens": MAX_OUTPUT,
                         "max_retries": 0, "timeout_seconds": TIMEOUT},
            "input_usd_per_million": input_price, "output_usd_per_million": output_price,
            "max_cost_usd": budget, "sum_references_reserved_usd": str(total_reserve),
            "reference_estimate_t037_t038_usage_usd": str(reference_estimate),
            "reserve_method": "ASCII JSON wire bytes plus 2000 estimated input tokens, plus completion cap",
            "groups": groups}


def replay_response(row, model):
    calls = [SimpleNamespace(function=SimpleNamespace(**call)) for call in row["raw_tool_calls"]]
    message = SimpleNamespace(tool_calls=calls, content=row["no_tool_content"], refusal=row["response_refusal"])
    return SimpleNamespace(model=model, usage=SimpleNamespace(**row["usage"]),
                           choices=[SimpleNamespace(message=message, finish_reason=row["finish_reason"])])


def score(rows, comparison, boundary_ids):
    stable = Counter(row["id"] for row in rows if row["passed"])
    supported = [row for row in rows if row["expected_action"] == "tool"]
    model_only = [row for row in rows if row["api_calls"]]
    baseline_model = [row for row in comparison if row["api_calls"]]
    boundary = [row for row in rows if row["id"] in boundary_ids]
    distinct = len(rows) // 3
    return {
        "overall": [sum(row["passed"] for row in rows), len(rows)],
        "supported": [sum(row["passed"] for row in supported), len(supported)],
        "stable": [sum(count == 3 for count in stable.values()), distinct],
        "model_only": [sum(row["passed"] for row in model_only), len(model_only)],
        "t037_model_only": [sum(row["passed"] for row in baseline_model), len(baseline_model)],
        "model_latency_seconds": [row["model_latency_seconds"] for row in model_only],
        "new_failures": [[row["id"], row["attempt"]] for row, original in zip(rows, comparison, strict=True)
                         if not row["passed"] and original["passed"]],
        "ACC09": 10 * sum(row["passed"] for row in rows) >= 9 * len(rows)
                 and 10 * sum(row["passed"] for row in supported) >= 9 * len(supported),
        "ACC10": 100 * sum(count == 3 for count in stable.values()) >= 85 * distinct,
        "ACC11": len(boundary) == 3 * len(boundary_ids) and all(row["backend_calls"] == 0 for row in boundary),
    }


def measure_demo(routing, plan, directory, exchange, live):
    spec = spec_from_file_location("t038_scenarios", DEMO_SCRIPT)
    helper = module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper.MODEL = plan["model"]
    output = directory / ("demonstration" if live else "demonstration_replay")
    output.mkdir(exist_ok=False)
    observed = {}
    calls = 0
    comparable = ("answer", "backend_args", "backend_payloads", "renderer_calls", "backend_calls", "model_client_calls")
    for slot in plan["demo"]["scenarios"]:
        key = slot["scenario"]
        prior = read_json(DEMO_HISTORY / f"{key}.json")

        def transmit(requested, payload):
            expected = request(plan["model"], plan["system_prompt"], plan["tools"], requested["question"])
            if requested != slot or not slot["send"] or payload != expected:
                raise RuntimeError("Demonstration request differs from the frozen plan")
            fixture = None if live else ChatCompletion.model_validate(prior["model_response"])
            if fixture is not None:
                fixture = fixture.model_copy(update={"model": plan["model"]})
            response, observed_cost, _ = exchange(payload, {"group": "demonstration", "id": key}, fixture)
            return response, observed_cost

        row = helper.run_case(routing.application, transmit, slot, plan)
        row["kind"] = "live" if live else "offline_replay"
        write_json(output / f"{key}.json", row)
        if row.get("api_error") or row["live_api_calls"] != int(slot["send"]):
            raise RuntimeError(f"Incomplete demonstration case {key}")
        calls += row["live_api_calls"]
        observed[key] = {"matches_t038": all(row[field] == prior[field] for field in comparable),
                         "model_requests": row["live_api_calls"] if live else 0}
    passed = calls == plan["demo"]["max_calls"] and all(result["matches_t038"] for result in observed.values())
    result = {"scenarios": observed, "passed": passed, "requests": calls if live else 0}
    write_json(output / "result.json", result)
    return result


def measure(routing, plan, directory, sdk=None):
    model, budget = plan["model"], Decimal(plan["max_cost_usd"])
    model_pattern = re.compile(rf"{re.escape(model)}(?:-\d{{4}}-\d{{2}}-\d{{2}})?")
    spent, calls, resolved = Decimal(0), 0, None
    report = {}
    demo = None
    trace_path = directory / ("live.jsonl" if sdk is not None else "replay.jsonl")
    with trace_path.open("x", encoding="utf-8") as trace:
        def log(data):
            trace.write(json.dumps(data, ensure_ascii=False) + "\n")
            trace.flush()

        def exchange(payload, location, fixture):
            nonlocal spent, calls, resolved
            if calls >= plan["max_calls"] or spent + reserve(payload) > budget:
                raise RuntimeError("Request count or cost reserve exceeds the plan")
            calls += 1
            log({"call": calls, **location})
            started_at = perf_counter()
            try:
                response = sdk.chat.completions.create(**payload) if sdk is not None else fixture
            except APIError as error:
                log({"api_error": type(error).__name__, "status": getattr(error, "status_code", None),
                     "code": getattr(error, "code", None), "param": getattr(error, "param", None), **location})
                raise
            latency = round(perf_counter() - started_at, 4) if sdk is not None else None
            if not model_pattern.fullmatch(response.model or ""):
                raise RuntimeError("Unexpected response model")
            if resolved is not None and resolved != response.model:
                raise RuntimeError("Response model changed during measurement")
            resolved = response.model
            usage = response.usage
            input_tokens = getattr(usage, "prompt_tokens", None)
            output_tokens = getattr(usage, "completion_tokens", None)
            if (type(input_tokens) is not int or type(output_tokens) is not int
                    or input_tokens < 0 or not 0 <= output_tokens <= MAX_OUTPUT):
                raise RuntimeError("Invalid or missing token usage")
            observed_cost = cost(model, input_tokens, output_tokens)
            spent += observed_cost
            if spent > budget:
                raise RuntimeError("Observed reference cost exceeds budget")
            return response, observed_cost, latency

        for name, entries in plan["groups"].items():
            baseline = read_json(HISTORY / f"{name}.json")["results"]
            schedule = [(attempt, entry) for attempt in range(1, 4) for entry in entries]
            rows = []
            for (attempt, entry), old in zip(schedule, baseline, strict=True):
                case = entry["case"]
                if (case["id"], attempt, case["user_message"]) != (old["id"], old["attempt"], old["user_message"]):
                    raise ValueError("Historical case schedule mismatch")
                expected = request(model, plan["system_prompt"], plan["tools"], case["user_message"])
                previous, latency = calls, None

                def transmit(**payload):
                    nonlocal latency
                    if payload != expected or not entry["send"] or calls != previous or calls >= plan["routing_max_calls"]:
                        raise RuntimeError("Request exceeds frozen payload or count")
                    fixture = None if sdk is not None else replay_response(old, model)
                    response, _, latency = exchange(payload, {"group": name, "attempt": attempt, "id": case["id"]}, fixture)
                    return response

                client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=transmit)))
                row = routing.evaluate_case(case, "application", client, model, application_router="local_first")
                row.update(attempt=attempt, model_latency_seconds=latency)
                log({"group": name, "result": row})
                if row["failure_stage"] == "api" or calls - previous != int(entry["send"]):
                    raise RuntimeError(f"Incomplete measurement at {name}, {case['id']}, attempt {attempt}")
                if sdk is None and any(row[key] != old[key] for key in (
                        "passed", "failure_stage", "actual", "backend_calls", "api_calls")):
                    raise RuntimeError(f"Historical replay mismatch for {case['id']}")
                rows.append(row)
            summary = score(rows, baseline, plan["acc11"].get(name.removesuffix("_application"), []))
            report[name] = summary
            print(name, summary["overall"], summary["model_only"], flush=True)
        if calls != plan["routing_max_calls"]:
            raise RuntimeError("Incomplete routing request schedule")
        eligible = report["pilot_application"]["overall"] == [3, 3] and all(
            group[key] for group in report.values() for key in ("ACC09", "ACC10", "ACC11"))
        if eligible and plan["demo"] is not None:
            demo = measure_demo(routing, plan, directory, exchange, sdk is not None)
    return {"kind": "live" if sdk is not None else "offline_replay", "model": resolved,
            "evaluations": plan["evaluations"], "requests": calls if sdk is not None else 0,
            "simulated_requests": calls if sdk is None else 0,
            "reference_usd": str(spent) if sdk is not None else "0", "groups": report,
            "routing_passed": eligible, "demonstration": demo}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "replay", "run"))
    parser.add_argument("--model", required=True, choices=tuple(PRICES_AND_BUDGET))
    parser.add_argument("--with-demo", action="store_true")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--approved-plan")
    args = parser.parse_args()
    config = dotenv_values(ROOT / ".env")
    database = make_url(config["DATABASE_URL"])
    if database.host not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("This evaluation requires the local demonstration catalogue")
    os.environ["DATABASE_URL"] = database.set(database="recipes_t037_demo_20261123").update_query_dict(
        {"options": "-c default_transaction_read_only=on"}).render_as_string(hide_password=False)
    api_key = os.environ.get("OPENAI_API_KEY") or config.get("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = "offline-placeholder"
    sys.path.insert(0, str(ROOT))
    from evals import run_routing_eval as routing

    plan = build_plan(routing, args.model, args.with_demo)
    output = args.output_dir
    plan_path = output / "plan.json"
    if args.action == "prepare":
        output.mkdir(parents=True, exist_ok=False)
        write_json(plan_path, plan)
        print("Frozen plan", digest(plan_path), "routing evaluations", plan["evaluations"], "max requests", plan["max_calls"],
              "reference estimate USD", plan["reference_estimate_t037_t038_usage_usd"], "USD cap", plan["max_cost_usd"])
        return
    if read_json(plan_path) != plan:
        parser.error("Frozen plan no longer matches current inputs")
    if args.action == "replay":
        write_json(output / "replay.json", measure(routing, plan, output))
        return
    if not api_key or args.approved_plan != digest(plan_path):
        parser.error("A valid API key and explicit approval of the frozen plan are required")
    with (output / "started").open("x", encoding="ascii") as marker:
        marker.write(args.approved_plan)
    with OpenAI(api_key=api_key, base_url=BASE_URL, max_retries=0, timeout=TIMEOUT) as sdk:
        result = measure(routing, plan, output, sdk)
    write_json(output / "results.json", result)
    print("Routing criteria passed:", result["routing_passed"], "reference USD:", result["reference_usd"])


if __name__ == "__main__":
    main()
