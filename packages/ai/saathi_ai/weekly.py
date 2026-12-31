"""The weekly report she hears: sales, expenses and one tip.

Built in code from her own confirmed entries, so no number or tip is ever guessed
(docs/conversation-flows/03-digital-khata.md, "Weekly report").
"""
from collections import defaultdict
from datetime import date as Date, timedelta
from typing import Iterable

from saathi_ai.item_names import hindi_name
from saathi_ai.replies import _num

NOTHING_LOGGED = "इस हफ्ते अभी कुछ पक्का नहीं लिखा है। आज की बिक्री बताइए।"
SMALLEST_CHANGE = 50  # rupees; smaller week-to-week changes are not worth a tip


def _by_item(entries, kind: str) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for e in entries:
        if e["type"] == kind:
            totals[(e.get("item") or "").strip().lower()] += float(e["amount"])
    return totals


def _biggest(totals: dict[str, float]) -> tuple[str, float]:
    named = {k: v for k, v in totals.items() if k}
    if not named:
        return "", 0
    item = max(named, key=named.get)
    return hindi_name(item), named[item]


def _tip(now: list[dict], before: list[dict], sales: float, spent: float) -> str:
    costs, costs_before = _by_item(now, "expense"), _by_item(before, "expense")
    top_cost, top_cost_amount = _biggest(costs)

    if spent > sales:
        tip = f"खर्च बिक्री से {_num(spent - sales)} रुपये ज़्यादा है।"
        if top_cost:
            tip += f" सबसे बड़ा खर्च {top_cost} रहा, {_num(top_cost_amount)} रुपये।"
        return tip

    if not spent:
        return "खर्च भी बताते रहिए, तभी असली बचत पता चलेगी।"

    rises = {k: v - costs_before[k] for k, v in costs.items()
             if k and costs_before.get(k) and v >= 1.2 * costs_before[k]}
    item, rise = _biggest(rises)
    if rise >= SMALLEST_CHANGE:
        return (f"पिछले हफ्ते से {item} {_num(rise)} रुपये ज़्यादा का आया। "
                "देखिए, दाम बढ़ा या ज़्यादा लिया।")

    best, best_amount = _biggest(_by_item(now, "sale"))
    sales_before = sum(_by_item(before, "sale").values())
    if sales <= 0.9 * sales_before and sales_before - sales >= SMALLEST_CHANGE:
        tip = f"बिक्री पिछले हफ्ते से {_num(sales_before - sales)} रुपये कम है।"
        return tip + (f" {best} सबसे ज़्यादा बिका, पहले उस पर ध्यान दीजिए।" if best else "")

    if best:
        return f"सबसे ज़्यादा कमाई {best} से हुई, {_num(best_amount)} रुपये। इसे खत्म न होने दीजिए।"
    return "रोज़ का हिसाब ऐसे ही बताते रहिए।"


def weekly_message(entries: Iterable[dict], today: Date) -> str:
    """entries: her confirmed ledger entries, each {"type": "sale" or "expense", "item",
    "amount", "date" (a date)}. Compares this week so far with the same days last week."""
    start = today - timedelta(days=today.weekday())
    week = timedelta(days=7)
    entries = list(entries)
    now = [e for e in entries if start <= e["date"] <= today]
    before = [e for e in entries if start - week <= e["date"] <= today - week]
    if not now:
        return NOTHING_LOGGED
    sales = sum(_by_item(now, "sale").values())
    spent = sum(_by_item(now, "expense").values())
    return f"इस हफ्ते बिक्री {_num(sales)} रुपये, खर्च {_num(spent)} रुपये। {_tip(now, before, sales, spent)}"
