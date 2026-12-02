"""Public adapters for the Command Center: the same function names as the private cc/products.py, backed only by
public sources.

- tempo():          Tempo + Chord bridge over the exact live Chord bytes vendored in this package (chord/, data/, policies/)
- echo_catalogue(): Echo public edition over the approved corpus ccg-public-corpus/0.2 (echo_public/knowledge)
- soundcheck():     the public Soundcheck evidence file (hash-verified, the same file the live Soundcheck app shows)
- overture_dataset(): the Overture research dataset as published with the Overture demo (hash-verified)
Each adapter fails soft: a missing or altered source is reported as unavailable, never simulated.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in (ROOT / "apps" / "tempo", ROOT / "echo_public", ROOT / "soundcheck_public"):
    if str(sub) not in sys.path:
        sys.path.insert(0, str(sub))

ECHO_KNOWLEDGE = ROOT / "echo_public" / "knowledge"
SOUNDCHECK_EVIDENCE = ROOT / "soundcheck_public" / "evidence"
OVERTURE_DATASET = ROOT / "overture" / "overture_gemini_research_raw_4c87f012.json"
OVERTURE_SHA256 = "4c87f012b320d1b38850297a23cd1ac0e3ec2283542cdc059bbb8f8e38a48459"
OVERTURE_URL = "https://rscottopdavis.github.io/iel-portfolio/overture/"


class Unavailable(Exception):
    """A product or its evidence could not be loaded; the command center shows this instead of simulating it."""


def tempo():
    try:
        import tempo as t
        from tempo import chord_bridge
        return t, chord_bridge
    except Exception as exc:  # noqa: BLE001
        raise Unavailable(f"Tempo/Chord bridge unavailable: {exc}") from exc


def echo_catalogue(app_dir: Path | None = None):
    try:
        import echo
        cat = echo.load_catalogue(app_dir or ECHO_KNOWLEDGE)
        return echo, cat
    except Exception as exc:  # noqa: BLE001
        raise Unavailable(f"Echo unavailable: {exc}") from exc


class PublicMetrics:
    """The subset of the dashboard's metrics API that the journeys use, read from the public evidence file."""

    @staticmethod
    def executive(ev: dict) -> dict:
        return ev["executive"]

    @staticmethod
    def comparison(ev: dict, scenarios=None) -> list[dict]:
        import public_view
        return public_view.comparison(ev, scenarios)

    @staticmethod
    def negotiations(ev: dict, scenarios=None) -> list[dict]:
        import public_view
        return public_view.negotiations(ev, scenarios)

    @staticmethod
    def regression_suites(ev: dict) -> list[dict]:
        return ev["regression_suites"]


def soundcheck(base: Path | None = None):
    try:
        import public_view
        ev, _manifest = public_view.load(base or SOUNDCHECK_EVIDENCE)   # fails closed on a hash mismatch
        return PublicMetrics, ev
    except Exception as exc:  # noqa: BLE001
        raise Unavailable(f"Soundcheck evidence unavailable: {exc}") from exc


def overture_dataset(path: Path = OVERTURE_DATASET) -> tuple[dict, str]:
    if not path.exists():
        raise Unavailable("Overture research dataset missing")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != OVERTURE_SHA256:
        raise Unavailable("Overture research dataset hash mismatch; refusing to display it")
    return json.loads(raw), "SHA-256 verified (byte-identical to the dataset published with the Overture demo)"
