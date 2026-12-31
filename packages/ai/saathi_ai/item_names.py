"""Catch garbled Hindi item names from the model.

Gemini sometimes returns nonsense for item_hi ("packet" -> "डलीन") while every other field
is right. She would hear that word, so item_hi is kept only if it sounds like the item or
something she said. Otherwise a known spelling is used, or the plain Roman name is read back.
"""
import re
import unicodedata
from difflib import SequenceMatcher

from saathi_ai.models import Extraction

# Correct spellings for the items she is most likely to mention.
_COMMON = {
    "packet": "पैकेट", "papad": "पापड़", "achar": "अचार", "atta": "आटा", "besan": "बेसन", "maida": "मैदा",
    "chawal": "चावल", "dal": "दाल", "urad dal": "उड़द दाल", "masala": "मसाला", "tel": "तेल", "ghee": "घी",
    "chini": "चीनी", "namak": "नमक", "doodh": "दूध", "sabzi": "सब्ज़ी", "tiffin": "टिफिन", "kirana": "किराना",
    "gas": "गैस", "gas cylinder": "गैस सिलेंडर", "bijli": "बिजली", "kiraya": "किराया", "kapda": "कपड़ा",
    "blouse": "ब्लाउज़", "dibba": "डिब्बा", "plastic": "प्लास्टिक", "packing": "पैकिंग", "saamaan": "सामान",
}


def hindi_name(item: str) -> str:
    """The item in Devanagari if it is a common one, otherwise unchanged."""
    return _COMMON.get(item.strip().lower(), item)


_DEVANAGARI = {
    **dict.fromkeys("कख", "k"), **dict.fromkeys("गघ", "g"), **dict.fromkeys("चछ", "c"),
    **dict.fromkeys("जझ", "j"), **dict.fromkeys("टठतथ", "t"), **dict.fromkeys("डढदध", "d"),
    **dict.fromkeys("णनञङं", "n"), **dict.fromkeys("पफ", "p"), **dict.fromkeys("बभ", "b"),
    **dict.fromkeys("शषस", "s"), "म": "m", "र": "r", "ल": "l", "व": "v",
}
_ROMAN_PAIRS = [("ch", "C"), ("ck", "k"), ("sh", "s"), ("ph", "p"), ("x", "ks"), ("q", "k"),
                ("f", "p"), ("w", "v"), ("z", "j")]


def _sound(text: str) -> str:
    """Rough consonant outline, the same for both scripts: packet and पैकेट are both "pkt"."""
    text = unicodedata.normalize("NFD", text.casefold())
    for old, new in _ROMAN_PAIRS:
        text = text.replace(old, new)
    text = re.sub(r"c(?=[eiy])", "s", text).replace("c", "k").replace("C", "c")
    out = "".join(_DEVANAGARI.get(ch, ch if ch in "kgcjtdnpbsmrlv" else "") for ch in text)
    return re.sub(r"(.)\1+", r"\1", out)


def _alike(a: str, b: str, threshold: float) -> bool:
    a, b = _sound(a), _sound(b)
    return bool(a and b) and SequenceMatcher(None, a, b).ratio() >= threshold


def is_plausible(item_hi: str, item: str, message: str) -> bool:
    if not re.search(r"[\u0900-\u097F]", item_hi):
        return False
    return (
        item_hi in message
        or _alike(item_hi, item, 0.6)
        or any(_alike(item_hi, word, 0.8) for word in message.split())
    )


def replace_garbled_names(extraction: Extraction, message: str) -> None:
    for tx in extraction.transactions:
        if not is_plausible(tx.item_hi, tx.item, message):
            tx.item_hi = hindi_name(tx.item)
