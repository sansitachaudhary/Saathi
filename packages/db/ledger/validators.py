
from datetime import date
from decimal import Decimal, InvalidOperation


def _to_decimal(value, field_name):
    """Convert a value to Decimal and reject invalid numbers."""

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")

    if not result.is_finite():
        raise ValueError(f"{field_name} must be finite.")

    return result


def _validate_numeric_precision(value, max_integer_digits, field_name):
    """Enforce two decimal places and database precision."""

    if value != value.quantize(Decimal("0.01")):
        raise ValueError(
            f"{field_name} cannot have more than 2 decimal places."
        )

    maximum = Decimal(10) ** max_integer_digits

    if abs(value) >= maximum:
        raise ValueError(f"{field_name} exceeds the maximum allowed value.")

    return value


def validate_transaction_type(transaction_type: str) -> str:
    if not isinstance(transaction_type, str):
        raise ValueError("Transaction type must be text.")

    transaction_type = transaction_type.strip().lower()

    if transaction_type not in ("income", "expense"):
        raise ValueError("Transaction type must be income or expense.")

    return transaction_type


def validate_amount(amount) -> Decimal:
    """Validate amount for NUMERIC(14,2)."""

    amount = _to_decimal(amount, "Amount")

    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    return _validate_numeric_precision(amount, 12, "Amount")


def validate_quantity(quantity):
    """Validate quantity for NUMERIC(12,2)."""

    if quantity is None:
        return None

    quantity = _to_decimal(quantity, "Quantity")

    if quantity < 0:
        raise ValueError("Quantity cannot be negative.")

    return _validate_numeric_precision(quantity, 10, "Quantity")


def validate_description(description):
    if description is None:
        return None

    if not isinstance(description, str):
        raise ValueError("Description must be text.")

    description = description.strip()

    if len(description) > 2000:
        raise ValueError("Description cannot exceed 2000 characters.")

    return description or None


def validate_transaction_date(transaction_date):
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
