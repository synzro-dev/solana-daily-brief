#!/usr/bin/env python3
"""Fetch live CoinGecko data and write data.json for the static site.
Key is read from .env (COINGECKO_API_KEY) or the environment; never printed."""
import json, os, sys, urllib.request, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))

def load_key():
    k = os.environ.get("COINGECKO_API_KEY")
    if k: return k
    env = os.path.join(ROOT, ".env")
    if os.path.exists(env):
        for line in open(env):
            if line.startswith("COINGECKO_API_KEY="):
                return line.strip().split("=", 1)[1]
    sys.exit("COINGECKO_API_KEY not found in env or .env")

KEY = load_key()
BASE = "https://pro-api.coingecko.com/api/v3"

def get(path):
    req = urllib.request.Request(BASE + path, headers={
        "x-cg-pro-api-key": KEY, "accept": "application/json",
        "User-Agent": "solana-daily-brief/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    sol = get("/simple/price?ids=solana&vs_currencies=usd&include_24hr_change=true&include_market_cap=true")
    eco = get("/coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h")
    trending = get("/search/trending")
    glob = get("/global")
    coins = [{
        "id": c["id"], "symbol": c["symbol"].upper(), "name": c["name"],
        "image": c.get("image"), "price": c.get("current_price"),
        "change24h": c.get("price_change_percentage_24h"),
        "marketCap": c.get("market_cap"), "volume24h": c.get("total_volume"),
        "rank": c.get("market_cap_rank"),
    } for c in eco]
    movers = sorted([c for c in coins if c["change24h"] is not None],
                    key=lambda c: c["change24h"], reverse=True)
    data = {
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "CoinGecko Analyst API (pro-api.coingecko.com)",
        "sol": {"price": sol["solana"]["usd"],
                "change24h": sol["solana"].get("usd_24h_change"),
                "marketCap": sol["solana"].get("usd_market_cap")},
        "global": {"totalMarketCap": glob["data"]["total_market_cap"]["usd"],
                   "btcDominance": glob["data"]["market_cap_percentage"].get("btc"),
                   "mcapChange24h": glob["data"].get("market_cap_change_percentage_24h_usd")},
        "ecosystemTop": coins[:20],
        "gainers": movers[:8],
        "losers": movers[-8:][::-1],
        "trending": [{"id": t["item"]["id"], "name": t["item"]["name"],
                      "symbol": t["item"]["symbol"], "rank": t["item"].get("market_cap_rank"),
                      "thumb": t["item"].get("thumb")} for t in trending.get("coins", [])[:10]],
        "breadth": {"up": sum(1 for c in coins if (c["change24h"] or 0) > 0),
                    "down": sum(1 for c in coins if (c["change24h"] or 0) < 0),
                    "total": len(coins)},
    }
    with open(os.path.join(ROOT, "data.json"), "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"data.json written: SOL ${data['sol']['price']} ({data['sol']['change24h']:+.2f}%), "
          f"{len(coins)} ecosystem coins, {len(data['trending'])} trending")

if __name__ == "__main__":
    main()
