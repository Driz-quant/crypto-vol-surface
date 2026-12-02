from pathlib import Path
from datetime import datetime, timezone
from vol_surface import get_option_chain 



def save_snapshot(currency="BTC"):
    df = get_option_chain(currency)
    df["snapshot_time"] = datetime.now(timezone.utc)

    folder = Path("snapshots")
    folder.mkdir(exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M")
    filename = folder / f"{currency}_{stamp}.csv"

    df.to_csv(filename, index=False)
    print(f"Saved {len(df)} rows to {filename}")


if __name__ == "__main__":
    save_snapshot("BTC")