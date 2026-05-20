

from typing import List, Optional


VALID_SIDES      = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}

KNOWN_SYMBOLS = {
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "DOTUSDT", "MATICUSDT",
}


def validate_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float],
    stop_price: Optional[float],
) -> List[str]:
   
    errors: List[str] = []

    if not symbol:
        errors.append("Symbol cannot be empty.")
    elif not symbol.endswith("USDT"):
        errors.append(f"Symbol '{symbol}' does not end with USDT. Only USDT-M futures are supported.")
    elif symbol not in KNOWN_SYMBOLS:
        pass  

    if side not in VALID_SIDES:
        errors.append(f"Side must be one of {VALID_SIDES}, got '{side}'.")

    if order_type not in VALID_ORDER_TYPES:
        errors.append(f"Order type must be one of {VALID_ORDER_TYPES}, got '{order_type}'.")

    if quantity is None:
        errors.append("Quantity is required.")
    elif quantity <= 0:
        errors.append(f"Quantity must be greater than 0, got {quantity}.")

    if order_type == "LIMIT":
        if price is None:
            errors.append("--price is required for LIMIT orders.")
        elif price <= 0:
            errors.append(f"Price must be greater than 0, got {price}.")

    if order_type == "STOP":
        if price is None:
            errors.append("--price (limit price) is required for STOP orders.")
        elif price <= 0:
            errors.append(f"Price must be greater than 0, got {price}.")

        if stop_price is None:
            errors.append("--stop-price is required for STOP orders.")
        elif stop_price <= 0:
            errors.append(f"Stop price must be greater than 0, got {stop_price}.")

    if order_type == "STOP" and price is not None and stop_price is not None and price > 0 and stop_price > 0:
        if side == "BUY" and stop_price >= price:
            errors.append(
                f"For a BUY STOP order, stop_price ({stop_price}) should be below limit price ({price})."
            )
        if side == "SELL" and stop_price <= price:
            errors.append(
                f"For a SELL STOP order, stop_price ({stop_price}) should be above limit price ({price})."
            )

    return errors
