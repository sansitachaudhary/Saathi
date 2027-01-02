import json

import pytest

from saathi_ai import in_language
from saathi_ai import translate
from saathi_ai.translations import TRANSLATIONS
from test_extract import FakeClient


@pytest.fixture(autouse=True)
def empty_cache(monkeypatch):
    monkeypatch.setattr(translate, "_cache", {})
    monkeypatch.setattr(translate, "TRANSLATIONS", {})


def reply(*messages):
    return FakeClient(text=json.dumps({"messages": list(messages)}))


@pytest.mark.parametrize("text,language", [
    ("किस गाँव या शहर में?", "hi"),
    ("मैंने लिखा: 40 packet, ₹800। सही है?", "hi"),
    ("Aapke business ka turnover kitna hai?", "hinglish"),
    ("How much money do you have?", "en"),
])
def test_recognises_each_language(text, language):
    assert [x for x in ("hi", "en", "hinglish") if translate.is_in(text, x)] == [language]


async def test_reply_already_in_her_language_needs_no_request():
    client = reply()
    assert await in_language(["किस शहर में?"], "hi", client=client) == ["किस शहर में?"]
    assert client.calls == []


async def test_rewrites_only_what_is_needed_and_remembers_it():
    client = reply("In which city?")
    texts = ["Good idea!", "किस शहर में?"]
    for _ in range(2):
        assert await in_language(texts, "en", client=client) == ["Good idea!", "In which city?"]
    assert len(client.calls) == 1


@pytest.mark.parametrize("new,kept", [
    ("I noted: 40 packets, ₹800. Is it right?", False),
    ("I noted: 40 packets, ₹80. Is it right?", True),
    ("", True),
])
async def test_a_changed_amount_is_never_sent(new, kept):
    old = "मैंने लिखा: ४० पैकेट, ₹800। सही है?"
    assert await in_language([old], "en", client=reply(new)) == [old if kept else new]


async def test_wrong_number_of_messages_keeps_the_originals():
    old = ["किस शहर में?", "कितने पैसे हैं?"]
    assert await in_language(old, "en", client=reply("In which city?")) == old


async def test_model_failure_keeps_the_original():
    assert await in_language(["किस शहर में?"], "en", client=FakeClient(text="")) == ["किस शहर में?"]


async def test_tries_the_backup_model_when_the_reply_comes_back_unchanged():
    old = "Aapke business ka turnover kitna hai?"
    client = reply(old)
    assert await in_language([old], "en", client=client) == [old]
    assert [c["model"] for c in client.calls][1:] == [translate.BACKUP_MODEL]


async def test_set_paragraphs_use_the_stored_translation(monkeypatch):
    monkeypatch.setattr(translate, "TRANSLATIONS", {"Band karne ke liye cancel likhein.": {"en": "Type cancel to stop."}})
    client = reply("What is your turnover?")
    out = await in_language(["Turnover kitna hai?\n\nBand karne ke liye cancel likhein."], "en", client=client)
    assert out == ["What is your turnover?\n\nType cancel to stop."]
    assert "cancel likhein" not in client.calls[0]["contents"]


def test_stored_translations_are_complete_and_keep_numbers():
    for text, by_language in TRANSLATIONS.items():
        for language in ("hi", "en", "hinglish"):
            new = by_language.get(language, text)
            assert translate._rewritten(new, language), (language, text)
            assert not translate._numbers(text) - translate._numbers(new), (language, text)
            assert new.count("\n") == text.count("\n"), (language, text)
