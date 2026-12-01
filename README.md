# Telegram UPI Shop Bot (India — Free Auto-Verify)

Ready-to-deploy Python Telegram Shop Bot with **automatic UPI payment verification** using **[SR King FamPay Gateway](https://fampaygateway.lovable.app)**.

### Features
- **₹0 platform fees** — payments go straight to your FamPay UPI ID
- **Idempotent SQLite fulfillment** — prevents duplicate deliveries on retries
- **Background auto-verification** — delivers even if the buyer closes the payment page

### Setup (2 Minutes)
1. Get your free gateway code at [https://fampaygateway.lovable.app/dashboard](https://fampaygateway.lovable.app/dashboard).
2. Copy `.env.example` to `.env` and fill in `TELEGRAM_BOT_TOKEN`, `FAMPAY_GATEWAY_CODE`, and `BOT_USERNAME`.
3. Install & run:
```bash
pip install -r requirements.txt
python bot.py
```
