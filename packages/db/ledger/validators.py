
from datetime import date
from decimal import Decimal, InvalidOperation


def validate_transaction_type(transaction_type: str) -> str:
    """Check whether transaction type is income or expense."""

    if not isinstance(transaction_type, str):
        raise ValueError("Transaction type must be text.")

    transaction_type = transaction_type.strip().lower()

    if transaction_type not in ("income", "expense"):
        raise ValueError("Transaction type must be income or expense.")

    return transaction_type


def validate_amount(amount) -> Decimal:
    """Check that transaction amount is a valid positive number."""

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Amount must be a valid number.")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    return amount


def validate_quantity(quantity):
    """Check that quantity is zero or a positive number."""

    if quantity is None:
        return None

    try:
        quantity = Decimal(str(quantity))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Quantity must be a valid number.")

    if not quantity.is_finite() or quantity < 0:
        raise ValueError("Quantity cannot be negative.")

    return quantity


def validate_description(description):
    """Validate optional transaction description."""

    if description is None:
        return None

    if not isinstance(description, str):
        raise ValueError("Description must be text.")

    description = description.strip()

    if len(description) > 2000:
        raise ValueError("Description cannot exceed 2000 characters.")

    return description or None


def validate_transaction_date(transaction_date):
    """Validate transaction date."""

    if transaction_date is None:
        return date.today()

    if isinstance(transaction_date, date):
        return transaction_date

    if isinstance(transaction_date, str):
        try:
            return date.fromisoformat(transaction_date)
        except ValueError:
            raise ValueError("Date must use YYYY-MM-DD format.")

    raise ValueError("Invalid transaction date.")


def validate_transaction(data: dict) -> dict:
    """Validate all transaction fields together."""

    if not isinstance(data, dict):
        raise ValueError("Transaction data must be a dictionary.")

    return {
        "transaction_type": validate_transaction_type(
            data.get("transaction_type")
        ),
        "amount": validate_amount(data.get("amount")),
        "quantity": validate_quantity(data.get("quantity")),
        "description": validate_description(data.get("description")),
        "transaction_date": validate_transaction_date(
            data.get("transaction_date")
        ),
    }
