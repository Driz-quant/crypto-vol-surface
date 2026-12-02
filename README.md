# Crypto Volatility Surface

Live BTC options analytics built on Deribit's public API (no API key needed).
It builds an implied volatility surface, tracks the term structure, and
implements Black-Scholes pricing from scratch, checked against real market prices.

## Volatility surface

Implied volatility across strike (as log-moneyness) and time to expiry.
The skew is visible: downside puts cost more than upside calls, and
short-dated options react more than long-dated ones.

![BTC implied volatility surface]

## Black-Scholes pricing and Greeks

Price, delta, gamma, vega and theta for a sample call option, plus a
comparison of the model price against a live Deribit option.

![Black-Scholes dashboard]

## Term structure

At-the-money implied volatility across expiries.

![ATM term structure]

## What's inside

| Script | What it does |
|---|---|
| `vol_surface.py` | Fetches the live options chain, plots implied volatility smiles and a 3D volatility surface |
| `snapshot_saver.py` | Saves the raw options chain to a timestamped CSV in `snapshots/` |
| `term_structure.py` | Plots at-the-money implied volatility across expiries |
| `black_scholes.py` | Black-Scholes pricing, Greeks, an implied volatility solver, and a comparison against a live Deribit option |

## Setup

```
pip install -r requirements.txt
```

## Usage

```
python vol_surface.py       # 3D surface, then smile plot
python term_structure.py    # ATM term structure
python black_scholes.py     # pricing demo + Greeks dashboard
python snapshot_saver.py    # save one snapshot of the options chain
```

Close each chart window to move on to the next one.

## How it works

- **Data:** Deribit's public `get_book_summary_by_currency` endpoint returns every live BTC option, including Deribit's own implied volatility.
- **Cleaning:** only out-of-the-money options with open interest are kept (puts below spot, calls above it), strikes are limited to a moneyness window, and thinly listed expiries are dropped.
- **Moneyness:** the surface uses log-moneyness ln(K/S) instead of raw strike, so surfaces from different days stay comparable when BTC moves.
- **Black-Scholes:** implemented with NumPy and SciPy. Implied volatility is solved backwards from price using Brent's root-finding method. Interest rate is assumed to be zero.
- **Validation:** on a live at-the-money option, the model price matches Deribit's mark price to within about 0.2%.

## Notes and limitations

- The 3D surface is built by linear interpolation, so thinly traded far-dated expiries can show small spikes. These are artifacts of the interpolation, not market signals.
- The term structure picks the listed strike closest to spot, without interpolating between strikes.
- In the Black-Scholes dashboard, the bar chart's y-axis is zoomed in, which exaggerates small price differences.
- Screenshots show the market on the day they were taken. Run the scripts for live data.
- Snapshots are saved to `snapshots/`, which is git-ignored. Run `snapshot_saver.py` to build your own history.

## Data source

[Deribit public API](https://docs.deribit.com/), no authentication required.

## Disclaimer

This project is for learning and research purposes only. It is not financial advice.
