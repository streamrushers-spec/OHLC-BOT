from flask import Flask, render_template, request
import yfinance as yf

app = Flask(__name__)

MAX_RISK_PERCENT = 1.0
DEFAULT_LEVERAGE = 3


# ================= SYMBOL NORMALIZATION =================
def normalize_symbol(symbol):
    symbol = symbol.strip().upper()
    if symbol == "BTC":
        return "BTC-USD"
    if symbol == "ETH":
        return "ETH-USD"
    return symbol


# ================= LIVE OHLC FETCH =================
def fetch_ohlc(symbol, timeframe):
    data = yf.download(
        symbol,
        period="5d",
        interval=timeframe,
        progress=False
    )

    if data.empty or len(data) < 10:
        raise ValueError("Not enough live market data")

    return data


# ================= MARKET ANALYSIS =================
def analyze_market(symbol, timeframe, strictness):
    df = fetch_ohlc(symbol, timeframe)

    last = df.iloc[-1]
    prev = df.iloc[-2]

    close = float(last["Close"])
    prev_close = float(prev["Close"])
    high = float(last["High"])
    low = float(last["Low"])

    # Direction logic (momentum-based)
    if close > prev_close:
        side = "LONG"
        entry = round(close, 2)
        stop = round(low, 2)
        target = round(entry + (entry - stop) * 2, 2)
    else:
        side = "SHORT"
        entry = round(close, 2)
        stop = round(high, 2)
        target = round(entry - (stop - entry) * 2, 2)

    risk = abs(entry - stop)
    reward = abs(target - entry)

    if risk == 0:
        return {
            "decision": "NO TRADE",
            "reason": "Invalid candle structure"
        }

    rr = round(reward / risk, 2)

    # Strictness logic
    min_rr = 1.2 + (strictness / 100)

    if rr < min_rr:
        return {
            "decision": "NO TRADE",
            "reason": f"RR {rr} below strictness threshold ({min_rr:.2f})"
        }

    return {
        "decision": "TAKE TRADE",
        "side": side,
        "entry": entry,
        "stop": stop,
        "target": target,
        "rr": rr,
        "leverage": DEFAULT_LEVERAGE
    }


# ================= ROUTE =================
@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    strictness = 60

    if request.method == "POST":
        try:
            symbol = normalize_symbol(request.form["symbol"])
            timeframe = request.form["timeframe"]
            balance = float(request.form["balance"])
            risk = float(request.form["risk"])
            strictness = int(request.form["strictness"])

            if risk > MAX_RISK_PERCENT:
                result = {
                    "decision": "NO TRADE",
                    "reason": "Risk exceeds 1% maximum"
                }
            else:
                result = analyze_market(symbol, timeframe, strictness)

        except Exception as e:
            result = {
                "decision": "NO TRADE",
                "reason": str(e)
            }

    return render_template(
        "index.html",
        result=result,
        strictness=strictness
    )

    import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

