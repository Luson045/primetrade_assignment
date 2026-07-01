from __future__ import annotations
import argparse
import os
import sys
from pathlib import Path
from typing import Any
from bot.validators import ValidationError, validate_order_input
def load_dotenv() -> None:
    env_path = Path(".env")
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place Binance Futures Testnet MARKET and LIMIT orders.",
    )
    subparsers = parser.add_subparsers(dest="command")
    place = subparsers.add_parser("place", help="Place an order from command-line arguments.")
    place.add_argument("--symbol", required=True, help="USDT-M symbol, for example BTCUSDT.")
    place.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    place.add_argument("--type", required=True, choices=["MARKET", "LIMIT", "market", "limit"], dest="order_type")
    place.add_argument("--quantity", required=True, help="Order quantity, for example 0.001.")
    place.add_argument("--price", help="Required for LIMIT orders.")
    place.add_argument("--stop-loss", help="Optional stop-loss trigger price.")
    place.add_argument("--target", help="Optional take-profit trigger price.")
    subparsers.add_parser("interactive", help="Use a guided order ticket.")
    return parser
def ask(prompt: str, required: bool = True) -> str | None:
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value or None
        print("This value is required.")
def choose(prompt: str, options: list[str]) -> str:
    normalized = {option.lower(): option for option in options}
    while True:
        value = input(f"{prompt} ({'/'.join(options)}): ").strip().lower()
        if value in normalized:
            return normalized[value]
        print(f"Please choose one of: {', '.join(options)}.")
def collect_interactive_order() -> argparse.Namespace:
    print("\nBinance Futures Testnet Order Ticket")
    print("-----------------------------------")
    print("Credentials are read from .env or environment variables.")
    print("Leave stop loss/target blank if you do not want protective orders.\n")
    while True:
        symbol = ask("Symbol [BTCUSDT]: ", required=False) or "BTCUSDT"
        side = choose("Side", ["BUY", "SELL"])
        order_type = choose("Order type", ["MARKET", "LIMIT"])
        quantity = ask("Quantity: ")
        price = ask("Limit price: ") if order_type == "LIMIT" else None
        stop_loss = ask("Stop loss trigger price: ", required=False)
        target = ask("Target trigger price: ", required=False)
        try:
            validate_order_input(symbol, side, order_type, quantity, price, stop_loss, target)
        except ValidationError as exc:
            print(f"\nInvalid order: {exc}\nPlease try again.\n")
            continue
        return argparse.Namespace(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_loss=stop_loss,
            target=target,
        )

def print_order_summary(args: argparse.Namespace) -> None:
    print("\nOrder Request")
    print("-------------")
    print(f"Symbol     : {args.symbol.upper()}")
    print(f"Side       : {args.side.upper()}")
    print(f"Type       : {args.order_type.upper()}")
    print(f"Quantity   : {args.quantity}")
    if args.price:
        print(f"Price      : {args.price}")
    if args.stop_loss:
        print(f"Stop loss  : {args.stop_loss}")
    if args.target:
        print(f"Target     : {args.target}")

def order_line(order: dict[str, Any]) -> str:
    avg_price = order.get("avgPrice") or order.get("price") or "N/A"
    order_id = order.get("orderId") or order.get("algoId") or "N/A"
    order_type = order.get("type") or order.get("orderType") or "N/A"
    status = order.get("status") or order.get("algoStatus") or "N/A"
    executed_qty = order.get("executedQty") or order.get("quantity") or "N/A"
    return (
        f"id={order_id} | "
        f"type={order_type} | "
        f"status={status} | "
        f"qty={executed_qty} | "
        f"avgPrice={avg_price}"
    )

def print_order_response(result: dict[str, Any]) -> None:
    print("\nOrder Response")
    print("--------------")
    print("Primary      : " + order_line(result["primary_order"]))
    for index, protective_order in enumerate(result["protective_orders"], start=1):
        print(f"Protective {index}: " + order_line(protective_order))
    print("\nSuccess: order request completed.")

def execute_order(args: argparse.Namespace) -> int:
    from bot.client import BinanceAPIError
    from bot.orders import OrderService
    print_order_summary(args)
    confirm = input("\nSubmit this order to Binance Futures Testnet? [y/N]: ").strip().lower()
    if confirm != "y":
        print("Cancelled. No order was sent.")
        return 0
    try:
        result = OrderService().place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_loss=args.stop_loss,
            target=args.target,
        )
    except ValidationError as exc:
        print(f"\nFailure: {exc}")
        return 2
    except BinanceAPIError as exc:
        print(f"\nFailure: {exc}")
        print("See logs/trading_bot.log for request and response details.")
        return 1
    print_order_response(result)
    print("Log file: logs/trading_bot.log")
    return 0

def main() -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "place":
        return execute_order(args)
    if args.command == "interactive" or args.command is None:
        return execute_order(collect_interactive_order())
    parser.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
