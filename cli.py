
import argparse
import os
import sys
import time

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.logging_config import setup_logging
from bot.validators import validate_inputs
from bot.orders import place_order, get_usdt_balance, poll_order_status
from bot.client import BinanceClient

logger = setup_logging()

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"
DIM    = "\033[2m"


def c(text, *codes):
    return "".join(codes) + str(text) + RESET


def banner():
    print(c("""
╔══════════════════════════════════════════════╗
║     🤖  Binance Futures Testnet Bot          ║
║         USDT-M Perpetual Futures             ║
╚══════════════════════════════════════════════╝
""", CYAN, BOLD))


def divider(title=""):
    if title:
        pad = (48 - len(title) - 2) // 2
        print(c(f"\n{'─' * pad} {title} {'─' * pad}\n", DIM))
    else:
        print(c("─" * 50, DIM))


def prompt(label, hint=""):
    hint_str = c(f"  ({hint})", DIM) if hint else ""
    return input(c(f"  ▶  {label}{hint_str}: ", CYAN)).strip()


def choose(label, options):
    print(c(f"\n  {label}", BOLD))
    for i, opt in enumerate(options, 1):
        print(c(f"    [{i}]", YELLOW) + f"  {opt}")
    while True:
        raw = input(c("  ▶  Enter number: ", CYAN)).strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            chosen = options[int(raw) - 1]
            print(c(f"      ✔  {chosen}", GREEN))
            return chosen
        print(c(f"  ✘  Please enter a number between 1 and {len(options)}.", RED))


def confirm(summary):
    divider("ORDER SUMMARY")
    for key, val in summary.items():
        print(f"  {c(key + ':', BOLD):<28} {val}")
    divider()
    answer = input(c("\n  Confirm and place order? [y/N]: ", YELLOW)).strip().lower()
    return answer in ("y", "yes")


def print_error(msg):
    print(c(f"\n  ✘  {msg}\n", RED))


def print_warning(msg):
    print(c(f"\n  ⚠  {msg}\n", YELLOW))


def print_info(msg):
    print(c(f"  ℹ  {msg}", DIM))



def show_balance(client: BinanceClient) -> float:
    """Fetch and print USDT balance. Returns the balance value."""
    print(c("\n  Checking account balance...", DIM))
    balance = get_usdt_balance(client)
    if balance > 0:
        print(f"  {c('Available USDT Balance:', BOLD):<28} {c(f'{balance:,.4f} USDT', GREEN)}")
    else:
        print_warning("Could not retrieve balance or balance is 0.")
    return balance



def print_order_summary(symbol, side, order_type, quantity, price, stop_price):
    divider("ORDER REQUEST")
    print(f"  {c('Symbol:', BOLD):<28} {symbol}")
    print(f"  {c('Side:', BOLD):<28} {side}")
    print(f"  {c('Type:', BOLD):<28} {order_type}")
    print(f"  {c('Quantity:', BOLD):<28} {quantity}")
    if price:
        print(f"  {c('Price:', BOLD):<28} {price}")
    if stop_price:
        print(f"  {c('Stop Price:', BOLD):<28} {stop_price}")
    divider()


def print_response(response: dict, polled: bool = False):
    """Print the order response. polled=True adds a note that status was refreshed."""
    divider("ORDER RESPONSE" + (" (live status)" if polled else ""))
    avg_price = response.get("avgPrice", "0")
    status    = response.get("status", "N/A")

    if status == "FILLED":
        status_str = c(status, GREEN, BOLD)
    elif status in ("CANCELED", "REJECTED", "EXPIRED"):
        status_str = c(status, RED, BOLD)
    else:
        status_str = c(status, YELLOW)

    fields = {
        "Order ID":     response.get("orderId", "N/A"),
        "Symbol":       response.get("symbol", "N/A"),
        "Status":       status_str,
        "Side":         response.get("side", "N/A"),
        "Type":         response.get("type", "N/A"),
        "Orig Qty":     response.get("origQty", "N/A"),
        "Executed Qty": response.get("executedQty", "N/A"),
        "Avg Price":    avg_price if avg_price not in ("0", "0.00", "") else "N/A (pending fill)",
    }
    for key, val in fields.items():
        print(f"  {c(key + ':', BOLD):<28} {val}")
    divider()
    print(c("  ✅  Order placed successfully!\n", GREEN, BOLD))



def execute_order(symbol, side, order_type, quantity, price, stop_price, client):
    """
    1. Show balance and warn if low.
    2. Place the order.
    3. Poll for final status.
    4. Print result.
    """
    balance = show_balance(client)

    if order_type in ("MARKET", "LIMIT") and price:
        estimated_cost = quantity * price
        if balance > 0 and balance < estimated_cost:
            print_warning(
                f"Estimated order cost ~{estimated_cost:,.2f} USDT "
                f"may exceed available balance {balance:,.4f} USDT."
            )

    print_order_summary(symbol, side, order_type, quantity, price, stop_price)

    logger.info(
        "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )
    response = place_order(
        symbol=symbol, side=side, order_type=order_type,
        quantity=quantity, price=price, stop_price=stop_price,
        client=client,
    )

    order_id = response.get("orderId")
    initial_status = response.get("status", "")

    polled = False
    if order_id and initial_status not in ("FILLED", "CANCELED", "REJECTED", "EXPIRED"):
        print_info("Order accepted. Polling for final status...")
        response = poll_order_status(symbol=symbol, order_id=order_id, client=client)
        polled = True

    print_response(response, polled=polled)
    logger.info(
        "Order complete | orderId=%s finalStatus=%s executedQty=%s",
        order_id, response.get("status"), response.get("executedQty"),
    )
    return response



def interactive_mode():
    banner()
    print(c("  Interactive order entry — press Ctrl+C to exit at any time.\n", DIM))

    client = BinanceClient()

    while True:
        try:
            common = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "Other"]
            sym_choice = choose("Select symbol:", common)
            symbol = prompt("Enter symbol", "e.g. XRPUSDT").upper() if sym_choice == "Other" else sym_choice

            side = choose("Select side:", ["BUY", "SELL"])

            order_type = choose("Select order type:", ["MARKET", "LIMIT", "STOP (Stop-Limit)"])
            if order_type.startswith("STOP"):
                order_type = "STOP"

            while True:
                qty_str = prompt("Quantity", "e.g. 0.001")
                try:
                    quantity = float(qty_str)
                    if quantity <= 0:
                        raise ValueError
                    break
                except ValueError:
                    print_error("Quantity must be a positive number.")

            price = None
            stop_price = None

            if order_type in ("LIMIT", "STOP"):
                while True:
                    try:
                        price = float(prompt("Limit price", "e.g. 65000"))
                        if price <= 0:
                            raise ValueError
                        break
                    except ValueError:
                        print_error("Price must be a positive number.")

            if order_type == "STOP":
                while True:
                    try:
                        stop_price = float(prompt("Stop trigger price", "e.g. 64500"))
                        if stop_price <= 0:
                            raise ValueError
                        break
                    except ValueError:
                        print_error("Stop price must be a positive number.")

            errors = validate_inputs(symbol, side, order_type, quantity, price, stop_price)
            if errors:
                for err in errors:
                    print_error(err)
                    logger.warning("Validation error: %s", err)
                if input(c("\n  Try again? [Y/n]: ", YELLOW)).strip().lower() in ("n", "no"):
                    sys.exit(0)
                continue

            summary = {"Symbol": symbol, "Side": side, "Type": order_type, "Quantity": quantity}
            if price:
                summary["Price"] = price
            if stop_price:
                summary["Stop Price"] = stop_price

            if not confirm(summary):
                print(c("\n  Order cancelled.\n", YELLOW))
                if input(c("  Place another order? [Y/n]: ", CYAN)).strip().lower() in ("n", "no"):
                    break
                continue

            try:
                execute_order(symbol, side, order_type, quantity, price, stop_price, client)
            except Exception as exc:
                print_error(f"Order failed: {exc}")
                logger.error("Order failed: %s", exc, exc_info=True)

            if input(c("  Place another order? [Y/n]: ", CYAN)).strip().lower() in ("n", "no"):
                break

        except KeyboardInterrupt:
            print(c("\n\n  Exiting. Goodbye!\n", YELLOW))
            sys.exit(0)

    print(c("\n  Session ended. Check logs/trading_bot.log for full history.\n", DIM))



def build_parser():
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place orders on Binance Futures Testnet (USDT-M). Run with no flags for interactive mode.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Interactive mode (menus & prompts):
    python cli.py

  Market BUY:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit SELL:
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

  Stop-Limit BUY:
    python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 65000 --stop-price 64500
        """,
    )
    parser.add_argument("--symbol",     required=False, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",       required=False, choices=["BUY", "SELL"])
    parser.add_argument("--type",       required=False, choices=["MARKET", "LIMIT", "STOP"],
                        dest="order_type")
    parser.add_argument("--quantity",   required=False, type=float)
    parser.add_argument("--price",      required=False, type=float, default=None)
    parser.add_argument("--stop-price", required=False, type=float, default=None, dest="stop_price")
    return parser


def flag_mode(args):
    missing = [f for f, v in [
        ("--symbol",   args.symbol),
        ("--side",     args.side),
        ("--type",     args.order_type),
        ("--quantity", args.quantity),
    ] if v is None]
    if missing:
        print_error(f"Missing required flags: {', '.join(missing)}")
        print(c("  Tip: run  python cli.py  with no flags for interactive mode.\n", DIM))
        sys.exit(1)

    args.symbol = args.symbol.upper()

    errors = validate_inputs(args.symbol, args.side, args.order_type,
                             args.quantity, args.price, args.stop_price)
    if errors:
        for err in errors:
            print_error(f"Validation error: {err}")
            logger.warning("Validation error: %s", err)
        sys.exit(1)

    client = BinanceClient()

    try:
        execute_order(
            symbol=args.symbol, side=args.side, order_type=args.order_type,
            quantity=args.quantity, price=args.price, stop_price=args.stop_price,
            client=client,
        )
    except Exception as exc:
        print_error(f"Order failed: {exc}")
        logger.error("Order failed: %s", exc, exc_info=True)
        sys.exit(1)



def main():
    parser = build_parser()
    args = parser.parse_args()

    if all(v is None for v in [args.symbol, args.side, args.order_type, args.quantity]):
        interactive_mode()
    else:
        flag_mode(args)


if __name__ == "__main__":
    main()
