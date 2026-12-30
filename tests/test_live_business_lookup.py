
from packages.db.ledger.businesses import (
    get_founder_by_phone,
    get_founder_businesses,
)

TEST_PHONE = "9999999999"


def test_get_founder_by_phone():
    founder = get_founder_by_phone(TEST_PHONE)

    assert founder is not None
    assert str(founder[0]) == "ef7a9c2b-7045-448f-93c8-3a23616bf4fe"
    assert founder[1] == "Saathi Test Founder"


def test_get_founder_businesses():
    founder = get_founder_by_phone(TEST_PHONE)

    assert founder is not None

    businesses = get_founder_businesses(founder[0])

    assert len(businesses) >= 1
    assert any(
        business[1] == "Saathi Test Store"
        for business in businesses
    )
