"""Owner: "free limit aur paid GPU ka sahi combination" — first the app must show what today's free limits are.

Each service notes its state once per run as a GitHub annotation titled "free-limit" ("gemini=used-up", ...).
studio/watchdog.py reads today's annotations and writes studio/status/limits.json, which the app shows.
Outside GitHub Actions (tests, local runs) nothing is printed."""
import os

TITLE = "free-limit"
SERVICES = ("gemini", "cloudflare", "kaggle", "huggingface")
_seen = set()


def note(service, state, detail=""):
    """service: one of SERVICES; state: ok | used-up | late | failed; detail: short plain text."""
    if not os.environ.get("GITHUB_ACTIONS") or (service, state) in _seen:
        return
    _seen.add((service, state))
    text = f"{service}={state}" + (f" {' '.join(str(detail).split())[:160]}" if detail else "")
    print(f"::notice title={TITLE}::{text}", flush=True)


def parse(message):
    """'kaggle=late 2 clips not in time' -> ('kaggle', 'late', '2 clips not in time'); None if not a note."""
    head, _, detail = (message or "").strip().partition(" ")
    service, eq, state = head.partition("=")
    if not eq or service not in SERVICES or not state:
        return None
    return service, state, detail
