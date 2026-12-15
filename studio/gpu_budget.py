"""Paid GPU (Modal) money guard. Owner (15 Dec): "₹1,000 mahine ka budget GPU aur sabhi ke liye", "mahine ki ek baar
ijazat", "paid GPU esa istemal karna ki pure mahine ka kaam chal sake".

- ₹750 a month at most for the paid GPU (₹250 stays as emergency reserve, never used without asking again).
- Only after the owner allows this month in the app (studio/status/paid_gpu.json, "approved_month").
- Spread over the month: today may use (what is left) / (days left), and one video at most PER_VIDEO_MAX_INR.
- Master workflow: a warning at 70 % (NOTICE_INR), only the essential hook clip from 90 % (WARN_INR, and the paid GPU
  is already used for nothing else), nothing at all at 100 % (MONTH_LIMIT_INR).
- The price is never guessed: GitHub Variables MODAL_GPU_USD_PER_HOUR (from Modal's pricing page) and INR_PER_USD
  must both be set, otherwise the paid GPU stays off.
What was spent comes from studio/status/gpu_budget.json (studio/watchdog.py adds every run's "modal=spent" note)."""
import calendar
import datetime as dt
import json
import os
from pathlib import Path

import limits

MONTH_LIMIT_INR = 750.0
NOTICE_INR = 525.0           # 70 %
WARN_INR = 675.0             # 90 %
PER_VIDEO_MAX_INR = 60.0
SAFETY = 1.15                # counted 15 % above the measured seconds (start-up, rounding on Modal's side)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
STATUS = Path(__file__).resolve().parent / "status"
SWITCH, LEDGER = STATUS / "paid_gpu.json", STATUS / "gpu_budget.json"


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def rupees_per_second(env=None):
    env = os.environ if env is None else env
    try:
        usd_hour, inr = float(env.get("MODAL_GPU_USD_PER_HOUR", "")), float(env.get("INR_PER_USD", ""))
    except ValueError:
        return None
    return usd_hour * inr / 3600 * SAFETY if usd_hour > 0 and inr > 0 else None


def spent(ledger, now):
    """(this month's rupees, today's rupees) from the ledger; a ledger of another month counts as nothing."""
    t = now.astimezone(IST)
    if ledger.get("month") != t.strftime("%Y-%m"):
        return 0.0, 0.0
    return float(ledger.get("spent_inr", 0)), float(ledger.get("days", {}).get(t.date().isoformat(), 0))


def allowance(now=None, switch=None, ledger=None, env=None):
    """(rupees this video may spend now, reason). 0 with the reason when the paid GPU must not run."""
    now = now or dt.datetime.now(IST)
    t = now.astimezone(IST)
    switch = _read(SWITCH) if switch is None else switch
    ledger = _read(LEDGER) if ledger is None else ledger
    if not switch.get("enabled", True) or switch.get("approved_month") != t.strftime("%Y-%m"):
        return 0.0, "इस महीने की इजाज़त ऐप में नहीं दी गई"
    if rupees_per_second(env) is None:
        return 0.0, "Modal का दाम सेट नहीं (GitHub Variables: MODAL_GPU_USD_PER_HOUR, INR_PER_USD)"
    month, today = spent(ledger, now)
    left = MONTH_LIMIT_INR - month
    if left <= 0:
        return 0.0, f"इस महीने की सीमा ₹{MONTH_LIMIT_INR:.0f} पूरी"
    days_left = calendar.monthrange(t.year, t.month)[1] - t.day + 1
    daily = (left + today) / days_left                 # spread what was left this morning over the days that remain
    can = max(0.0, min(daily - today, PER_VIDEO_MAX_INR, left))
    if can <= 0:
        return 0.0, f"आज का हिस्सा (₹{daily:.0f}) पूरा"
    why = f"₹{can:.0f} तक (महीने में ₹{month:.0f} / ₹{MONTH_LIMIT_INR:.0f})"
    if month >= WARN_INR:
        return can, "⚠️ 90% खर्च, अब केवल ज़रूरी hook क्लिप — " + why
    return can, ("⚠️ 70% खर्च — " + why) if month >= NOTICE_INR else why


def clips_for(rupees, start_seconds, per_clip_seconds, env=None):
    """How many clips that money pays for, start-up included."""
    rate = rupees_per_second(env)
    if not rate or rupees <= 0:
        return 0
    return max(0, int((rupees / rate - start_seconds) // per_clip_seconds))


def charge(seconds, env=None):
    """Notes what a paid run cost (the watchdog adds it to the ledger). Returns rupees."""
    rate = rupees_per_second(env) or 0.0
    rupees = round(seconds * rate, 2)
    limits.note("modal", "spent", f"₹{rupees:.2f} {int(seconds)}s")
    return rupees


def add_spends(ledger, spends, now):
    """spends: [(run id, rupees, "ISO time#n")] (n: the note's place in its job, so two equal spends both count)
    -> the ledger with the ones not yet counted. A new month starts at 0."""
    month = now.astimezone(IST).strftime("%Y-%m")
    if ledger.get("month") != month:
        ledger = {"month": month, "spent_inr": 0.0, "days": {}, "runs": {}}
    ledger = json.loads(json.dumps(ledger))
    for run, rupees, at in spends:
        day = dt.datetime.fromisoformat(at.split("#")[0].replace("Z", "+00:00")).astimezone(IST)
        key = str(run)
        if day.strftime("%Y-%m") != month:
            continue
        ledger["runs"].setdefault(key, [])
        if [rupees, at] in ledger["runs"][key]:
            continue
        ledger["runs"][key].append([rupees, at])
        ledger["spent_inr"] = round(ledger["spent_inr"] + rupees, 2)
        d = day.date().isoformat()
        ledger["days"][d] = round(ledger["days"].get(d, 0) + rupees, 2)
    return ledger
