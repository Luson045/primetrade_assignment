# Binance Futures Testnet Trading Bot

A small Python trading bot for Binance USDT-M Futures Testnet. It places MARKET and LIMIT orders, supports BUY/SELL, logs API activity, validates CLI input, and can optionally add stop-loss and target protective orders.

## Project Structure

```text
.
├── bot/
│   ├── __init__.py
│   ├── client.py
│   ├── orders.py
│   ├── validators.py
│   └── logging_config.py
├── cli.py
├── ui.html
├── logs/
│   ├── market_order_sample.log
│   └── limit_order_sample.log
├── README.md
├── requirements.txt
└── .env.example
```

## Setup

1. Create and activate a Binance Futures Testnet account.
2. Generate testnet API credentials.
3. Create a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Create `.env` from `.env.example`:

```bash
copy .env.example .env
```

6. Put your testnet credentials in `.env`:

```text
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

## CLI Examples

Interactive mode:

```bash
python cli.py interactive
```

Market order:

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Limit order:

```bash
python cli.py place --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

Market order with stop loss and target:

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --stop-loss 58000 --target 65000
```

For a BUY entry, stop-loss and target orders are submitted as SELL protective orders. For a SELL entry, they are submitted as BUY protective orders.

## Lightweight UI

Open `ui.html` in a browser and submit the order form with Binance Futures Testnet credentials.

The UI is a single file and uses browser-native HMAC signing. It does not store credentials. If a browser blocks the direct request because of local security or CORS policy, use the CLI.

## Logging

Runtime logs are written to:

```text
logs/trading_bot.log
```
