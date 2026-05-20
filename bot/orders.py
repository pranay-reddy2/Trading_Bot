
import time
from typing import Any, Dict, Optional

from bot.client import BinanceClient
from bot.logging_config import setup_logging

logger = setup_logging().getChild("orders")

ORDER_ENDPOINT   = "/fapi/v1/order"
ACCOUNT_ENDPOINT = "/fapi/v2/account"

TERMINAL_STATUSES = {"FILLED", "CANCELED", "REJECTED", "EXPIRED"}



def get_usdt_balance(client: Optional[BinanceClient] = None) -> float:
    """
    Return the available USDT wallet balance from the futures account.
    Returns 0.0 on any error so callers can decide whether to abort.
    """
    if client is None:
        client = BinanceClient()
    try:
        data = client.get(ACCOUNT_ENDPOINT, signed=True)
        for asset in data.get("assets", []):
            if asset.get("asset") == "USDT":
                balance = float(asset.get("availableBalance", 0))
                logger.info("USDT available balance: %.4f", balance)
                return balance
        logger.warning("USDT not found in account assets.")
        return 0.0
    except Exception as exc:
        logger.error("Failed to fetch balance: %s", exc)
        return 0.0



def poll_order_status(
    symbol: str,
    order_id: int,
    client: Optional[BinanceClient] = None,
    max_attempts: int = 6,
    interval_seconds: float = 1.5,
) -> Dict[str, Any]:
    """
    Poll GET /fapi/v1/order until the order reaches a terminal status
    (FILLED, CANCELED, REJECTED, EXPIRED) or max_attempts is reached.

    Returns the latest order dict regardless of status.
    """
    if client is None:
        client = BinanceClient()

    last_response: Dict[str, Any] = {}

    for attempt in range(1, max_attempts + 1):
        try:
            resp = client.get(
                ORDER_ENDPOINT,
                params={"symbol": symbol, "orderId": order_id},
                signed=True,
            )
            status = resp.get("status", "UNKNOWN")
            logger.info(
                "Poll attempt %d/%d | orderId=%s status=%s",
                attempt, max_attempts, order_id, status,
            )
            last_response = resp

            if status in TERMINAL_STATUSES:
                return resp

        except Exception as exc:
            logger.warning("Poll attempt %d failed: %s", attempt, exc)

        if attempt < max_attempts:
            time.sleep(interval_seconds)

    logger.info(
        "Order %s still in status '%s' after %d polls.",
        order_id, last_response.get("status", "UNKNOWN"), max_attempts,
    )
    return last_response



def place_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    client: Optional[BinanceClient] = None,
) -> Dict[str, Any]:
    """
    Place an order on Binance Futures Testnet.

    Parameters
    ----------
    symbol      : e.g. "BTCUSDT"
    side        : "BUY" or "SELL"
    order_type  : "MARKET", "LIMIT", or "STOP"
    quantity    : order quantity in base asset units
    price       : limit price (required for LIMIT & STOP)
    stop_price  : stop trigger price (required for STOP)
    client      : optional pre-built BinanceClient (created fresh if omitted)

    Returns
    -------
    dict — raw Binance order response
    """
    if client is None:
        client = BinanceClient()

    params: Dict[str, Any] = {
        "symbol":   symbol,
        "side":     side,
        "type":     order_type,
        "quantity": _format_quantity(quantity),
    }

    if order_type == "MARKET":
        pass

    elif order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders.")
        params["price"]       = _format_price(price)
        params["timeInForce"] = "GTC"

    elif order_type == "STOP":
        if price is None or stop_price is None:
            raise ValueError("Both --price and --stop-price are required for STOP orders.")
        params["price"]       = _format_price(price)
        params["stopPrice"]   = _format_price(stop_price)
        params["timeInForce"] = "GTC"

    else:
        raise ValueError(f"Unsupported order type: {order_type}")

    logger.info("Placing %s %s order | params=%s", side, order_type, params)

    try:
        response = client.post(ORDER_ENDPOINT, params=params)
        logger.info(
            "Order accepted | orderId=%s status=%s executedQty=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
        )
        return response

    except Exception:
        logger.exception("Failed to place order | params=%s", params)
        raise



def _format_quantity(qty: float) -> str:
    """Return quantity as a string with up to 3 decimal places."""
    return f"{qty:.3f}".rstrip("0").rstrip(".")


def _format_price(price: float) -> str:
    """Return price as a string with up to 2 decimal places."""
    return f"{price:.2f}"
