
import re

from .models import Scheme
from .loader import load_schemes


def search(
    query: str,
    include_drafts: bool = False,
) -> list[Scheme]:
    """Search schemes using keywords."""

    query = query.strip().lower()

    if not query:
        return []

    keywords = set(re.findall(r"\w+", query))

    if not keywords:
        return []

    results = []

    for scheme in load_schemes(
        include_drafts=include_drafts
    ):
        searchable_text = " ".join([
            scheme.id,
            scheme.name,
            scheme.category,
            scheme.summary_simple,
            *scheme.eligibility,
            *scheme.benefits,
            *scheme.documents_required,
            *scheme.steps,
        ]).lower()

        words = set(
            re.findall(r"\w+", searchable_text)
        )

        score = len(keywords & words)

        if query in searchable_text:
            score += 3

        if query == scheme.id.lower():
            score += 10

        if score > 0:
            results.append((score, scheme))

    results.sort(
        key=lambda item: (-item[0], item[1].id)
    )

    return [scheme for _, scheme in results]
