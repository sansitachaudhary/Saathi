
from packages.db.ledger.businesses import get_default_business

TEST_PHONE = "9999999999"


def test_default_business_selection():
    result = get_default_business(TEST_PHONE)

    assert result["status"] == "selected"
    assert result["founder"][1] == "Saathi Test Founder"
    assert result["business"][1] == "Saathi Test Store"

    print("Selected business:", result["business"][1])
