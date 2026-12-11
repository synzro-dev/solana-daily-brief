#!/usr/bin/env python3
"""Fetch live CoinGecko data, generate an AI-style bilingual daily brief,
and write data.json for the static site.
Key is read from .env (COINGECKO_API_KEY) or the environment; never printed."""
import json, os, sys, urllib.request, datetime, statistics

ROOT = os.path.dirname(os.path.abspath(__file__))
STABLES = {"USDT", "USDC", "USDS", "DAI", "PYUSD", "FDUSD", "TUSD", "USDE", "USDY", "EURC"}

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
        "User-Agent": "solana-daily-brief/2.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def downsample(prices, n=42):
    if len(prices) <= n: return [round(p, 4) for p in prices]
    step = (len(prices) - 1) / (n - 1)
    return [round(prices[round(i * step)], 4) for i in range(n)]

def fmt_pct(v): return f"{v:+.2f}%"
def fmt_usd(v):
    if v >= 1e12: return f"${v/1e12:.2f}T"
    if v >= 1e9: return f"${v/1e9:.2f}B"
    if v >= 1e6: return f"${v/1e6:.1f}M"
    return f"${v:,.2f}"

def ai_brief(sol, glob, coins, movers, breadth, trending, sol_7d_pct):
    """Rule+template analyst brief, bilingual, from real numbers only."""
    ch = sol["change24h"] or 0
    gm = glob["mcapChange24h"] or 0
    up, down, total = breadth["up"], breadth["down"], max(breadth["total"], 1)
    breadth_ratio = up / total
    nonstable = [c for c in coins if c["symbol"] not in STABLES and c["change24h"] is not None]
    median_ch = statistics.median([c["change24h"] for c in nonstable]) if nonstable else 0
    top_g = movers[0] if movers else None
    top_l = movers[-1] if movers else None
    alerts = [c for c in nonstable if abs(c["change24h"]) >= 10]
    eco_vol = sum(c["volume24h"] or 0 for c in nonstable)

    # Sentiment 0-100: SOL momentum + breadth + global backdrop + median alt move
    score = 50 + ch * 3.2 + (breadth_ratio - 0.5) * 44 + gm * 1.6 + median_ch * 1.2
    score = max(2, min(98, round(score)))
    if score >= 75: mood_zh, mood_en = "强势贪婪", "Risk-on / Greedy"
    elif score >= 60: mood_zh, mood_en = "偏多乐观", "Cautiously bullish"
    elif score >= 45: mood_zh, mood_en = "中性震荡", "Neutral / range-bound"
    elif score >= 30: mood_zh, mood_en = "偏空谨慎", "Cautiously bearish"
    else: mood_zh, mood_en = "恐慌避险", "Risk-off / Fearful"

    sol_dir_zh = "领涨" if ch > 1 else "小幅走高" if ch > 0 else "承压回落" if ch < -1 else "窄幅整理"
    sol_dir_en = "leading the tape higher" if ch > 1 else "edging higher" if ch > 0 else "under pressure" if ch < -1 else "consolidating"
    vs_global = ch - gm
    rel_zh = (f"跑赢大盘 {vs_global:+.2f} 个百分点，相对强势" if vs_global > 0.5 else
              f"跑输大盘 {abs(vs_global):.2f} 个百分点，资金更偏向防御" if vs_global < -0.5 else
              "与大盘基本同步")
    rel_en = (f"outperforming the broader market by {vs_global:+.2f}pp — relative strength" if vs_global > 0.5 else
              f"lagging the broader market by {abs(vs_global):.2f}pp — capital is defensive" if vs_global < -0.5 else
              "moving in line with the broader market")
    breadth_zh = ("上涨家数占优，赚钱效应扩散" if breadth_ratio > 0.55 else
                  "下跌家数占优，生态内部偏弱" if breadth_ratio < 0.45 else "涨跌家数接近，结构性行情")
    breadth_en = ("advancers dominate — gains are broadening" if breadth_ratio > 0.55 else
                  "decliners dominate — internals are weak" if breadth_ratio < 0.45 else
                  "advancers and decliners are balanced — a stock-picker's tape")

    trend_syms = "、".join(t["symbol"] for t in trending[:3])
    trend_syms_en = ", ".join(t["symbol"] for t in trending[:3])

    points_zh = [
        f"SOL 现报 {fmt_usd(sol['price'])}，24 小时 {fmt_pct(ch)}、7 天 {fmt_pct(sol_7d_pct)}，{sol_dir_zh}，{rel_zh}。",
        f"Solana 生态 Top 50 中 {up} 涨 {down} 跌（中位数 {fmt_pct(median_ch)}），{breadth_zh}；生态 24 小时成交额约 {fmt_usd(eco_vol)}。",
        (f"异动方面，{top_g['symbol']} 以 {fmt_pct(top_g['change24h'])} 领涨、{top_l['symbol']} 以 {fmt_pct(top_l['change24h'])} 领跌"
         f"{'，共 ' + str(len(alerts)) + ' 个代币单日波动超过 ±10%' if alerts else '，暂无单日波动超 ±10% 的代币'}；全网热搜靠前的是 {trend_syms}。"),
    ]
    points_en = [
        f"SOL trades at {fmt_usd(sol['price'])}, {fmt_pct(ch)} in 24h and {fmt_pct(sol_7d_pct)} over 7 days — {sol_dir_en}, {rel_en}.",
        f"Across the top 50 Solana-ecosystem tokens, {up} advanced and {down} declined (median {fmt_pct(median_ch)}); {breadth_en}. Ecosystem 24h volume is about {fmt_usd(eco_vol)}.",
        (f"{top_g['symbol']} leads gainers at {fmt_pct(top_g['change24h'])} while {top_l['symbol']} lags at {fmt_pct(top_l['change24h'])}"
         f"{'; ' + str(len(alerts)) + ' tokens moved more than ±10% today' if alerts else '; no token moved more than ±10% today'}. "
         f"Trending searches are led by {trend_syms_en}."),
    ]

    if alerts:
        a = max(alerts, key=lambda c: abs(c["change24h"]))
        move_zh = (f"今日最值得盯的是 {a['symbol']}（{a['name']}），24 小时 {fmt_pct(a['change24h'])}、成交额 {fmt_usd(a['volume24h'] or 0)}。"
                   + ("放量急涨后追高风险陡增，常见剧本是冲高回落洗盘。" if a["change24h"] > 0
                      else "急跌往往伴随杠杆清算，抄底前先等抛压衰竭、价格企稳。"))
        move_en = (f"The standout mover is {a['symbol']} ({a['name']}), {fmt_pct(a['change24h'])} in 24h on {fmt_usd(a['volume24h'] or 0)} volume. "
                   + ("Chasing vertical moves is where most losses happen — expect a shakeout." if a["change24h"] > 0
                      else "Sharp drops usually involve liquidations; wait for selling to exhaust before catching the knife."))
    else:
        move_zh = "今日生态内没有 ±10% 级别的异动，行情以跟随大盘为主，适合观察谁先放量突破。"
        move_en = "No ±10% moves inside the ecosystem today — the tape is following the broader market; watch for the first volume breakout."

    risk_zh = (f"风险提示：BTC 市占率 {glob['btcDominance']:.1f}%，"
               + ("资金仍向 BTC 集中，山寨币弹性受限；" if glob["btcDominance"] > 52 else "资金有向山寨扩散的迹象，但持续性待验证；")
               + f"加密总市值 24 小时 {fmt_pct(gm)}。情绪分 {score}/100（{mood_zh}），"
               + ("高位追涨需严格止损。" if score >= 70 else "低位恐慌时分批而非一把梭。" if score <= 30 else "仓位宜中性，等方向确认再加码。")
               + "本简报由数据规则自动生成，不构成投资建议。")
    risk_en = (f"Risk note: BTC dominance is {glob['btcDominance']:.1f}% — "
               + ("capital is still concentrated in BTC, capping altcoin beta; " if glob["btcDominance"] > 52 else "capital shows early signs of rotating into alts, durability unproven; ")
               + f"total crypto market cap is {fmt_pct(gm)} in 24h. Sentiment scores {score}/100 ({mood_en}); "
               + ("tighten stops if chasing strength." if score >= 70 else "scale in gradually rather than all at once in fear." if score <= 30 else "keep sizing neutral until direction confirms.")
               + " Auto-generated from market data; not financial advice.")

    headline_zh = f"情绪 {score} 分 · {mood_zh}：SOL {fmt_pct(ch)}，生态 {up} 涨 {down} 跌"
    headline_en = f"Sentiment {score}/100 · {mood_en}: SOL {fmt_pct(ch)}, ecosystem {up} up / {down} down"
    return {
        "sentimentScore": score, "moodZh": mood_zh, "moodEn": mood_en,
        "headlineZh": headline_zh, "headlineEn": headline_en,
        "pointsZh": points_zh, "pointsEn": points_en,
        "moverZh": move_zh, "moverEn": move_en,
        "riskZh": risk_zh, "riskEn": risk_en,
        "alertCount": len(alerts),
    }

def main():
    sol = get("/simple/price?ids=solana&vs_currencies=usd&include_24hr_change=true&include_market_cap=true")
    eco = get("/coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc"
              "&per_page=50&page=1&sparkline=true&price_change_percentage=24h,7d")
    chart = get("/coins/solana/market_chart?vs_currency=usd&days=7")
    trending = get("/search/trending")
    glob = get("/global")
    coins = [{
        "id": c["id"], "symbol": c["symbol"].upper(), "name": c["name"],
        "image": c.get("image"), "price": c.get("current_price"),
        "change24h": c.get("price_change_percentage_24h"),
        "change7d": c.get("price_change_percentage_7d_in_currency"),
        "marketCap": c.get("market_cap"), "volume24h": c.get("total_volume"),
        "rank": c.get("market_cap_rank"),
        "sparkline7d": downsample((c.get("sparkline_in_7d") or {}).get("price") or [], 36),
    } for c in eco]
    movers = sorted([c for c in coins if c["change24h"] is not None and c["symbol"] not in STABLES],
                    key=lambda c: c["change24h"], reverse=True)
    sol_prices = [p[1] for p in chart.get("prices", [])]
    sol_7d_pct = (sol_prices[-1] / sol_prices[0] - 1) * 100 if len(sol_prices) > 1 else 0
    breadth = {"up": sum(1 for c in coins if (c["change24h"] or 0) > 0),
               "down": sum(1 for c in coins if (c["change24h"] or 0) < 0),
               "total": len(coins)}
    sol_obj = {"price": sol["solana"]["usd"],
               "change24h": sol["solana"].get("usd_24h_change"),
               "change7d": sol_7d_pct,
               "marketCap": sol["solana"].get("usd_market_cap"),
               "sparkline7d": downsample(sol_prices, 56)}
    glob_obj = {"totalMarketCap": glob["data"]["total_market_cap"]["usd"],
                "btcDominance": glob["data"]["market_cap_percentage"].get("btc"),
                "mcapChange24h": glob["data"].get("market_cap_change_percentage_24h_usd")}
    trend = [{"id": t["item"]["id"], "name": t["item"]["name"],
              "symbol": t["item"]["symbol"], "rank": t["item"].get("market_cap_rank"),
              "thumb": t["item"].get("thumb")} for t in trending.get("coins", [])[:10]]
    alerts = sorted([c for c in movers if abs(c["change24h"]) >= 10],
                    key=lambda c: abs(c["change24h"]), reverse=True)
    # DEX trending pools on Solana via CoinGecko Onchain API (Analyst plan)
    dex_pools = []
    try:
        pools = get("/onchain/networks/solana/trending_pools?include=base_token,dex")
        inc = {(i["type"], i["id"]): i.get("attributes", {}) for i in pools.get("included", [])}
        for p in pools.get("data", [])[:10]:
            a = p.get("attributes", {}); rel = p.get("relationships", {})
            bt = inc.get(("token", (rel.get("base_token", {}).get("data") or {}).get("id")), {})
            dx = inc.get(("dex", (rel.get("dex", {}).get("data") or {}).get("id")), {})
            ch = a.get("price_change_percentage") or {}
            vol = a.get("volume_usd") or {}
            dex_pools.append({
                "name": a.get("name"), "dex": dx.get("name"),
                "price": float(a["base_token_price_usd"]) if a.get("base_token_price_usd") else None,
                "change24h": float(ch["h24"]) if ch.get("h24") is not None else None,
                "change1h": float(ch["h1"]) if ch.get("h1") is not None else None,
                "volume24h": float(vol["h24"]) if vol.get("h24") else None,
                "liquidity": float(a["reserve_in_usd"]) if a.get("reserve_in_usd") else None,
                "symbol": bt.get("symbol"), "image": bt.get("image_url"),
            })
    except Exception as e:
        print("onchain trending pools unavailable:", type(e).__name__)
    data = {
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "CoinGecko Analyst API (pro-api.coingecko.com)",
        "sol": sol_obj, "global": glob_obj,
        "ecosystemTop": [c for c in coins if c["symbol"] not in STABLES][:12],
        "gainers": movers[:8], "losers": movers[-8:][::-1],
        "alerts": alerts[:10], "dexPools": dex_pools,
        "allCoins": [c for c in coins if c["symbol"] not in STABLES],
        "trending": trend, "breadth": breadth,
        "ai_brief": ai_brief(sol_obj, glob_obj, coins, movers, breadth, trend, sol_7d_pct),
    }
    # Brief archive: one entry per UTC day, keep last 30 (history.json)
    hist_path = os.path.join(ROOT, "history.json")
    hist = []
    if os.path.exists(hist_path):
        try: hist = json.load(open(hist_path))
        except Exception: hist = []
    day = data["generatedAt"][:10]
    hist = [h for h in hist if h.get("date") != day]
    hist.append({"date": day, "solPrice": sol_obj["price"],
                 "solChange24h": sol_obj["change24h"],
                 "sentiment": data["ai_brief"]["sentimentScore"],
                 "moodZh": data["ai_brief"]["moodZh"],
                 "headlineZh": data["ai_brief"]["headlineZh"]})
    hist = sorted(hist, key=lambda h: h["date"])[-30:]
    with open(hist_path, "w") as f:
        json.dump(hist, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "data.json"), "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"data.json written: SOL ${sol_obj['price']} ({sol_obj['change24h']:+.2f}%, 7d {sol_7d_pct:+.2f}%), "
          f"sentiment {data['ai_brief']['sentimentScore']}/100, {len(alerts)} alerts, "
          f"{len(coins)} ecosystem coins, {len(trend)} trending")

if __name__ == "__main__":
    main()
