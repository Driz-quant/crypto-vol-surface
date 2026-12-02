import matplotlib.pyplot as plt
from vol_surface import get_option_chain, clean


def atm_term_structure(df):
    df = df.copy()
    df["distance"] = df["moneyness"].abs()
    df = df.sort_values("distance")
    atm = df.groupby("expiry").first()
    return atm.sort_values("T_days")


def plot_term_structure(atm):
    plt.style.use("dark_background")
    plt.plot(atm["T_days"], atm["iv"] * 100, marker="o", color="orange")
    plt.title("BTC implied volatility term structure (at-the-money)")
    plt.xlabel("Days to expiry")
    plt.ylabel("ATM implied vol (%)")
    plt.grid(alpha=0.3)
    plt.show()


if __name__ == "__main__":
    df = clean(get_option_chain("BTC"))
    atm = atm_term_structure(df)
    print(atm[["T_days", "strike", "iv"]].round(2))
    plot_term_structure(atm)