"""Cost estimates and the budget guard."""
from __future__ import annotations

from . import db
from .config import settings

WORDS_PER_SECOND = 2.6  # typical casual UGC delivery


class BudgetExceeded(RuntimeError):
    pass


def speech_seconds(text: str) -> float:
    return max(1.0, len(text.split()) / WORDS_PER_SECOND)


def lipsync_cost(seconds: float, mode: str) -> float:
    p = settings.prices
    if mode == "video":
        return p.lipsync_flat_upto_40s + max(0.0, seconds - 40) * p.lipsync_per_sec_over_40
    return seconds * p.photo_avatar_per_sec


def tts_cost(chars: int) -> float:
    return chars / 1000 * settings.prices.tts_per_1k_chars


def estimate_render(script: dict, mode: str) -> dict[str, float]:
    """Estimate the render cost for an approved script (LLM cost already spent)."""
    segments = script.get("segments", [])
    all_text = " ".join(s["say"] for s in segments)
    talk_seconds = sum(speech_seconds(s["say"]) for s in segments if s["visual"] == "avatar")
    parts = {
        "voice": tts_cost(len(all_text)),
        "avatar": lipsync_cost(talk_seconds, mode),
        "edit": 0.0,  # ffmpeg, runs locally for free
    }
    parts["total"] = round(sum(parts.values()), 3)
    return parts


def remaining_budget() -> float:
    return round(settings.monthly_budget_usd - db.month_spend(), 4)


def check(amount: float, what: str) -> None:
    if settings.mock:
        return
    if amount > settings.max_job_usd:
        raise BudgetExceeded(f"{what} would cost ~${amount:.2f}, over the per-video cap of ${settings.max_job_usd:.2f}.")
    left = remaining_budget()
    if amount > left:
        raise BudgetExceeded(f"{what} would cost ~${amount:.2f}, but only ${left:.2f} of this month's ${settings.monthly_budget_usd:.2f} is left.")
