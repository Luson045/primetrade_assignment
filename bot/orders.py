from __future__ import annotations
from typing import Any
from .client import BinanceClient
from .validators import validate_order_input

def opposite_side(side: str) -> str:
    return "SELL" if side == "BUY" else "BUY"
class OrderService:
    def __init__(self, client: BinanceClient | None = None) -> None:
        self.client = client or BinanceClient()

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        stop_loss: str | None = None,
        target: str | None = None,
    ) -> dict[str, Any]:
        data = validate_order_input(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_loss=stop_loss,
            target=target,
        )

        primary_params: dict[str, Any] = {
            "symbol": data["symbol"],
            "side": data["side"],
            "type": data["order_type"],
            "quantity": data["quantity"],
            "newOrderRespType": "RESULT",
        }
        if data["order_type"] == "LIMIT":
            primary_params["price"] = data["price"]
            primary_params["timeInForce"] = "GTC"

        primary_order = self.client.place_order(**primary_params)
        protective_orders: list[dict[str, Any]] = []

        exit_side = opposite_side(str(data["side"]))
        if data["stop_loss"]:
            protective_orders.append(
                self.client.place_algo_order(
                    algoType="CONDITIONAL",
                    symbol=data["symbol"],
                    side=exit_side,
                    type="STOP_MARKET",
                    quantity=data["quantity"],
                    triggerPrice=data["stop_loss"],
                    reduceOnly="true",
                    workingType="MARK_PRICE",
                    newOrderRespType="RESULT",
                )
            )
        if data["target"]:
            protective_orders.append(
                self.client.place_algo_order(
                    algoType="CONDITIONAL",
                    symbol=data["symbol"],
                    side=exit_side,
                    type="TAKE_PROFIT_MARKET",
                    quantity=data["quantity"],
                    triggerPrice=data["target"],
                    reduceOnly="true",
                    workingType="MARK_PRICE",
                    newOrderRespType="RESULT",
                )
            )
        return {
            "request": data,
            "primary_order": primary_order,
            "protective_orders": protective_orders,
        }
