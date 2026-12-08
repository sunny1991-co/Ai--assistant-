"""Turn a private ACE-Step server log into a short, shareable error summary.

Stdlib only: kaggle_submit.py injects this file into the Kaggle notebook,
and prints the summary again after a second redaction pass, because the
GitHub Actions log of this repository is public.
"""
import re

MAX_LINES = 40
_KEEP = re.compile(
    r"(Error initializing model|\bERROR\b|Warning: LLM model failed|Failed to download|"
    r"Traceback|Error\b|Exception\b|^\s+File \"|raise |CUDA|out of memory|Application startup failed)",
    re.I,
)
_SECRETS = [
    (re.compile(r"hf_[A-Za-z0-9]{8,}"), "<hf-token>"),
    (re.compile(r"KGAT_[A-Za-z0-9]{8,}"), "<kaggle-token>"),
    (re.compile(r"(?i)(token|api[_-]?key|secret|password|authorization)(\s*[=:]\s*|\s+)\S+"), r"\1=<redacted>"),
    (re.compile(r"\b[0-9a-f]{32,}\b", re.I), "<hex>"),
    (re.compile(r"[A-Za-z0-9+/_-]{40,}={0,2}"), "<blob>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"/kaggle/[^\s\"':,)]*"), "<kaggle-path>"),
    (re.compile(r"/(?:home|root|tmp|Users)/[^\s\"':,)]*"), "<path>"),
    (re.compile(r"https?://\S+"), "<url>"),
]


def redact(text, extra=()):
    for word in extra:
        if word and len(word) >= 3:
            text = re.sub(re.escape(word), "<user>", text, flags=re.I)
    for pattern, repl in _SECRETS:
        text = pattern.sub(repl, text)
    return text


def ace_summary(log_text, extra=(), limit=MAX_LINES):
    """Keep only error lines and traceback frames, last `limit` of them, redacted."""
    lines = [l.rstrip() for l in log_text.splitlines() if l.strip()]
    picked = [l for l in lines if _KEEP.search(l)]
    if not picked:
        picked = lines[-10:]
    # The init error line holds the real cause; keep it even if far back.
    key = [l for l in picked if "Error initializing model" in l or "Primary model failed" in l]
    tail = picked[-limit:]
    for l in key[:2]:
        if l not in tail:
            tail = [l] + tail[-(limit - 1):]
    return "\n".join(redact(l, extra)[:300] for l in tail)
