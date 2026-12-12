"""Small offline reference checker for declared career decision records.

Validates shape/references and evaluates explicit AND/OR groups in three-valued
logic. Does not validate the truth, coverage or sufficiency of supplied facts.
"""
import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path


class PacketError(ValueError):
    """An invalid or unsupported decision packet."""


SOURCE_KINDS = {"self_report", "public_artifact", "external_observation", "measured_result", "assumption"}
OBSERVATION_KINDS = {"public_artifact", "external_observation", "measured_result"}
CONDITION_STATES = {"met", "unmet", "unknown"}
ACTION_KINDS = {"ask", "verify", "review", "explore", "learn", "stop", "hold"}
OUTCOMES = {"pending", "confirmed", "refuted", "inconclusive"}


def demand(condition, message):
    if not condition:
        raise PacketError(message)


def object_at(value, path, required, optional=()):
    demand(isinstance(value, dict), f"{path}: expected object")
    required, allowed = set(required), set(required) | set(optional)
    demand(required <= value.keys(), f"{path}: missing {sorted(required - value.keys())}")
    demand(value.keys() <= allowed, f"{path}: unexpected fields {sorted(value.keys() - allowed)}")
    return value


def array_at(value, path, *, nonempty=False):
    demand(isinstance(value, list), f"{path}: expected array")
    demand(not nonempty or bool(value), f"{path}: must not be empty")
    return value


def text_at(value, path):
    demand(isinstance(value, str) and bool(value.strip()), f"{path}: expected nonempty text")
    return value


def enum_at(value, choices, path):
    text_at(value, path)
    demand(value in choices, f"{path}: unsupported value {value!r}")
    return value


def date_at(value, path):
    text_at(value, path)
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise PacketError(f"{path}: expected YYYY-MM-DD") from exc
    demand(parsed.isoformat() == value, f"{path}: expected YYYY-MM-DD")
    return parsed


def indexed(items, path):
    index = {}
    for i, item in enumerate(array_at(items, path)):
        demand(isinstance(item, dict), f"{path}[{i}]: expected object")
        key = text_at(item.get("id"), f"{path}[{i}].id")
        demand(key not in index, f"{path}: duplicate id {key!r}")
        index[key] = item
    return index


def refs_at(value, index, path, *, nonempty=False):
    refs = array_at(value, path, nonempty=nonempty)
    seen = set()
    for i, ref in enumerate(refs):
        text_at(ref, f"{path}[{i}]")
        demand(ref in index, f"{path}: unknown reference {ref!r}")
        demand(ref not in seen, f"{path}: duplicate reference {ref!r}")
        seen.add(ref)
    return [index[ref] for ref in refs]


def fields_text(obj, fields, path):
    for field in fields:
        text_at(obj[field], f"{path}.{field}")


def validate(packet):
    object_at(packet, "packet", ("schema_version", "fictional", "purpose", "sources", "capabilities",
                                "conditions", "routes", "records", "next_action"))
    demand(type(packet["schema_version"]) is int and packet["schema_version"] == 1,
           "schema_version: expected integer 1")
    demand(type(packet["fictional"]) is bool, "fictional: expected boolean")
    purpose = object_at(packet["purpose"], "purpose", ("goal", "horizon"))
    fields_text(purpose, ("goal", "horizon"), "purpose")
    sources = indexed(packet["sources"], "sources")
    for key, source in sources.items():
        path = f"sources.{key}"
        object_at(source, path, ("id", "kind", "description", "as_of"), ("url", "reference"))
        enum_at(source["kind"], SOURCE_KINDS, path + ".kind")
        text_at(source["description"], path + ".description")
        date_at(source["as_of"], path + ".as_of")
        for field in ("url", "reference"):
            if field in source:
                text_at(source[field], path + "." + field)

    capabilities = indexed(packet["capabilities"], "capabilities")
    for key, item in capabilities.items():
        path = f"capabilities.{key}"
        object_at(item, path, ("id", "claim", "status", "evidence", "limit"))
        fields_text(item, ("claim", "limit"), path)
        status = enum_at(item["status"], {"reported", "observed", "hypothesis"}, path + ".status")
        evidence = refs_at(item["evidence"], sources, path + ".evidence", nonempty=status != "hypothesis")
        if status == "reported":
            demand(any(s["kind"] != "assumption" for s in evidence), path + ": assumption alone is not reported evidence")
        if status == "observed":
            demand(any(s["kind"] in OBSERVATION_KINDS for s in evidence), path + ": observed claim needs observational source")

    conditions = indexed(packet["conditions"], "conditions")
    for key, item in conditions.items():
        path = f"conditions.{key}"
        object_at(item, path, ("id", "claim", "status", "evidence"), ("question",))
        text_at(item["claim"], path + ".claim")
        status = enum_at(item["status"], CONDITION_STATES, path + ".status")
        evidence = refs_at(item["evidence"], sources, path + ".evidence", nonempty=status != "unknown")
        if status == "unknown":
            text_at(item.get("question"), path + ".question")
        else:
            demand(any(s["kind"] != "assumption" for s in evidence), path + ": resolved condition cannot rest on assumptions alone")
            if "question" in item:
                text_at(item["question"], path + ".question")

    routes = indexed(packet["routes"], "routes")
    for key, item in routes.items():
        path = f"routes.{key}"
        object_at(item, path, ("id", "title", "requires", "capabilities", "limit"))
        fields_text(item, ("title", "limit"), path)
        refs_at(item["capabilities"], capabilities, path + ".capabilities")
        seen_groups = set()
        for i, group in enumerate(array_at(item["requires"], path + ".requires", nonempty=True)):
            refs_at(group, conditions, f"{path}.requires[{i}]", nonempty=True)
            identity = frozenset(group)
            demand(identity not in seen_groups, f"{path}: duplicate condition group")
            seen_groups.add(identity)

    records = indexed(packet["records"], "records")
    for key, item in records.items():
        path = f"records.{key}"
        kind = enum_at(item.get("type"), {"scenario", "policy", "forecast"}, path + ".type")
        base = ("id", "type", "created_at", "statement")
        if kind != "forecast":
            object_at(item, path, base)
            date_at(item["created_at"], path + ".created_at")
            text_at(item["statement"], path + ".statement")
            continue
        object_at(item, path, base + ("target", "observable", "deadline", "confirm_if", "refute_if", "outcome"))
        fields_text(item, ("statement", "target", "observable", "confirm_if", "refute_if"), path)
        created = date_at(item["created_at"], path + ".created_at")
        deadline = date_at(item["deadline"], path + ".deadline")
        demand(deadline > created, path + ": deadline must follow creation date")
        outcome = item["outcome"]
        demand(isinstance(outcome, dict), path + ".outcome: expected object")
        status = enum_at(outcome.get("status"), OUTCOMES, path + ".outcome.status")
        if status == "pending":
            object_at(outcome, path + ".outcome", ("status",))
            continue
        object_at(outcome, path + ".outcome", ("status", "observed_at", "evidence", "reason"))
        observed = date_at(outcome["observed_at"], path + ".outcome.observed_at")
        demand(observed > created, path + ": resolution observation must follow creation date")
        text_at(outcome["reason"], path + ".outcome.reason")
        evidence = refs_at(outcome["evidence"], sources, path + ".outcome.evidence", nonempty=True)
        dates = [(s, date_at(s["as_of"], path + ".outcome.source.as_of")) for s in evidence]
        demand(all(d <= observed for _, d in dates), path + ": outcome cites a source dated after resolution")
        if status in {"confirmed", "refuted"}:
            demand(any(s["kind"] in {"external_observation", "measured_result"} and created < d <= observed
                       for s, d in dates), path + ": scored outcome requires later external or measured observation")

    action = object_at(packet["next_action"], "next_action", ("kind", "route", "reason"))
    enum_at(action["kind"], ACTION_KINDS, "next_action.kind")
    if action["route"] is not None:
        text_at(action["route"], "next_action.route")
        demand(action["route"] in routes, "next_action.route: unknown route")
    text_at(action["reason"], "next_action.reason")
    return packet


def evaluate_routes(packet, assumptions=None):
    """Evaluate a validated packet. Overrides are counterfactual, never evidence."""
    statuses = {item["id"]: item["status"] for item in packet["conditions"]}
    for key, state in (assumptions or {}).items():
        demand(key in statuses, f"assumption: unknown condition {key!r}")
        statuses[key] = enum_at(state, CONDITION_STATES, f"assumption.{key}")
    result = []
    for route in packet["routes"]:
        blocked, unresolved = [], []
        for group in route["requires"]:
            values = [statuses[key] for key in group]
            if "met" in values:
                continue
            if all(value == "unmet" for value in values):
                blocked.append(group)
            else:
                unresolved.append([key for key in group if statuses[key] == "unknown"])
        status = "BLOCKED" if blocked else "CONDITIONAL" if unresolved else "READY_FOR_REVIEW"
        result.append({"id": route["id"], "title": route["title"], "status": status,
                       "blocked_groups": blocked, "unresolved_groups": unresolved,
                       "questions_worth_considering": [] if blocked else sorted({key for group in unresolved for key in group}),
                       "limit": route["limit"]})
    return result


def report(packet, assumptions=None):
    validate(packet)
    baseline = evaluate_routes(packet)
    counts = Counter(record["type"] for record in packet["records"])
    outcomes = Counter(record["outcome"]["status"] for record in packet["records"] if record["type"] == "forecast")
    result = {"fictional": packet["fictional"], "mode": "supplied_conditions_not_verified_facts",
              "purpose": packet["purpose"], "routes": baseline,
              "record_counts": {kind: counts[kind] for kind in ("scenario", "policy", "forecast")},
              "declared_forecast_outcomes": {status: outcomes[status] for status in sorted(OUTCOMES)},
              "empirical_claim": "None; counts are supplied record labels, not validated prediction quality.",
              "next_action_as_supplied": packet["next_action"],
              "warning": "Ready for review is not eligibility, proof of skill, or authority to act."}
    if assumptions:
        changed = evaluate_routes(packet, assumptions)
        result["counterfactual"] = {"label": "Hypothetical overrides only; input unchanged; no new evidence",
                                    "assumptions": assumptions, "routes": changed,
                                    "status_changes": [{"id": a["id"], "from": a["status"], "to": b["status"]}
                                                       for a, b in zip(baseline, changed) if a["status"] != b["status"]]}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--assume", action="append", default=[], metavar="CONDITION=STATE",
                        help="hypothetical condition override; repeat for multiple overrides")
    args = parser.parse_args(argv)
    try:
        overrides = {}
        for arg in args.assume:
            demand(arg.count("=") == 1, "--assume requires CONDITION=STATE")
            key, state = arg.split("=", 1)
            demand(key not in overrides, f"duplicate assumption {key!r}")
            overrides[key] = state
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        print(json.dumps(report(packet, overrides), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
