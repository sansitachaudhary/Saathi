import base64

import pytest

from app.schemas.messages import IncomingMessage
from app.services import chat_pdf, router
from app.services.business_flow import BusinessReply
from app.whatsapp.client import capture_replies


@pytest.mark.asyncio
async def test_business_plan_pdf_delivery(monkeypatch):

    async def fake_business_flow(*args, **kwargs):

        return BusinessReply(
            say="Tell me your startup cost.",
            plan="*Business Plan*\nWeek 1: Research suppliers.",
        )

    def forbidden(*args, **kwargs):
        pytest.fail("Demo attempted database access")

    monkeypatch.setattr(
        router,
        "handle_business_flow",
        fake_business_flow,
    )

    monkeypatch.setattr(
        chat_pdf,
        "get_connection",
        forbidden,
    )

    with capture_replies() as sent:

        await router.handle_message(
            IncomingMessage(
                wa_id="demo:business_plan_test",
                message_id="test-business-pdf",
                type="text",
                text="I can sell notebooks",
            )
        )

    documents = [
        reply for reply in sent
        if reply.get("filename")
        == "saathi-business-plan.pdf"
    ]

    assert len(documents) == 1

    content = base64.b64decode(
        documents[0]["pdf_base64"]
    )

    assert content.startswith(b"%PDF")

    assert sent[-1]["body"] == (
        "Tell me your startup cost."
    )


@pytest.mark.asyncio
async def test_demo_pdf_cannot_be_sent_to_whatsapp(
    monkeypatch,
):

    async def forbidden(*args, **kwargs):
        pytest.fail("Unexpected document delivery")

    monkeypatch.setattr(
        chat_pdf,
        "send_document",
        forbidden,
    )

    monkeypatch.setattr(
        chat_pdf,
        "is_capturing",
        lambda: False,
    )

    result = await chat_pdf.send_business_plan_pdf(
        "demo:private_test",
        "Private business plan",
    )

    assert result is False