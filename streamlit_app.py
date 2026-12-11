"""IEL Enterprise Command Center — public edition (one entry point for the public IEL products).

Run: streamlit run streamlit_app.py
Each visitor gets their own CommandCenter (Tempo ledger and trace) in st.session_state; nothing is shared or stored.

UX batch A (UX-013, UX-014; 2026-12-03): presentation only. A first-time "Start here" panel, the guided demo as the
opening tab, an outcome summary before the step detail, and friendly display labels. Raw identifiers, the trace and
its exports, the journey, Chord/Tempo computations and governance are unchanged; the friendly labels below are used
for display only and fall back to the raw value for anything not listed.

UX Sprint 4 (UX-044, UX-045, UX-046; 2026-12-03): presentation only. The app is framed as an optional guided business
example: a plain situation panel, human-friendly scenario names (country second), a plain-language outcome first
(what the system found, why it matters, what a person does next, built only from the existing step fields), function-
first product names, and the connection table as wrapping rows. Scenario keys, presets, numbers, review routing, the
Tempo ledger, the trace and its exports are unchanged.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cc.journey import INTEGRATION_LABELS, SCENARIOS, CommandCenter  # noqa: E402
from cc.public_portfolio import enterprise_overview, product_cards, supporting_links  # noqa: E402

# Display-only wording (UX-014). The trace and exports keep INTEGRATION_LABELS and the raw field values.
DISPLAY_INTEGRATION = {**INTEGRATION_LABELS,
                       "runtime_same_process": "Live calculation on synthetic data (same process)"}
TASK_LABELS = {
    "review:sales": "Review the quote",
    "review:finance": "Review the margin exception",
    "hold_customer_communication": "Hold customer communication until review",
    "remediate_partner_eligibility": "Find or verify an eligible partner",
    "confirm_feasibility_after_remediation": "Confirm feasibility once a partner is found",
}
TASK_STATUS = {"open": "Open", "waiting": "Waiting on an earlier task", "done": "Done"}
BLOCK_REASONS = {"no_eligible_partner": "No eligible partner"}
GUIDED_TAB = "Guided business example"
# UX-044: display names only; the scenario keys, presets and SCENARIOS labels (used in the trace) are unchanged.
SCENARIO_NAMES = {"sweden": "Standard request — Sweden", "austria": "Profitability concern — Austria",
                  "finland": "No suitable partner — Finland"}
# Brief section C: the visitor-facing function first, the existing brand second.
FUNCTION_NAMES = {"Overture": "Market Expansion", "Chord": "Commercial Decision Support", "Tempo": "Workflow & Follow-up",
                  "Harmony": "Organizational Design", "Echo": "Company Knowledge", "Soundcheck": "AI Reliability & Testing"}
LAB_OVERVIEW = "https://scottdavis.de/enterprise-lab/"


def scenario_name(key: str) -> str:
    return SCENARIO_NAMES.get(key, SCENARIOS[key]["label"])


def product_name(brand: str) -> str:
    return f"{FUNCTION_NAMES[brand]} ({brand})" if brand in FUNCTION_NAMES else brand

st.set_page_config(page_title="Guided Business Example · The Intelligent Enterprise Lab", page_icon="🎼", layout="wide")
st.markdown("""<style>
[data-testid="stCaptionContainer"]{color:#5C6A6A;opacity:1}  /* captions at 5:1 contrast (WCAG AA) */
.iel-head{background:#142d30;color:#f5f1e8;padding:22px 26px;border-radius:6px;margin-bottom:14px}
.iel-head b{color:#d8b77a}.iel-head small{color:#c9d8d4}
.iel-nav{display:inline-block;margin-top:8px;font-size:.85rem}.iel-nav a{color:#f5f1e8;text-underline-offset:3px}
.iel-nav a:hover{color:#d8b77a}.iel-nav a:focus-visible{outline:3px solid #b38438;outline-offset:3px}
.badge{display:inline-block;padding:2px 8px;border-radius:3px;font-size:.75rem;font-weight:700;margin-right:6px}
.runtime_same_process{background:#dcebe5;color:#1f5e4b}.fixed_snapshot_lookup{background:#e3e9f5;color:#2c4a7a}
.verified_evidence_read{background:#e6efe9;color:#315d58}.curated_association{background:#f3ead6;color:#6b4a14}
.separate_track{background:#ece7f3;color:#57407a}.unavailable{background:#f4dcd9;color:#9e332b}
.iel-start{border:1px solid #d9dfd6;border-left:4px solid #315d58;background:#fcfaf5;padding:16px 20px;border-radius:6px;margin-bottom:10px}
.iel-start h3{margin:0 0 6px;font-size:1.15rem;color:#142d30}.iel-start p{margin:4px 0;color:#26393b}
.iel-start ol{margin:8px 0 4px 1.2em;padding:0}.iel-start li{margin:2px 0}
.iel-start .meta{font-size:.85rem;color:#526663}
.iel-start dl{margin:8px 0 4px}.iel-start dt{font-weight:700;color:#142d30;margin-top:8px}.iel-start dd{margin:2px 0 0}
.iel-conn{border:1px solid #d9dfd6;border-radius:6px;padding:10px 14px;margin:0 0 8px;background:#fcfaf5}
.iel-conn b{color:#142d30}.iel-conn p{margin:4px 0 0;overflow-wrap:anywhere}
</style>""", unsafe_allow_html=True)

if "cc" not in st.session_state:          # per visitor: never shared between sessions
    st.session_state.cc = CommandCenter()
cc: CommandCenter = st.session_state.cc
links = supporting_links()


def badge(integration: str, status: str = "ok") -> str:
    cls = integration if status == "ok" else "unavailable"
    text = DISPLAY_INTEGRATION[integration] + ("" if status == "ok" else " · UNAVAILABLE")
    return f'<span class="badge {cls}">{text}</span>'


def task_label(action: str) -> str:
    return TASK_LABELS.get(action, action)


def chord_status_label(d: dict) -> str:
    if d["status"] == "blocked":
        reasons = ", ".join(BLOCK_REASONS.get(r, r) for r in d["block_reasons"]) or "blocked"
        return f"Blocked: {reasons.lower()}; remediation needed, no quote"
    return f"Awaiting {d['required_review']}" if d["required_review"] else "Pending human review"


def plain_outcome(d: dict, open_tasks: list) -> tuple[str, str, str]:
    """UX-044: what the system found, why it matters, what a person does next. Built only from the existing step
    fields (status, partner, margin, review route, open simulated tasks); no new figures, advice or approvals."""
    margin = f"{d['margin_pct_display']}%" if d["margin_pct_display"] else None
    if d["status"] == "blocked":
        reasons = ", ".join(BLOCK_REASONS.get(r, r) for r in d["block_reasons"]).lower() or "a blocking issue"
        found = f"No quote was produced: {reasons}."
        why = ("Quoting without a suitable partner would promise a service nobody is set up to deliver. "
               "An unsuitable partner means: do not quote yet.")
    else:
        found = (f"A suitable partner ({d['selected_partner']}) and a margin of {margin or 'n/a'}. Company policy routes "
                 f"this quote to {d['required_review'] or 'a human reviewer'}.")
        why = ("The margin is lower than a standard quote allows, so Finance looks at it before anything is offered."
               if d["required_review"] == "Finance review" else
               "Policy routes this quote to Sales review before anything is offered; this does not establish that the margin meets the target."
               if d["required_review"] == "Sales review" else
               "A person has to review the quote before anything is offered.")
    nxt = ("; ".join(f"{t['owner']}: {task_label(t['action']).lower()}" for t in open_tasks)
           if open_tasks else "A person reviews the decision record.")
    return found, why, nxt + ". These tasks are simulated; nothing is sent or approved."


def show_outcome(steps) -> None:
    """Business summary of a journey, built only from the step data (UX-014; plain-language blocks UX-044)."""
    ch = next((s for s in steps if s.product == "Chord" and s.status == "ok"), None)
    te = next((s for s in steps if s.product == "Tempo" and s.status == "ok"), None)
    if not ch:
        st.error("Chord was not available, so there is no commercial outcome to summarise.")
        return
    d = ch.data
    if not te or te.data.get("intake") != "accepted":
        st.warning("The commercial calculation is available, but the workflow was unavailable or refused. "
                   "No next owner has been established by Tempo.")
    found, why, nxt = plain_outcome(d, [t for t in te.data["tasks"] if t["status"] == "open"] if te and te.data.get("intake") == "accepted" else [])
    if not te or te.data.get("intake") != "accepted":
        nxt = "Inspect the workflow issue before assigning any action. Nothing is sent or approved."
    cols = st.columns(3)
    for col, (head, body) in zip(cols, (("What the system found", found), ("Why it matters", why),
                                        ("What a person does next", nxt))):
        with col.container(border=True):
            st.markdown(f"**{head}**  \n{body}")
    with st.container(border=True):
        st.markdown("##### The figures behind it")
        c = st.columns(5)
        c[0].metric("Partner", d["selected_partner"] or "None eligible")
        c[1].metric("Margin", f"{d['margin_pct_display']}%" if d["margin_pct_display"] else "n/a")
        c[2].metric("Review owner", d["required_review"] or "None yet")
        c[3].metric("Status", "Blocked" if d["status"] == "blocked" else "Awaiting review")
        c[4].metric("Simulated tasks", len(te.data["tasks"]) if te else "n/a")
        st.markdown(f"**{chord_status_label(d)}.** Nothing has been approved; a person makes the decision.")
        if te:
            open_tasks = [t for t in te.data["tasks"] if t["status"] == "open"]
            if open_tasks:
                st.markdown("**Next steps (simulated tasks):**\n" + "\n".join(
                    f"- **{t['owner']}:** {task_label(t['action'])}" for t in open_tasks))
            if te.data["duplicate"]:
                st.success("Repeat submission recognised: Tempo returned the existing tasks and created none.")
        st.caption("Live calculation on synthetic data: Chord's engine ran in this session on the fictional company's "
                   "data. No real enterprise data, customer or approval is involved; tasks are simulated.")


def show_step(i: int, s) -> None:
    with st.container(border=True):
        st.markdown(f"**{i}. {product_name(s.product)} — {s.title}**  " + badge(s.integration, s.status), unsafe_allow_html=True)
        if s.note:
            st.caption(s.note)
        d = s.data
        if s.status != "ok":
            st.error("Not available; nothing is simulated in its place.")
        elif s.product == "Chord":
            status = "Blocked — no quote" if d["status"] == "blocked" else "Pending human review"
            st.markdown(f"#### {status} · {d['required_review'] or 'remediation required'}")
            st.markdown(f"Partner **{d['selected_partner'] or '—'}** · margin **"
                        f"{(d['margin_pct_display'] + '%') if d['margin_pct_display'] else 'n/a'}**")
            with st.expander("Technical detail: record identifiers"):
                st.caption(f"Approval status: `{d['approval_status']}` · block reasons: {d['block_reasons'] or 'none'} · "
                           f"record sha256 {d['record_sha256'][:16]} · policy {d['context']['policy_version']}")
        elif s.product == "Tempo":
            st.markdown(("**Repeat submission: existing tasks returned, none created**" if d["duplicate"]
                         else "**New simulated tasks created**")
                        + f" · intake {d['intake']} · Chord's record unchanged: **{d['source_record_unchanged']}**")
            st.dataframe(pd.DataFrame([{"owner": t["owner"], "task": task_label(t["action"]),
                                        "status": TASK_STATUS.get(t["status"], t["status"])} for t in d["tasks"]]),
                         hide_index=True, use_container_width=True)
            with st.expander("Technical detail: decision key and raw task fields"):
                st.caption(f"Decision `{d['decision_key']}`")
                st.dataframe(pd.DataFrame(d["tasks"]), hide_index=True, use_container_width=True)
        elif s.product == "Harmony":
            st.markdown(f"Proposed accountable owner: **{d['accountable']}** — {d['note']}  \n"
                        f"Scenario on the Harmony page: *{d['scenario']}* ([open]({d['page']}))")
        elif s.product == "Echo":
            st.caption(f"Query `{d['query']}` · {d['snapshot_date']} · integrity problems: "
                       f"{d['integrity_problems'] or 'none'}" + (f" · not found: {d['missing_terms']}" if d["missing_terms"] else ""))
            for h in d["hits"]:
                st.text(f"[{h['authority']}] {h['title']} — {h['section']}\n{h['excerpt']}")
                st.caption(f"{h['source_path']} · corpus id {h['source_commit']} · sha256 {h['sha256']}")
        elif s.product == "Soundcheck":
            c = st.columns(4)
            c[0].metric("Responses passing checks", d["responses_checks_passed"])
            c[1].metric("Structured claims", d["claims_validated"])
            c[2].metric("Negotiations ≥ 32%", d["negotiations_meeting_32"])
            c[3].metric("Critical rejections", d["critical_rejections"])
            if d.get("this_scenario"):
                st.dataframe(pd.DataFrame(d["this_scenario"]), hide_index=True, use_container_width=True)
            if d.get("negotiations"):
                st.dataframe(pd.DataFrame(d["negotiations"]), hide_index=True, use_container_width=True)


st.markdown('<div class="iel-head"><b>IEL.</b> &nbsp; THE INTELLIGENT ENTERPRISE LAB · GUIDED BUSINESS EXAMPLE<br>'
            '<small>Enterprise Command Center. One fictional company, Common Chord Global. Synthetic data. '
            'People decide.</small><br><span class="iel-nav">'
            '<a href="https://scottdavis.de/iel-portfolio/" target="_top">← Back to Lab portfolio</a> · '
            f'<a href="{LAB_OVERVIEW}" target="_top">Lab overview</a> · '
            '<a href="https://scottdavis.de/" target="_top">Scott Davis</a></span></div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="iel-start"><h3>Executive workspace: from customer request to accountable action</h3>'
    '<p>Imagine you lead commercial operations at Common Chord Global. Three fictional customer requests '
    'need different decisions. Find which needs attention, who owns the next action and what evidence supports it.</p>'
    '<ol><li>Run one request or build a three-request comparison.</li>'
    '<li>Review the decision queue and choose a request to investigate.</li>'
    '<li>Inspect the calculation, simulated tasks, policy sources and recorded AI testing evidence.</li></ol>'
    '<p class="meta">Synthetic scenarios, not a live company dashboard. Chord calculates and passes its record '
    'to Tempo in this process. Other tools supply a proposed ownership mapping, fixed knowledge or historical '
    'evidence. Nothing is approved or sent.</p></div>', unsafe_allow_html=True)

t_demo, t_ent, t_prod, t_strat, t_impact, t_assure, t_trace = st.tabs(
    [GUIDED_TAB, "Company & connections", "The tools", "Market research", "Business impact", "Testing evidence",
     "Trace & export"], default=GUIDED_TAB)

with t_ent:
    o = enterprise_overview()
    st.markdown("#### Common Chord Global (fictional)")
    for line in o["lines"]:
        st.markdown(f"- {line}")
    st.caption(o["note"] + (f" Source: `{o['source']['source_path']}` · {o['source']['source_branch']} "
                            f"(via Echo public edition, sha256 {o['source']['sha256'][:16]})" if o["source"] else ""))
    st.markdown("#### How the tools connect")
    for row in [
        {"link": "Chord → Tempo", "type": DISPLAY_INTEGRATION["runtime_same_process"],
         "what happens": "Chord's decision record (exact live Chord code, synthetic data) is passed in-process into Tempo's intake and ledger"},
        {"link": "Chord/Tempo → Harmony", "type": DISPLAY_INTEGRATION["curated_association"],
         "what happens": "Hand-maintained mapping to the proposed ownership scenario"},
        {"link": "Journey → Echo", "type": DISPLAY_INTEGRATION["fixed_snapshot_lookup"],
         "what happens": "Echo searches the approved public corpus ccg-public-corpus/0.2; no live sync"},
        {"link": "Journey → Soundcheck", "type": DISPLAY_INTEGRATION["verified_evidence_read"],
         "what happens": "Read-only metrics from the hash-verified public evidence file (historical results)"},
        {"link": "Overture", "type": DISPLAY_INTEGRATION["separate_track"],
         "what happens": "Strategic research on markets outside the current footprint; not fed into Chord"},
    ]:
        st.markdown(f'<div class="iel-conn"><b>{row["link"]}</b> · <span>{row["type"]}</span>'
                    f'<p>{row["what happens"]}</p></div>', unsafe_allow_html=True)

with t_prod:
    cards = product_cards()
    for row in (cards[:3], cards[3:]):
        cols = st.columns(3)
        for col, c in zip(cols, row):
            with col.container(border=True):
                st.markdown(f"### {FUNCTION_NAMES.get(c['name'], c['name'])}")
                st.caption(c["name"])
                st.markdown(f"**{c['tagline']}**  \n{c['status']}")
                st.caption(f"Evidence: {c['evidence']}")
                if c["url"]:
                    st.markdown(f"[Open {FUNCTION_NAMES.get(c['name'], c['name'])} ↗]({c['url']})")
    st.markdown("**More tools:** "
                + " · ".join(f"[{n} ↗]({links[k]})" for k, n in (("impact", "Business Impact Simulator"),
                                                                ("retrieval", "Knowledge Retrieval Lab"), ("skills", "AI Skills Library"))
                             if k in links))

def decision_queue(results: dict) -> list[dict]:
    """Presentation only: one latest result per scenario, never an aggregate margin or a real pipeline."""
    rows = []
    for key, steps in results.items():
        ch = next((x for x in steps if x.product == "Chord" and x.status == "ok"), None)
        te = next((x for x in steps if x.product == "Tempo" and x.status == "ok"), None)
        d = ch.data if ch else {}
        tasks = te.data["tasks"] if te and te.data.get("intake") == "accepted" else []
        if not ch or not te or te.data.get("intake") != "accepted":
            priority, attention = 0, "Check unavailable or refused workflow"
        elif d["status"] == "blocked":
            priority, attention = 1, "Resolve delivery obstacle"
        elif d["required_review"] != "Sales review":
            priority, attention = 2, "Review commercial exception"
        else:
            priority, attention = 3, "Routine review"
        next_tasks = [t for t in tasks if t["status"] == "open" and
                      t["action"] != "hold_customer_communication"]
        rows.append({"key": key, "priority": priority, "Request": scenario_name(key),
                     "Attention": attention, "Margin": f"{d['margin_pct_display']}%" if d.get("margin_pct_display") else "—",
                     "Next owner": ", ".join(dict.fromkeys(t["owner"] for t in next_tasks)) or "Not established",
                     "Next action": "; ".join(task_label(t["action"]) for t in next_tasks) or "Inspect record",
                     "Tasks": len(tasks)})
    return sorted(rows, key=lambda row: row["priority"])


with t_demo:
    st.subheader("1. Build your decision queue")
    st.caption("Run the scenarios to populate this session's queue. No live company records are used.")
    key = st.radio("Customer request", list(SCENARIOS), format_func=scenario_name, horizontal=True)
    results = st.session_state.setdefault("executive_results", {})
    c1, c2, c3 = st.columns(3)
    if c1.button("▶ Run journey", type="primary"):
        results[key] = cc.run_commercial(key)
        st.session_state.last = (key, results[key])
        st.session_state.pop("executive_detail", None)
    if c2.button("Compare all three requests"):
        for k in SCENARIOS:
            results[k] = cc.run_commercial(k)
        st.session_state.last = (key, results[key])
        st.session_state.pop("executive_detail", None)
    if c3.button("↺ Reset demo"):
        cc.reset()
        for state_key in ("last", "executive_results", "executive_detail", "strat"):
            st.session_state.pop(state_key, None)
        st.rerun()
    if not results:
        st.info("Start with one request, or compare all three to see how competing operational priorities differ.")
    else:
        rows = decision_queue(results)
        st.subheader("2. What needs your attention?")
        c = st.columns(3)
        c[0].metric("Requests evaluated", len(rows))
        c[1].metric("Delivery obstacles", sum(row["priority"] == 1 for row in rows))
        c[2].metric("Commercial exceptions", sum(row["priority"] == 2 for row in rows))
        if any(row["priority"] == 0 for row in rows):
            st.warning("One or more workflows were unavailable or refused. Do not treat these as completed.")
        st.caption("Display order: unavailable workflows, blocked delivery, commercial exceptions, routine review. "
                   "This is a demo triage convention, not a company policy or an AI recommendation.")
        for row in rows:
            with st.container(border=True):
                st.markdown(f"**{row['Request']} · {row['Attention']}**")
                st.write(f"Margin: {row['Margin']} · Next owner: {row['Next owner']}")
                st.write(f"Next action: {row['Next action']}")
                st.caption(f"{row['Tasks']} simulated tasks; no customer commitment.")
        st.subheader("3. Investigate a request")
        options = [row["key"] for row in rows]
        preferred = st.session_state.get("last", (options[0], None))[0]
        detail = st.selectbox("Request to inspect", options, index=options.index(preferred) if preferred in options else 0,
                              format_func=scenario_name, key="executive_detail")
        steps = results[detail]
        st.markdown(f"#### Result for {scenario_name(detail)}")
        show_outcome(steps)
        st.markdown("##### What each tool contributed")
        contribution = st.selectbox("Inspect a contribution", [-1] + list(range(len(steps))),
                                    format_func=lambda i: "Choose a tool…" if i == -1 else
                                    f"{product_name(steps[i].product)} — {steps[i].title}",
                                    key=f"contribution-{detail}")
        if contribution >= 0:
            show_step(contribution + 1, steps[contribution])
        st.info("Human authority: no step approves the quote. Follow-up tasks are simulated. "
                "The detailed evidence and trace remain available in the other tabs.")
    st.caption(f"Journeys run in your session: {cc.trace.journeys or 'none'} · Tempo tasks in your ledger: "
               f"{len(cc.ledger.tasks) if cc.ledger else 'Tempo unavailable'}")


with t_strat:
    if st.button("Load strategic expansion track"):
        st.session_state.strat = cc.run_strategic()
    s = st.session_state.get("strat")
    if s:
        st.markdown(badge(s.integration, s.status), unsafe_allow_html=True)
        st.caption(s.note)
        if s.status == "ok":
            st.dataframe(pd.DataFrame(s.data["markets"]), hide_index=True, use_container_width=True)
            st.caption(f"Research as of {s.data['research_as_of']} · dataset {s.data['dataset_sha256']} · "
                       f"{s.data['dataset_verification']}")
            v = s.data.get("deterministic_scoring")
            if v:
                st.markdown(f"**Deterministic scoring:** [{v['label']} ↗]({v['url']})")

with t_impact:
    st.warning("Hypothetical business case only. Synthetic company baseline and analyst assumptions; "
               "no measured ROI, forecast or financial advice.")
    if "impact" in links:
        st.markdown(f"The business-impact simulator is published separately: [Open the simulator ↗]({links['impact']}). "
                    "It runs entirely in your browser and keeps all seven hypothetical-outcome disclosures.")

with t_assure:
    a = cc.assurance_overview()
    st.markdown(badge(a.integration, a.status), unsafe_allow_html=True)
    show_step(1, a)
    st.warning("Known limitations: structured validation is not semantic verification · 9 responses only (one per "
               "provider per scenario) · Austria replacement runs · the qualitative evaluator is also an evaluated "
               "provider · historical results on private evaluation assets, not public-corpus results.")
    if "soundcheck" in (lk := {c["id"]: c["url"] for c in product_cards()}):
        st.markdown(f"[Open the Soundcheck evidence dashboard ↗]({lk['soundcheck']})")

with t_trace:
    st.markdown(f"Steps recorded in your session: **{len(cc.trace.steps)}** · journeys: {cc.trace.journeys or 'none'}")
    c1, c2, c3 = st.columns(3)
    c1.download_button("Download trace (JSON)", cc.trace.export_json(), file_name="iel_demo_trace.json",
                       mime="application/json")
    c2.download_button("Download trace (Markdown)", cc.trace.export_markdown(), file_name="iel_demo_trace.md",
                       mime="text/markdown")
    if c3.button("↺ Reset trace and ledger"):
        cc.reset()
        st.session_state.pop("last", None)
        st.session_state.pop("strat", None)
        st.session_state.pop("executive_results", None)
        st.session_state.pop("executive_detail", None)
        st.rerun()
    with st.expander("Preview JSON"):
        st.code(cc.trace.export_json()[:8000], language="json")
