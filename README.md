# 🤖 Binance Futures Testnet Trading Bot

A clean, production-style Python CLI application that places **Market**, **Limit**, and **Stop-Limit** orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## ✨ Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP (Stop-Limit) |
| Sides | BUY and SELL |
| Validation | Symbol, side, type, quantity, price, logical cross-checks |
| Logging | Rotating file log (`logs/trading_bot.log`) + console output |
| Error handling | API errors, network failures, invalid input — all caught and reported clearly |
| Credentials | Via `.env` file or environment variables — never hardcoded |
| Structure | Separate client / orders / validators / logging / CLI layers |

---

## 🗂 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level signed HTTP client for Binance REST API
│   ├── orders.py          # Order placement logic
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Rotating file + console logging setup
├── logs/                  # Auto-created; contains trading_bot.log
├── cli.py                 # CLI entry point (argparse)
├── .env.example           # Credential template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with GitHub (no real money involved)
3. Click your avatar → **API Key** → Generate a key pair
4. Copy your **API Key** and **Secret Key**

---

### 2. Clone & Install

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot

# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

### 3. Configure Credentials

```bash
# Copy the template
cp .env.example .env

# Open .env and fill in your testnet keys
# BINANCE_TESTNET_API_KEY=your_key_here
# BINANCE_TESTNET_API_SECRET=your_secret_here
```

> ⚠️ **Never commit `.env` to git.** It is already in `.gitignore`.

---

## 🚀 Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type MARKET|LIMIT|STOP --quantity QTY [--price PRICE] [--stop-price STOP_PRICE]
```

### Examples

#### ✅ Market BUY
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### ✅ Market SELL
```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

#### ✅ Limit BUY
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

#### ✅ Limit SELL
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500
```

#### ✅ Stop-Limit BUY (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 65000 --stop-price 64500
```

#### ✅ Stop-Limit SELL
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 59000 --stop-price 59500
```

---

## 📋 Sample Output

```
==================================================
         ORDER REQUEST SUMMARY
==================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
==================================================

==================================================
         ORDER RESPONSE
==================================================
  Order ID     : 3426789123
  Symbol       : BTCUSDT
  Status       : FILLED
  Side         : BUY
  Type         : MARKET
  Orig Qty     : 0.001
  Executed Qty : 0.001
  Avg Price    : 64312.50
==================================================

✅  Order placed successfully!
```

---

## 📝 Log File

Logs are written to `logs/trading_bot.log` automatically. Each entry includes timestamp, level, module, and message.

```
2024-01-15 10:23:45 | INFO     | trading_bot.orders | Placing BUY MARKET order | params={'symbol': 'BTCUSDT', ...}
2024-01-15 10:23:46 | INFO     | trading_bot.client | POST /fapi/v1/order params={...}
2024-01-15 10:23:46 | DEBUG    | trading_bot.client | HTTP 200 https://testnet.binancefuture.com/fapi/v1/order
2024-01-15 10:23:46 | INFO     | trading_bot.orders | Order accepted | orderId=3426789123 status=FILLED executedQty=0.001
```

---

## 🔍 Validation Examples

```bash
# Missing price for LIMIT order
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001
❌  Validation error: --price is required for LIMIT orders.

# Invalid side
python cli.py --symbol BTCUSDT --side LONG --type MARKET --quantity 0.001
error: argument --side: invalid choice: 'LONG' (choose from 'BUY', 'SELL')

# Zero quantity
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0
❌  Validation error: Quantity must be greater than 0, got 0.0.
```

---

## ⚙️ Assumptions

- Only **USDT-M** (USDT-margined) Futures are supported.
- The testnet base URL is hardcoded as `https://testnet.binancefuture.com`.
- `timeInForce=GTC` (Good Till Cancelled) is used for all LIMIT and STOP orders.
- Quantity precision is 3 decimal places; price precision is 2 decimal places. If Binance rejects a pair for precision, adjust in `orders.py`.
- Testnet occasionally resets balances; if you get `insufficient balance` errors, visit the testnet site to claim more test USDT.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for Binance REST API |
| `python-dotenv` | Loads `.env` credentials automatically |

---

## 🏗 Architecture

```
cli.py (argparse)
  │  validates with validators.py
  └─► orders.py (place_order)
        └─► client.py (BinanceClient.post)
              └─► Binance Futures Testnet API
```

All layers log to the same `trading_bot` logger hierarchy, which is configured once in `logging_config.py`.
