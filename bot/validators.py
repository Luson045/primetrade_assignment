from __future__ import annotations
from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}

class ValidationError(ValueError):
    """User input is invalid."""

def normalize_symbol(symbol: str) -> str:
    symbol = (symbol or "").strip().upper()
    if not symbol:
        raise ValidationError("Symbol is required, for example BTCUSDT.")
    if not symbol.endswith("USDT"):
        raise ValidationError("Only USDT-M futures symbols are supported, for example BTCUSDT.")
    if not symbol.replace("USDT", "").isalnum():
        raise ValidationError("Symbol must contain only letters/numbers, for example BTCUSDT.")
    return symbol

def normalize_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError("Side must be BUY or SELL.")
    return side

def normalize_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError("Order type must be MARKET or LIMIT.")
    return order_type

def positive_decimal(value: str | float | int | None, field_name: str) -> str:
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} is required.")
    try:
        decimal_value = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValidationError(f"{field_name} must be a number.") from exc
    if decimal_value <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return format(decimal_value.normalize(), "f")

def optional_positive_decimal(value: str | float | int | None, field_name: str) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    return positive_decimal(value, field_name)

def validate_order_input(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_loss: str | None = None,
    target: str | None = None,
) -> dict[str, str | None]:
    normalized_type = normalize_order_type(order_type)
    normalized_price = optional_positive_decimal(price, "Price")

    if normalized_type == "LIMIT" and normalized_price is None:
        raise ValidationError("Price is required for LIMIT orders.")
    if normalized_type == "MARKET" and normalized_price is not None:
        raise ValidationError("Price need not be provided for MARKET orders.")

    return {
        "symbol": normalize_symbol(symbol),
        "side": normalize_side(side),
        "order_type": normalized_type,
        "quantity": positive_decimal(quantity, "Quantity"),
        "price": normalized_price,
        "stop_loss": optional_positive_decimal(stop_loss, "Stop loss"),
        "target": optional_positive_decimal(target, "Target"),
    }

