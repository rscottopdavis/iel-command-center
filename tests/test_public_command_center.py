"""Public Command Center acceptance tests. Run from the package root: python -m pytest tests -q"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest

from cc.journey import INTEGRATION_LABELS, CommandCenter
from cc.public_portfolio import enterprise_overview, product_cards, supporting_links

PKG = Path(__file__).resolve().parents[1]


def by_product(steps):
    return {s.product: s for s in steps}


# --------------------------------------------------------------------------- live Chord bytes and Chord -> Tempo
def test_vendored_chord_is_the_exact_live_bytes():
    lock = json.loads((PKG / "live_chord_lock.json").read_text(encoding="utf-8"))
    assert lock["revision"] == "4bde5b4" and len(lock["files"]) == 25
    for rel, h in lock["files"].items():
        assert hashlib.sha256((PKG / rel).read_bytes()).hexdigest() == h, rel


@pytest.mark.parametrize("key, review, partner, margin", [("sweden", "Sales review", "P030", "32.0000"),
                                                          ("austria", "Finance review", "P006", "19.0909")])
def test_quote_routes_preserved(key, review, partner, margin):
    s = by_product(CommandCenter().run_commercial(key))
    c, t = s["Chord"].data, s["Tempo"].data
    assert c["required_review"] == review and c["selected_partner"] == partner and c["margin_pct_display"] == margin
    assert c["approval_status"] == "pending_human_review"
    assert c["context"]["policy_version"].endswith("94c7cac8ee41")
    assert t["intake"] == "accepted" and t["source_record_unchanged"] is True
    assert c["record_sha256"] == t["record_sha256_after"]


def test_finland_blocked_with_remediation_and_no_review_task():
    s = by_product(CommandCenter().run_commercial("finland"))
    assert s["Chord"].data["status"] == "blocked"
    owners = {x["owner"] for x in s["Tempo"].data["tasks"]}
    assert "Partner Management" in owners
    assert not any("review" in x["action"].lower() and x["owner"] in ("Sales", "Finance", "Executive")
                   for x in s["Tempo"].data["tasks"])


def test_duplicate_run_creates_no_tasks_and_approval_is_refused():
    from tempo import TransitionRefused
    cc = CommandCenter()
    first = by_product(cc.run_commercial("austria"))["Tempo"].data
    n = len(cc.ledger.tasks)
    again = by_product(cc.run_commercial("austria"))["Tempo"].data
    assert again["duplicate"] is True and len(cc.ledger.tasks) == n
    with pytest.raises(TransitionRefused):
        cc.ledger.transition(first["tasks"][0]["task_id"], "approved")


def test_three_journeys_share_one_ledger_per_visitor():
    cc = CommandCenter()
    for k in ("sweden", "austria", "finland"):
        cc.run_commercial(k)
    assert len(cc.trace.journeys) == 3 and len(cc.ledger.tasks) == 7


def test_unsupported_scenario_rejected():
    with pytest.raises(ValueError):
        CommandCenter().run_commercial("norway")


# --------------------------------------------------------------------------- public Echo, Soundcheck, Overture
def test_echo_cites_only_the_public_corpus():
    corpus = json.loads((PKG / "echo_public" / "knowledge" / "corpus_manifest.json").read_text(encoding="utf-8"))
    paths = {d["corpus_path"] for d in corpus["documents"]}
    for key in ("sweden", "austria", "finland"):
        e = by_product(CommandCenter().run_commercial(key))["Echo"]
        assert e.status == "ok" and e.data["hits"], key
        assert e.data["snapshot_date"].startswith("ccg-public-corpus/0.2")
        assert all(h["source_path"] in paths for h in e.data["hits"])
        assert e.data["integrity_problems"] == []


def test_soundcheck_uses_public_evidence_and_fails_closed(tmp_path):
    s = CommandCenter().assurance_overview()
    assert s.status == "ok"
    assert (s.data["responses_checks_passed"], s.data["claims_validated"], s.data["negotiations_meeting_32"]) == \
        ("9/9", "123/123", "5/8")
    bad = tmp_path / "evidence"
    shutil.copytree(PKG / "soundcheck_public" / "evidence", bad)
    f = bad / "public_evidence.json"
    f.write_bytes(f.read_bytes().replace(b'"responses_checks_passed": 9', b'"responses_checks_passed": 8'))
    assert CommandCenter(soundcheck_dir=bad).assurance_overview().status == "unavailable"


def test_overture_is_a_separate_verified_track_with_public_scoring_link():
    cc = CommandCenter()
    s = cc.run_strategic()
    assert s.status == "ok" and s.integration == "separate_track"
    assert s.data["deterministic_scoring"]["url"].startswith("https://rscottopdavis.github.io/iel-portfolio/overture/")
    assert "byte-identical" in s.data["dataset_verification"]
    assert cc.ledger is None or len(cc.ledger.tasks) == 0


def test_harmony_links_to_the_public_page():
    h = by_product(CommandCenter().run_commercial("austria"))["Harmony"].data
    assert h["accountable"] == "Finance" and h["page"].startswith("https://rscottopdavis.github.io/iel-portfolio/harmony/")


# --------------------------------------------------------------------------- export, product cards, overview
def test_export_labels_integrations_and_contains_no_ai_rationale_or_approval():
    cc = CommandCenter()
    for k in ("sweden", "austria", "finland"):
        cc.run_commercial(k)
    cc.run_strategic()
    x = cc.trace.export()
    assert {s["integration"] for s in x["steps"]} == set(INTEGRATION_LABELS)
    text = cc.trace.export_json() + cc.trace.export_markdown()
    assert "meet the 32% company margin target" not in text and "rationale_assessment" not in text
    assert '"approval_status": "approved"' not in text


def test_product_cards_use_approved_public_links_only():
    cards = product_cards()
    assert len(cards) == 6 and all(c["url"] and c["url"].startswith("https://") for c in cards)
    links = json.loads((PKG / "launch_links.json").read_text(encoding="utf-8"))
    approved = {l["id"] for l in links["approved"]}
    assert {"chord", "tempo", "echo", "soundcheck", "overture"} <= approved
    assert set(supporting_links()) == {"impact", "retrieval", "skills"}
    assert supporting_links()["impact"].endswith("labs/impact.html")


def test_enterprise_overview_quotes_the_public_handbook():
    o = enterprise_overview()
    assert len(o["lines"]) == 4 and o["source"]["doc_id"] == "ccg:handbook"


# --------------------------------------------------------------------------- privacy and isolation
PRIVATE = [r"127\.0\.0\.1", r"localhost", r"\bsocket\b", r"collaboration", r"coordination board", r"stretch/",
           r"master-context", r"IEL_MASTER_CONTEXT", r"\bHANDOFF\b", r"Start-Command-Center", r"apps/echo/",
           r"release-checks", r"Czechia 81\.33", r"check_service"]


def test_no_private_records_or_local_service_probes():
    for p in PKG.rglob("*.py"):
        if "tests" in p.parts or p.parts[-3:-1] == ("apps", "tempo") or "chord" in p.relative_to(PKG).parts[:1]:
            continue
        text = p.read_text(encoding="utf-8")
        for pat in PRIVATE:
            assert not re.search(pat, text), (p.relative_to(PKG).as_posix(), pat)
    for p in [PKG / "launch_links.json", PKG / "README.md"]:
        assert not re.search(r"127\.0\.0\.1|localhost", p.read_text(encoding="utf-8"))


def test_two_visitors_are_isolated():
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(PKG / "streamlit_app.py"), default_timeout=90).run()
    b = AppTest.from_file(str(PKG / "streamlit_app.py"), default_timeout=90).run()
    assert not a.exception and not b.exception
    run = next(x for x in a.button if "Run journey" in x.label)
    run.click().run()
    assert not a.exception
    assert a.session_state["cc"].trace.journeys == ["sweden"]
    b.run()
    assert b.session_state["cc"].trace.journeys == [] and len(b.session_state["cc"].ledger.tasks) == 0
    assert a.session_state["cc"] is not b.session_state["cc"]


def test_executive_queue_compare_and_reset():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(PKG / "streamlit_app.py"), default_timeout=90).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Compare all three requests").click().run()
    assert not app.exception
    assert set(app.session_state["executive_results"]) == {"sweden", "austria", "finland"}
    assert len(app.session_state["cc"].ledger.tasks) == 7
    assert any("Delivery obstacles" == m.label and m.value == "1" for m in app.metric)
    assert any("Commercial exceptions" == m.label and m.value == "1" for m in app.metric)
    next(b for b in app.button if b.label == "Compare all three requests").click().run()
    assert not app.exception and len(app.session_state["cc"].ledger.tasks) == 7
    next(s for s in app.selectbox if s.label == "Request to inspect").set_value("finland").run()
    assert not app.exception
    assert any("No quote was produced" in m.value for m in app.markdown)
    next(b for b in app.button if b.label == "↺ Reset demo").click().run()
    assert not app.exception
    assert not app.session_state["executive_results"]
    assert len(app.session_state["cc"].ledger.tasks) == 0
