import pytest

from saathi_ai import ExtractedTransaction, Extraction
from saathi_ai.item_names import hindi_name, is_plausible, name_total_sales


@pytest.mark.parametrize("item,item_hi", [
    ("packet", "पैकेट"), ("atta", "आटा"), ("papad", "पापड़"), ("achar", "अचार"),
    ("gas cylinder", "गैस सिलेंडर"), ("sui dhaga", "सुई धागा"), ("tiffin", "टिफिन"),
    ("besan", "बेसन"), ("masala", "मसाला"), ("urad dal", "उड़द दाल"), ("plastic", "प्लास्टिक"),
    ("kiraya", "किराया"), ("chawal", "चावल"), ("shakkar", "शक्कर"), ("tel", "तेल"),
    ("doodh", "दूध"), ("chai", "चाय"), ("kapda", "कपड़ा"), ("blouse", "ब्लाउज"),
    ("biscuit", "बिस्किट"), ("sabun", "साबुन"), ("mirchi", "मिर्ची"), ("dabba", "डब्बा"),
])
def test_real_names_are_kept(item, item_hi):
    assert is_plausible(item_hi, item, "")


# The first two are what Gemini really returned on 2026-12-30.
@pytest.mark.parametrize("item_hi", ["डलल", "डलीन", "achar", ""])
def test_garbled_names_are_rejected(item_hi):
    assert not is_plausible(item_hi, "packet", "aaj 40 packet bike")


def test_known_items_have_a_fixed_spelling():
    assert hindi_name("Packet") == "पैकेट"
    assert hindi_name("sui dhaga") == "sui dhaga"


def test_her_own_word_is_enough_when_the_item_was_translated():
    assert is_plausible("आटा", "flour", "आटा 500 का लिया")
    assert is_plausible("अचार", "pickle", "achar 500 ka becha")


@pytest.mark.parametrize("item,quantity,total", [
    ("bikri", None, True), ("total sales", None, True), ("Sales", None, True), ("product", None, True),
    ("atta", None, False), ("total atta", None, False), ("product", 5, False), ("", None, False),
])
def test_total_sales_get_one_name(item, quantity, total):
    tx = ExtractedTransaction(type="sale", item=item, item_hi="x", quantity=quantity, amount=5000,
                              date="2026-12-31", confidence=0.9)
    name_total_sales(Extraction(intent="transaction", transactions=[tx], needs_clarification=False))
    assert (tx.item == "bikri") is total
