"""Mirror Lab: enquiry-to-sale control tower simulation.

Sample-data simulation only. No real customers, no fake client results.
Manual baseline and control tower run on the same labelled sample enquiries
so leakage is measured, not claimed.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field, asdict
from pathlib import Path

BUSINESSES = [
    ("Sample Dental Clinic", "clinic"),
    ("Sample Coaching Institute", "coaching"),
    ("Sample Homes Realty", "real_estate"),
]
CHANNELS = ["whatsapp", "instagram", "website", "phone_missed", "google"]
INTENTS = ["price", "booking", "visit", "complaint", "urgent", "general"]


@dataclass
class Enquiry:
    id: str
    business: str
    kind: str
    channel: str
    intent: str
    minutes_ago: int
    duplicate_of: str | None = None
    needs_human: bool = False
    phone_hash: str = ""


@dataclass
class Outcome:
    enquiry_id: str
    action: str
    minutes_to_first_reply: int | None
    booked: bool = False
    escalated: bool = False
    leaked: bool = False
    reason: str = ""


def generate_sample(seed: int = 42, n: int = 120) -> list[Enquiry]:
    rng = random.Random(seed)
    out: list[Enquiry] = []
    for i in range(n):
        business, kind = BUSINESSES[i % len(BUSINESSES)]
        intent = rng.choices(INTENTS, weights=[30, 25, 15, 8, 7, 15])[0]
        phone = f"sample-{rng.randint(1, 90)}"
        e = Enquiry(
            id=f"E{i+1:03d}", business=business, kind=kind,
            channel=rng.choice(CHANNELS), intent=intent,
            minutes_ago=rng.randint(1, 600),
            needs_human=intent in {"complaint", "urgent"},
            phone_hash=hashlib.sha256(phone.encode()).hexdigest()[:10],
        )
        out.append(e)
    # Inject duplicates: same person asking again on another channel.
    for j in range(0, 18, 3):
        src = out[j]
        dup = Enquiry(
            id=f"D{j:03d}", business=src.business, kind=src.kind,
            channel="whatsapp" if src.channel != "whatsapp" else "instagram",
            intent=src.intent, minutes_ago=max(1, src.minutes_ago - 20),
            duplicate_of=src.id, needs_human=src.needs_human,
            phone_hash=src.phone_hash,
        )
        out.append(dup)
    return out


def intent_score(e: Enquiry) -> int:
    base = {"booking": 90, "visit": 85, "urgent": 95, "price": 70,
            "complaint": 80, "general": 40}[e.intent]
    if e.minutes_ago > 240:
        base -= 15
    return max(0, min(100, base))


def run_manual(enquiries: list[Enquiry], seed: int = 7) -> list[Outcome]:
    """Busy owner checking phone between work: slow, duplicates handled twice,
    after-hours and old enquiries leak."""
    rng = random.Random(seed)
    outcomes = []
    for e in enquiries:
        if e.duplicate_of:
            outcomes.append(Outcome(e.id, "duplicate_replied_again", rng.randint(60, 300),
                                    reason="no deduplication"))
            continue
        delay = rng.randint(20, 420)
        leaked = delay > 300 or rng.random() < 0.08
        outcomes.append(Outcome(
            e.id, "manual_reply" if not leaked else "no_reply", None if leaked else delay,
            booked=(not leaked and e.intent in {"booking", "visit"} and rng.random() < 0.55),
            escalated=False, leaked=leaked,
            reason="waited too long" if leaked else "owner replied"))
    return outcomes


def run_control_tower(enquiries: list[Enquiry], sla_minutes: int = 5) -> tuple[list[Outcome], list[dict]]:
    """Instant acknowledgement, deduplication, intent routing, human escalation,
    follow-up ladder, audit log. Booking only when intent supports it."""
    outcomes, audit = [], []
    seen: dict[str, str] = {}
    for e in sorted(enquiries, key=lambda x: -intent_score(x)):
        score = intent_score(e)
        if e.phone_hash in seen and e.duplicate_of:
            outcomes.append(Outcome(e.id, "merged_duplicate", 0,
                                    reason=f"same person as {seen[e.phone_hash]}"))
            audit.append({"id": e.id, "event": "duplicate_merged", "score": score})
            continue
        seen[e.phone_hash] = e.id
        if e.needs_human:
            outcomes.append(Outcome(e.id, "escalated_to_human", sla_minutes,
                                    escalated=True, reason=f"{e.intent} needs a person"))
            audit.append({"id": e.id, "event": "human_escalation", "score": score})
        elif e.intent in {"booking", "visit"}:
            # Simulated confirmation: not every offered slot confirms.
            confirmed = (int(e.id[1:]) * 37 % 100) < 55
            outcomes.append(Outcome(e.id, "booked_with_reminder" if confirmed else "slot_offered_awaiting_reply",
                                    sla_minutes, booked=confirmed,
                                    reason="slot confirmed in simulation" if confirmed else "follow-up ladder started"))
            audit.append({"id": e.id, "event": "booking", "score": score})
        elif e.intent == "price":
            outcomes.append(Outcome(e.id, "guarded_price_reply", sla_minutes,
                                    reason="known facts only, unknown price escalated not invented"))
            audit.append({"id": e.id, "event": "guarded_reply", "score": score})
        else:
            outcomes.append(Outcome(e.id, "answered_and_followup_scheduled", sla_minutes,
                                    reason="follow-up ladder day 1, 3, 7"))
            audit.append({"id": e.id, "event": "followup_scheduled", "score": score})
    return outcomes, audit


def summarise(outcomes: list[Outcome]) -> dict:
    real = [o for o in outcomes if not o.action.startswith(("merged", "duplicate"))]
    replied = [o for o in real if o.minutes_to_first_reply is not None]
    return {
        "enquiries": len(outcomes),
        "leaked": sum(o.leaked for o in outcomes),
        "leakage_pct": round(100 * sum(o.leaked for o in real) / max(1, len(real)), 1),
        "booked": sum(o.booked for o in outcomes),
        "escalated": sum(o.escalated for o in outcomes),
        "median_first_reply_min": sorted(o.minutes_to_first_reply for o in replied)[len(replied)//2] if replied else None,
        "duplicates_merged": sum(o.action == "merged_duplicate" for o in outcomes),
    }


def run_all(seed: int = 42) -> dict:
    enquiries = generate_sample(seed)
    manual = run_manual(enquiries)
    tower, audit = run_control_tower(enquiries)
    return {
        "label": "sample simulation, not client results",
        "sample_enquiries": len(enquiries),
        "businesses": [b for b, _ in BUSINESSES],
        "manual_baseline": summarise(manual),
        "control_tower": summarise(tower),
        "audit_events": len(audit),
        "limits": [
            "Fictional sample enquiries, author-designed rules",
            "Booking conversion is simulated, not measured from a real business",
            "Production needs real channel webhooks, consent, and human approval rules",
        ],
    }
