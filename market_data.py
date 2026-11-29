"""Fetch adjusted closes and Treasury yields for the notebook's fixed sample."""

import json
from io import BytesIO
from urllib.error import URLError
from urllib.request import Request, urlopen

import pandas as pd

from backtest import DATA_END, DATA_START, TICKERS, prepare_market_data

FRED_URL = (
    "https://fred.stlouisfed.org/graph/fredgraph.csv"
    "?id=DGS3MO&cosd=2008-12-01&coed=2025-12-31"
)


def _download(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=15) as response:
        return response.read()


def _adjusted_close(ticker):
    start = int(pd.Timestamp(DATA_START, tz="UTC").timestamp())
    end = int(pd.Timestamp(DATA_END, tz="UTC").timestamp())
    path = f"/v8/finance/chart/{ticker}?period1={start}&period2={end}&interval=1d"
    for host in ("query1", "query2"):
        try:
            payload = json.loads(_download(f"https://{host}.finance.yahoo.com{path}"))
            result = payload["chart"]["result"][0]
            adjusted = result["indicators"]["adjclose"][0]["adjclose"]
            sessions = pd.to_datetime(result["timestamp"], unit="s").normalize()
            return pd.Series(adjusted, index=sessions, name=ticker, dtype=float)
        except (URLError, OSError, ValueError, KeyError, IndexError, TypeError) as error:
            last_error = error
    raise ValueError(f"Could not retrieve adjusted closes for {ticker}.") from last_error


def fetch_market_data():
    closes = pd.concat([_adjusted_close(ticker) for ticker in TICKERS], axis=1)
    with urlopen(FRED_URL, timeout=20) as response:
        treasury = pd.read_csv(BytesIO(response.read()), index_col=0, parse_dates=True)["DGS3MO"]
    return prepare_market_data(closes, treasury)
