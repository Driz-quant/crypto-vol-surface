import requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timezone
from scipy.interpolate import griddata


# ---------- 1. Pull live data ----------
def get_option_chain(currency="BTC"):
    url = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency"
    r = requests.get(url, params={"currency": currency, "kind": "option"}, timeout=10)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["result"])

    # Instrument names look like "BTC-27DEC26-100000-C"
    parts = df["instrument_name"].str.split("-", expand=True)
    df["strike"] = parts[2].astype(float)
    df["type"] = parts[3]                      # C = call, P = put

    # Deribit options expire at 08:00 UTC
    df["expiry"] = parts[1].apply(
        lambda s: datetime.strptime(s, "%d%b%y").replace(hour=8, tzinfo=timezone.utc)
    )

    now = datetime.now(timezone.utc)           # "today" is always now
    df["T_days"] = (df["expiry"] - now).dt.total_seconds() / 86400

    df["iv"] = df["mark_iv"] / 100             # Deribit gives IV in percent
    df["moneyness"] = np.log(df["strike"] / df["underlying_price"])
    return df


# ---------- 2. Clean it ----------
def clean(df):
    df = df[(df["T_days"] > 1) & (df["iv"] > 0)]
    df = df[df["open_interest"] > 0]          # only options with real positions
    # Out-of-the-money options only: puts below price, calls above it
    otm = ((df["type"] == "C") & (df["strike"] >= df["underlying_price"])) | \
          ((df["type"] == "P") & (df["strike"] <  df["underlying_price"]))
    df = df[otm]
    df = df[df["moneyness"].abs() < 0.5]      # drop crazy far-away strikes

    # NEW: keep only expiries with at least 6 strikes left
    counts = df.groupby("expiry")["strike"].transform("count")
    return df[counts >= 6]
    

 



# ---------- 3. Smile plot (a few expiries) ----------
def plot_smiles(df, n=5):
    expiries = sorted(df["expiry"].unique())[:n]
    for e in expiries:
        sub = df[df["expiry"] == e].sort_values("strike")
        plt.plot(sub["strike"], sub["iv"], marker="o", label=str(e)[:10])
    plt.title("Implied volatility smiles")
    plt.xlabel("Strike")
    plt.ylabel("IV")
    plt.legend()
    plt.show()


# ---------- 4. 3D surface
def plot_surface(df):
    x, y, z = df["T_days"].values, df["moneyness"].values, df["iv"].values * 100  # IV in %
    X, Y = np.meshgrid(np.linspace(x.min(), x.max(), 80),
                       np.linspace(y.min(), y.max(), 80))
    Z = griddata((x, y), z, (X, Y), method="linear")

    plt.style.use("dark_background")
    fig = plt.figure(figsize=(11, 7), facecolor="black")
    ax = fig.add_subplot(projection="3d", facecolor="black")
    ax.view_init(elev=28, azim=-60)
    ax.set_box_aspect((1.4, 1, 0.7))

    surf = ax.plot_surface(
        X, Y, Z,
        cmap="turbo",                    # rainbow heatmap
        edgecolor=(1, 1, 1, 0.15),       # faint white mesh lines
        linewidth=0.3,
        rstride=2, cstride=2,
        antialiased=True,
    )

    # Make the background walls see-through
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((0, 0, 0, 0))

    ax.set_xlabel("Days to expiry")
    ax.set_ylabel("Log-moneyness  ln(K/S)")
    ax.set_zlabel("Implied vol (%)")
    ax.set_title("BTC implied volatility surface")
    fig.colorbar(surf, shrink=0.5, pad=0.1, label="IV (%)")
    plt.show() 
 # ---------- 5. Run it ----------
if __name__ == "__main__":
    df = clean(get_option_chain("BTC"))   # try "ETH" too
    plot_surface(df)                      # 3D first
    plot_smiles(df)                       # close the 3D window to see this   