import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm
from scipy.optimize import brentq


# ---------- 1. The two building blocks ----------
def d1_d2(S, K, T, sigma, r=0.0):
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return d1, d2


# ---------- 2. Price ----------
def bs_price(S, K, T, sigma, r=0.0, option="C"):
    d1, d2 = d1_d2(S, K, T, sigma, r)
    if option == "C":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


# ---------- 3. Greeks ----------
def greeks(S, K, T, sigma, r=0.0, option="C"):
    d1, d2 = d1_d2(S, K, T, sigma, r)
    pdf = norm.pdf(d1)

    delta = norm.cdf(d1) if option == "C" else norm.cdf(d1) - 1
    gamma = pdf / (S * sigma * np.sqrt(T))
    vega = S * pdf * np.sqrt(T) / 100          # per 1 percentage point of IV

    decay = -S * pdf * sigma / (2 * np.sqrt(T))
    if option == "C":
        theta = (decay - r * K * np.exp(-r * T) * norm.cdf(d2)) / 365
    else:
        theta = (decay + r * K * np.exp(-r * T) * norm.cdf(-d2)) / 365

    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta}


# ---------- 4. Implied vol (solve backwards) ----------
def implied_vol(price, S, K, T, r=0.0, option="C"):
    def error(sigma):
        return bs_price(S, K, T, sigma, r, option) - price
    try:
        return brentq(error, 1e-6, 5.0)
    except ValueError:
        return np.nan                          # no solution found


# ---------- 5. Dashboard chart ----------
def plot_all(S=60000, K=62000, T=30 / 365, sigma=0.45, real=None):
    spots = np.linspace(45000, 80000, 200)
    prices = [bs_price(s, K, T, sigma, option="C") for s in spots]
    g = [greeks(s, K, T, sigma, option="C") for s in spots]
    payoff = np.maximum(spots - K, 0)

    plt.style.use("dark_background")
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    ax = axes.flatten()

    # Panel 1: price vs payoff
    ax[0].plot(spots, prices, color="orange", label="Price today")
    ax[0].plot(spots, payoff, color="white", linestyle="--", label="Payoff at expiry")
    ax[0].set_title("Call price")
    ax[0].set_ylabel("Value ($)")
    ax[0].legend()

    # Panels 2-5: the Greeks
    ax[1].plot(spots, [x["delta"] for x in g], color="cyan")
    ax[1].set_title("Delta")

    ax[2].plot(spots, [x["gamma"] for x in g], color="magenta")
    ax[2].set_title("Gamma")

    ax[3].plot(spots, [x["vega"] for x in g], color="lime")
    ax[3].set_title("Vega")

    ax[4].plot(spots, [x["theta"] for x in g], color="red")
    ax[4].set_title("Theta")

    # Strike (grey) and current price (yellow) on the first five panels
    for a in ax[:5]:
        a.axvline(K, color="grey", alpha=0.6)
        a.axvline(S, color="yellow", linestyle=":", alpha=0.6)
        a.set_xlabel("BTC price")
        a.tick_params(axis="x", labelsize=8, rotation=30)

    # Panel 6: Black-Scholes vs real Deribit price
    if real is not None:
        model, market, name = real
        ax[5].bar(["Black-Scholes", "Deribit"], [model, market],
                  color=["orange", "cyan"])
        ax[5].set_ylim(min(model, market) * 0.9, max(model, market) * 1.05)
        ax[5].set_title(f"Real check: {name}")
        ax[5].set_ylabel("Price ($)")
    else:
        ax[5].axis("off")

    fig.suptitle(f"Black-Scholes call: K={K}, {round(T * 365)} days, {sigma:.0%} vol")
    plt.tight_layout(rect=[0, 0, 1, 0.95], h_pad=3)
    plt.show()


# ---------- 6. Run it ----------
if __name__ == "__main__":
    # Part A: a made-up example
    S, K, T, sigma = 60000, 62000, 30 / 365, 0.45
    print("--- Made-up example ---")
    print("Call price:", round(bs_price(S, K, T, sigma, option="C"), 2))
    print("Put price: ", round(bs_price(S, K, T, sigma, option="P"), 2))
    for name, value in greeks(S, K, T, sigma, option="C").items():
        print(f"Call {name}: {value:.5f}")

    price = bs_price(S, K, T, sigma, option="C")
    print("IV recovered from that price:", round(implied_vol(price, S, K, T), 4))

    # Part B: check against a real Deribit option
    from vol_surface import get_option_chain
    df = get_option_chain("BTC")
    df = df[(df["T_days"] > 7) & (df["iv"] > 0)]
    row = df.loc[df["moneyness"].abs().idxmin()]

    real_S = row["underlying_price"]
    real_K = row["strike"]
    real_T = row["T_days"] / 365
    opt = row["type"]

    model = bs_price(real_S, real_K, real_T, row["iv"], option=opt)
    market = row["mark_price"] * real_S        # Deribit quotes price in BTC

    print("\n--- Real Deribit option ---")
    print(row["instrument_name"])
    print("Deribit's IV:           ", round(row["iv"], 4))
    print("Black-Scholes price ($):", round(model, 2))
    print("Deribit mark price ($): ", round(market, 2))
    print("IV solved from price:   ", round(implied_vol(market, real_S, real_K, real_T, option=opt), 4))

    # Part C: the dashboard chart
    plot_all(S=S, K=K, T=T, sigma=sigma,
             real=(model, market, row["instrument_name"]))