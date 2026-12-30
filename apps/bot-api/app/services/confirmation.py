"""Recognise a plain yes or no after a read-back, typed, spoken or tapped.

Only messages made up entirely of yes (or no) words count. Anything with more in it,
such as "nahi, 14 packet" or "sahi nahi hai", returns None and goes to the AI.
"""
import re
from typing import Literal, Optional

_YES = {
    "haan", "han", "haa", "ha", "haanji", "hanji", "yes", "ok", "okay",
    "theek", "thik", "sahi", "correct", "bilkul", "👍",
    "हाँ", "हां", "हा", "हाँजी", "हांजी", "ठीक", "सही", "बिल्कुल", "बिलकुल", "ओके",
}
_NO = {
    "nahi", "nahin", "nahee", "nhi", "no", "galat",
    "नहीं", "नही", "गलत", "ग़लत",
}
# "ji" alone means yes, but it is also a polite filler: "nahi ji" is still a no.
_JI = {"ji", "जी"}
_FILLER = {"hai", "h", "है", "हैं"}

_SEPARATORS = re.compile(r"[\s.,!?।|\-]+")


def parse_confirmation(text: str) -> Optional[Literal["yes", "no"]]:
    words = {w for w in _SEPARATORS.split(text.casefold()) if w}
    core = words - _FILLER - _JI
    if core and core <= _NO:
        return "no"
    if core <= _YES and (core or words & _JI):
        return "yes"
    return None
