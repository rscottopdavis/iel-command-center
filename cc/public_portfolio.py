"""Product cards from the approved launch-link manifest and the enterprise overview from the public handbook.

No service probes: links point to the published applications; nothing is checked over the network.
"""
from __future__ import annotations

import json

from .public_products import ROOT, Unavailable, echo_catalogue, soundcheck

PORTFOLIO = "https://rscottopdavis.github.io/iel-portfolio/"
HANDBOOK_LINES = ("Founded 2018", "Baseline/target", "Mission:", "Headcount:")
PRODUCTS = [  # curated text; URLs come from the approved launch-link manifest
    {"id": "chord", "name": "Chord", "tagline": "Commercial intelligence", "evidence_app": "Chord",
     "status": "Public demonstration · functionality frozen"},
    {"id": "overture", "name": "Overture", "tagline": "Market expansion intelligence", "evidence_app": "Overture",
     "status": "Public static demonstration · provisional research"},
    {"id": "harmony", "name": "Harmony", "tagline": "Organizational transformation", "evidence_app": None,
     "status": "Interactive proposal page · not an implemented organisation", "url": PORTFOLIO + "harmony/"},
    {"id": "tempo", "name": "Tempo", "tagline": "Governed revenue operations (simulated)", "evidence_app": "Tempo",
     "status": "Public demonstration · simulation only"},
    {"id": "echo", "name": "Echo", "tagline": "Organizational knowledge", "evidence_app": "Echo",
     "status": "Public edition · approved public corpus · no AI"},
    {"id": "soundcheck", "name": "Soundcheck", "tagline": "Enterprise AI assurance", "evidence_app": None,
     "status": "Public evidence dashboard · historical results"},
]
SUPPORTING = ["impact", "retrieval", "skills"]


def launch_links() -> dict:
    data = json.loads((ROOT / "launch_links.json").read_text(encoding="utf-8"))
    out = {}
    for link in data["approved"]:
        url = link["url"]
        out[link["id"]] = url if url.startswith("http") else PORTFOLIO + url
    return out


def product_cards(soundcheck_dir=None) -> list[dict]:
    links = launch_links()
    try:
        _M, ev = soundcheck(soundcheck_dir)
        suites = {s["application"]: s for s in ev["regression_suites"]}
    except Unavailable:
        suites = {}
    cards = []
    for p in PRODUCTS:
        s = suites.get(p["evidence_app"]) if p["evidence_app"] else None
        ev_text = (f"{s['result']} ({s['application']} suite)" if s else
                   "Browser and scripted checks only (no automated suite)" if p["id"] == "harmony" else
                   "Evaluation evidence: see Assurance" if p["id"] == "soundcheck" else "Evidence unavailable")
        cards.append({**p, "url": p.get("url") or links.get(p["id"]), "evidence": ev_text})
    return cards


def supporting_links() -> dict:
    links = launch_links()
    return {k: links[k] for k in SUPPORTING if k in links}


def enterprise_overview(echo_dir=None) -> dict:
    """Verbatim handbook lines with provenance, via Echo's public catalogue."""
    try:
        _, cat = echo_catalogue(echo_dir)
        doc = cat.docs.get("ccg:handbook")
        if doc is None or not doc.usable:
            raise Unavailable("Company handbook missing or failed integrity check in the public corpus")
        lines = [ln.lstrip("- ").strip() for ln in doc.text.splitlines() if ln.lstrip("- ").startswith(HANDBOOK_LINES)]
        return {"lines": lines, "source": doc.citation(),
                "note": "Synthetic company. Figures are assumptions; targets are illustrative ambitions, not results."}
    except Unavailable as exc:
        return {"lines": [], "source": None, "note": str(exc)}
