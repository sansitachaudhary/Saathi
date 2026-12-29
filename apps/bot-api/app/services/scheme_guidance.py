
"""Document checklist and application guidance for Saathi."""

from dataclasses import dataclass

from schemes_kb import Scheme

from app.services.scheme_assessment import (
    get_verified_scheme,
)

from app.services.scheme_navigator import (
    unavailable_reply,
)


@dataclass(frozen=True)
class Guidance:
    """Result of a scheme guidance request."""

    status: str
    reply: str


PRIVACY_NOTICE = (
    "Safety reminder: Aadhaar number, PAN number, "
    "OTP, passwords ya bank details Saathi ke "
    "saath share na karein. Sensitive information "
    "sirf official secure portal par dein."
)


def format_documents(scheme: Scheme) -> str:
    """Generate a document checklist."""

    if scheme.status != "verified":
        return unavailable_reply(scheme.id)

    lines = [
        scheme.name,
        "",
        "Document checklist:",
    ]

    if scheme.documents_required:
        for index, document in enumerate(
            scheme.documents_required, start=1
        ):
            lines.append(
                f"{index}. {document}"
            )
    else:
        lines.append(
            "Detailed document requirements "
            "abhi available nahi hain. "
            "Official authority se confirm karein."
        )

    lines.extend([
        "",
        "Additional documents ki zarurat "
        "business aur application type par "
        "depend kar sakti hai.",
    ])

    return "\n".join(lines)


def format_application_steps(
    scheme: Scheme,
) -> str:
    """Generate application instructions."""

    if scheme.status != "verified":
        return unavailable_reply(scheme.id)

    lines = [
        scheme.name,
        "",
        "Application steps:",
    ]

    if scheme.steps:
        for index, step in enumerate(
            scheme.steps, start=1
        ):
            lines.append(
                f"{index}. {step}"
            )
    else:
        lines.append(
            "Detailed application steps "
            "abhi available nahi hain. "
            "Official source check karein."
        )

    return "\n".join(lines)


def get_scheme_guidance(
    scheme_id: str,
    mode: str = "all",
) -> Guidance:
    """Return guidance for a verified scheme."""

    if mode not in {
        "all",
        "documents",
        "application",
    }:
        return Guidance(
            status="invalid_mode",
            reply=(
                "Kripya documents ya "
                "application select karein."
            ),
        )

    scheme = get_verified_scheme(scheme_id)

    if (
        scheme is None
        or scheme.status != "verified"
    ):
        return Guidance(
            status="unavailable",
            reply=unavailable_reply(scheme_id),
        )

    sections = []

    if mode in {"all", "documents"}:
        sections.append(
            format_documents(scheme)
        )

    if mode in {"all", "application"}:
        sections.append(
            format_application_steps(scheme)
        )

    sections.extend([
        f"Official source: {scheme.source.url}",

        "Application se pehle current "
        "requirements official authority "
        "se confirm karein.",

        "Yeh guidance approval ki "
        "guarantee nahi hai.",

        PRIVACY_NOTICE,
    ])

    return Guidance(
        status="available",
        reply="\n\n".join(sections),
    )
