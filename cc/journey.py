"""Guided enterprise journeys and the exportable demonstration trace.

Every step declares its integration type so the demo never overstates what is connected:
- runtime_same_process   : real data passed in this process (Chord record -> Tempo intake/ledger)
- fixed_snapshot_lookup  : Echo retrieval over the approved public corpus (version shown; no live sync)
- verified_evidence_read : Soundcheck metrics from the hash-verified public evidence file
- curated_association    : hand-maintained link (Harmony proposed ownership)
- separate_track         : not connected at runtime (Overture strategic research)
No step approves anything; commercial calculation and approval routing come only from Chord.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, dataclass, field

from .public_products import OVERTURE_URL, Unavailable, echo_catalogue, overture_dataset, soundcheck, tempo

SCENARIOS = {
    "sweden": {"label": "Sweden · standard quote", "expect": "Sales review"},
    "austria": {"label": "Austria · Finance exception", "expect": "Finance review"},
    "finland": {"label": "Finland · blocked (no eligible partner)", "expect": "blocked"},
}
INTEGRATION_LABELS = {
    "runtime_same_process": "Runtime integration (same process, real data)",
    "fixed_snapshot_lookup": "Fixed-snapshot retrieval (no live sync)",
    "verified_evidence_read": "Verified evidence (read-only)",
    "curated_association": "Curated association (not a runtime link)",
    "separate_track": "Separate track (no runtime integration)",
}
# Curated: Chord outcome -> Harmony proposed scenario (public Harmony page). Not a runtime link.
HARMONY = {
    "sweden": {"scenario": "Standard quote · Sweden", "accountable": "Sales", "page": "https://rscottopdavis.github.io/iel-portfolio/harmony/index.html#scenarios",
               "note": "Sales review decides; no Finance handoff."},
    "austria": {"scenario": "Margin exception · Austria", "accountable": "Finance", "page": "https://rscottopdavis.github.io/iel-portfolio/harmony/index.html#scenarios",
                "note": "Finance decides the exception; recurring patterns go to the weekly exception clinic (proposal)."},
    "finland": {"scenario": "No eligible partner · Finland", "accountable": "Partner Management",
                "page": "https://rscottopdavis.github.io/iel-portfolio/harmony/index.html#scenarios",
                "note": "Partner Management owns remediation; no quote review until Chord re-evaluates (proposal)."},
}
ECHO_QUERY = {"sweden": "Sales review margin", "austria": "Finance review", "finland": "Partner Management verification rates"}


@dataclass
class Step:
    product: str
    integration: str
    title: str
    status: str                      # "ok" | "unavailable"
    data: dict = field(default_factory=dict)
    note: str = ""


@dataclass
class Trace:
    steps: list[Step] = field(default_factory=list)
    journeys: list[str] = field(default_factory=list)

    def add(self, s: Step) -> Step:
        self.steps.append(s)
        return s

    def export(self) -> dict:
        return {"export": "iel.command_center_trace/0.1", "synthetic": True,
                "notice": "Synthetic Common Chord Global data. Tempo tasks and timestamps are simulated. No approvals, "
                          "external messages or system updates were made. Integration types are stated per step.",
                "integration_types": INTEGRATION_LABELS, "journeys": self.journeys,
                "steps": [asdict(s) for s in self.steps]}

    def export_json(self) -> str:
        return json.dumps(self.export(), indent=2, ensure_ascii=False)

    def export_markdown(self) -> str:
        L = ["# IEL command center — demonstration trace", "", self.export()["notice"], ""]
        for i, s in enumerate(self.steps, 1):
            L += [f"## {i}. {s.product} — {s.title}", f"*{INTEGRATION_LABELS[s.integration]}* · status: {s.status}", ""]
            if s.note:
                L += [s.note, ""]
            L += ["```json", json.dumps(s.data, indent=2, ensure_ascii=False), "```", ""]
        return "\n".join(L)


class CommandCenter:
    """Holds one Tempo ledger and one trace for a demo session; reset() starts clean."""

    def __init__(self, echo_dir=None, soundcheck_dir=None):
        self.echo_dir, self.soundcheck_dir = echo_dir, soundcheck_dir
        self.reset()

    def reset(self) -> None:
        self.trace = Trace()
        self.ledger = None
        try:
            t, bridge = tempo()
            self.ledger = t.Ledger(bridge.current_context())
        except Unavailable:
            self.ledger = None

    # ------------------------------------------------------------------ commercial journey
    def run_commercial(self, key: str) -> list[Step]:
        if key not in SCENARIOS:
            raise ValueError(f"Unsupported scenario {key!r}; supported: {sorted(SCENARIOS)}")
        self.trace.journeys.append(key)
        steps = []
        # 1-2. Chord record -> Tempo intake (actual runtime handoff)
        try:
            t, bridge = tempo()
            record = bridge.scenario_record(key)                       # Chord's own export path
            before = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
            snapshot = copy.deepcopy(record)
            sel, appr = record.get("selected_scenario") or {}, record.get("required_approval") or {}
            steps.append(self.trace.add(Step("Chord", "runtime_same_process", "Decision record generated", "ok", {
                "schema": record["schema_version"], "status": record["status"],
                "selected_partner": sel.get("partner_id"), "required_review": appr.get("label"),
                "approval_status": appr.get("status"), "margin_pct_display": (sel.get("financials") or {}).get("margin_pct_display"),
                "block_reasons": record["block_reasons"], "record_sha256": before,
                "context": {"as_of": record["as_of"], "policy_version": record["policy_version"],
                            "data_snapshot": record["data_snapshot"]["snapshot_id"]}},
                "Generated by Chord's existing export code (evaluate → explain → build_decision_record) for the demo "
                "preset. Chord computes economics and the review route; nothing is approved.")))
            if self.ledger is None:
                raise Unavailable("Tempo ledger unavailable")
            res = self.ledger.submit(record, f"command-center:{key}")
            unchanged = record == snapshot
            steps.append(self.trace.add(Step("Tempo", "runtime_same_process",
                                             "Record routed into the workflow ledger", "ok", {
                "intake": res.outcome, "duplicate": res.duplicate, "decision_key": res.decision_key,
                "tasks": [{"task_id": x.task_id, "owner": x.owner, "action": x.action, "status": x.status} for x in res.tasks],
                "source_record_unchanged": unchanged,
                "record_sha256_after": hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()},
                "The same in-memory record object was submitted to Tempo's existing intake and ledger. Tasks are "
                "simulated; the customer-commitment hold stays open until a human records the review in Chord.")))
        except Unavailable as exc:
            steps.append(self.trace.add(Step("Chord → Tempo", "runtime_same_process", "Handoff", "unavailable", {},
                                             str(exc))))
        # 3. Harmony (curated)
        h = HARMONY[key]
        steps.append(self.trace.add(Step("Harmony", "curated_association", "Proposed accountability", "ok", h,
                                         "Curated mapping to the Harmony blueprint page; a proposal, not an "
                                         "implemented organisation or a runtime link.")))
        # 4. Echo (fixed snapshot)
        try:
            echo, cat = echo_catalogue(self.echo_dir)
            r = echo.search(cat, ECHO_QUERY[key], limit=3)
            bad = cat.integrity_findings()
            steps.append(self.trace.add(Step("Echo", "fixed_snapshot_lookup", "Cited knowledge", "ok", {
                "query": ECHO_QUERY[key], "snapshot_date": cat.snapshot_date, "integrity_problems": bad,
                "missing_terms": r.missing,
                "hits": [{"title": x.title, "section": x.heading, "authority": x.authority_class,
                          "excerpt": x.excerpts[0] if x.excerpts else "", "source_path": x.citation["source_path"],
                          "source_commit": x.citation["source_commit"][:12], "sha256": x.citation["sha256"][:16]}
                         for x in r.hits]}, r.note)))
        except Unavailable as exc:
            steps.append(self.trace.add(Step("Echo", "fixed_snapshot_lookup", "Cited knowledge", "unavailable", {}, str(exc))))
        # 5. Soundcheck (verified evidence)
        steps.append(self.trace.add(self._soundcheck_step(scenario=key)))
        return steps

    def _soundcheck_step(self, scenario=None) -> Step:
        try:
            M, ev = soundcheck(self.soundcheck_dir)
            e = M.executive(ev)
            data = {"responses_checks_passed": f"{e['responses_checks_passed']}/{e['responses_total']}",
                    "claims_validated": f"{e['claims_validated']}/{e['claims_checked']}",
                    "negotiations_meeting_32": f"{e['negotiations_meeting_32']}/{e['negotiations_recalculated']}",
                    "critical_rejections": e["critical_rejections"]}
            if scenario:
                data["this_scenario"] = [{k: r[k] for k in ("provider", "status", "claims_checked", "run_type")}
                                         for r in M.comparison(ev, {scenario})]
                data["negotiations"] = [{k: n[k] for k in ("provider", "price_eur_h", "margin_6dp", "meets_32",
                                                           "rationale_contradicted")} for n in M.negotiations(ev, {scenario})]
            return Step("Soundcheck", "verified_evidence_read", "Assurance evidence", "ok", data,
                        "Structured validation is not semantic verification; one response per provider per scenario; "
                        "Austria responses are replacement runs; the qualitative evaluator is also an evaluated provider.")
        except Exception as exc:  # noqa: BLE001 - includes EvidenceError: fail closed, show unavailable
            return Step("Soundcheck", "verified_evidence_read", "Assurance evidence", "unavailable", {},
                        f"Evidence withheld: {exc}")

    # ------------------------------------------------------------------ strategic track
    def run_strategic(self) -> Step:
        self.trace.journeys.append("overture")
        try:
            d, verification = overture_dataset()
            markets = [{"country": m["country_name"], "code": m["country_code"],
                        "ai_reported_score_1_to_5": m["weighted_total_score"],
                        "entry_hypothesis": m["recommended_entry_hypothesis"]} for m in d["markets"]]
            return self.trace.add(Step("Overture", "separate_track", "Strategic expansion research", "ok", {
                "research_as_of": d["research_as_of"], "dataset_sha256": "4c87f012…a48459",
                "dataset_verification": verification,
                "markets": markets, "deterministic_scoring": {"label": "Open Overture for the deterministic scoring", "url": OVERTURE_URL}},
                "Five candidate markets outside CCG's current footprint. Scores shown here are the AI-reported values "
                "in the raw research, not Overture's deterministic scoring (open Overture for that). Provisional "
                "research; no investment approval; nothing is passed into Chord, which has no partners in these markets."))
        except Unavailable as exc:
            return self.trace.add(Step("Overture", "separate_track", "Strategic expansion research", "unavailable", {},
                                       str(exc)))

    def assurance_overview(self) -> Step:
        return self._soundcheck_step()
