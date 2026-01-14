from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv('BINGX_APIKEY')
API_SECRET = os.getenv('BINGX_SECRET')

# 之後的程式碼就可以使用 API_KEY 和 API_SECRET 了
import os
import ccxt
import pandas as pd

# ========= 交易參數 =========
SYMBOL = 'BTC/USDT'
TIMEFRAME = '5m'
LEVERAGE = 35

RISK_PCT = 0.06     # 每單用帳戶 6%
TP_PCT = 0.02       # 止盈 2%
SL_PCT = 0.01       # 止損 1%

DRY_RUN = False     # False = 實盤下單，True = 模擬模式

# ========= API =========
API_KEY = os.getenv('BINGX_APIKEY')
API_SECRET = os.getenv('BINGX_SECRET')

if not API_KEY or not API_SECRET:
    raise Exception("找不到 BingX API 金鑰，請確認環境變數")

exchange = ccxt.bingx({
    'apiKey': API_KEY,
    'secret': API_SECRET,
    'enableRateLimit': True,
})

# ========= 工具函式 =========
def get_balance():
    """取得 USDT 可用餘額"""
    bal = exchange.fetch_balance()
    return float(bal['free']['USDT'])

def get_price():
    """取得最新價格"""
    return float(exchange.fetch_ticker(SYMBOL)['last'])

# ========= 策略（簡單示範） =========
def simple_strategy():
    """簡單均線策略"""
    ohlcv = exchange.fetch_ohlcv(SYMBOL, TIMEFRAME, limit=50)
    df = pd.DataFrame(ohlcv, columns=['t','o','h','l','c','v'])
    ma = df['c'].mean()
    price = df['c'].iloc[-1]

    if price > ma:
        return 'buy'
    return None

# ========= 下單 + 止損止盈 =========
def place_order(side):
    balance = get_balance()
    price = get_price()

    position_usdt = balance * RISK_PCT
    amount = position_usdt / price

    tp_price = price * (1 + TP_PCT)
    sl_price = price * (1 - SL_PCT)

    print(f"""
===== 下單訊息 =====
方向: {side}
價格: {price}
數量: {amount}
止盈: {tp_price}
止損: {sl_price}
=================
""")

    if DRY_RUN:
        print("模擬模式，未實盤下單")
        return

    # 市價下單
    order = exchange.create_market_order(
        SYMBOL,
        side,
        amount,
        params={'leverage': LEVERAGE}
    )

    # 平倉方向
    close_side = 'sell' if side == 'buy' else 'buy'

    # 掛止盈單
    exchange.create_order(
        SYMBOL,
        'TAKE_PROFIT_MARKET',
        close_side,
        amount,
        None,
        {
            'stopPrice': tp_price,
            'reduceOnly': True
        }
    )

    # 掛止損單
    exchange.create_order(
        SYMBOL,
        'STOP_MARKET',
        close_side,
        amount,
        None,
        {
            'stopPrice': sl_price,
            'reduceOnly': True
        }
    )

    print("✅ 已實盤下單 + 掛好止損止盈")

# ========= 主程式 =========
def main():
    signal = simple_strategy()
    if signal:
        place_order(signal)
    else:
        print("沒有交易訊號")

if __name__ == '__main__':
    main()
