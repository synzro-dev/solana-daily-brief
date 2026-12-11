# Solana Daily Brief

A daily Solana ecosystem briefing dashboard powered by the **CoinGecko API**,
built for the **Long Tail** hackathon (CoinGecko × Superteam Earn).

**Live demo:** https://synzro-dev.github.io/solana-daily-brief/ *(after Pages deploy)*

## What it shows
- **SOL price** with 24h change and market cap
- **Global snapshot**: total crypto market cap, BTC dominance
- **Ecosystem breadth**: advancers vs decliners across the top 50 Solana-ecosystem tokens
- **Trending coins** (CoinGecko search trending)
- **Solana ecosystem top tokens** by market cap (price, 24h %, market cap, volume)
- **Top gainers / losers** (24h) within the Solana ecosystem

## How it works
Static site + build-time data snapshot, so the API key never reaches the browser:

1. `build.py` calls the CoinGecko Analyst API (`pro-api.coingecko.com`, header `x-cg-pro-api-key`):
   - `GET /simple/price?ids=solana&include_24hr_change=true`
   - `GET /coins/markets?category=solana-ecosystem&order=market_cap_desc`
   - `GET /search/trending`
   - `GET /global`
2. It writes `data.json` (committed snapshot).
3. `index.html` renders `data.json` client-side. No key in the page, no server needed.

## Run locally
```bash
cp .env.example .env   # put your CoinGecko key in .env (never commit it)
python3 build.py       # refresh data.json with live data
python3 -m http.server 8000
# open http://localhost:8000
```

## Deploy (GitHub Pages)
Upload `index.html`, `data.json`, `build.py`, `README.md`, `.env.example`, `.gitignore`
to the repo root, enable Pages (Deploy from branch: `main` / root).
Re-run `build.py` and commit the refreshed `data.json` to update the brief.

## Security
The API key lives only in `.env` (git-ignored, chmod 600) and is read from the
environment by `build.py`. It is never printed, embedded in the page, or committed.

Built by [@synzro-dev](https://superteam.fun/earn/t/synzro-dev) for Long Tail.

## v2 features
- **AI Daily Brief**: `build.py` generates a bilingual (中文/EN) analyst-style brief in `data.json` → `ai_brief`: sentiment score 0–100 (SOL momentum + ecosystem breadth + global backdrop + median alt move), 3 key points, mover interpretation, risk note. Rule/template-based on live numbers only.
- **Mover alerts**: ecosystem tokens moving ±10% in 24h highlighted (`alerts`).
- **Visuals**: light glassmorphism, gradient glows, SOL 7-day sparkline (`/coins/solana/market_chart`), per-token 7d sparklines (`sparkline=true`), breadth donut, count-up numbers, entrance animations.
- **Share card**: one-click canvas-rendered PNG (SOL price, sentiment, top movers, date).

## v3 highlights
- **DEX Trending Pools** via CoinGecko Onchain API (`/onchain/networks/solana/trending_pools`): live Solana DEX pools with liquidity, volume, 1h/24h change.
- **Ecosystem heatmap** (market-cap sized, 24h color), **token search + sorting** (mcap/gainers/losers/volume) and a **watchlist** (localStorage stars).
- **Share to X / Telegram** with a pre-written brief, plus the PNG share card.
- **Brief archive** (`history.json`, one entry per day, last 30) and **dark/light toggle** (light by default).
- **PWA**: installable via `manifest.json` + `sw.js` offline cache.
- Every figure cites its CoinGecko endpoint in the footer.
