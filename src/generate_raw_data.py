"""Generate realistic raw retail datasets (customer, product, sales) with
intentional data quality anomalies for SQL extraction and Pandas cleaning.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

REGIONS = {
    "North": [("Chicago", "IL"), ("Minneapolis", "MN"), ("Detroit", "MI")],
    "South": [("Austin", "TX"), ("Atlanta", "GA"), ("Miami", "FL")],
    "East": [("New York", "NY"), ("Boston", "MA"), ("Philadelphia", "PA")],
    "West": [("San Francisco", "CA"), ("Seattle", "WA"), ("Denver", "CO")],
    "Central": [("Dallas", "TX"), ("Kansas City", "MO"), ("Columbus", "OH")],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]

PRODUCT_CATALOG = [
    # (product_name, category, sub_category, base_price, margin_ratio, supplier)
    ("Apex Pro Laptop 15\"", "Technology", "Laptops", 1299.00, 0.28, "Apex Systems"),
    ("Apex Ultrabook Air 13\"", "Technology", "Laptops", 999.00, 0.26, "Apex Systems"),
    ("Quantum 27\" 4K Monitor", "Technology", "Monitors", 449.00, 0.31, "Quantum Display"),
    ("Quantum Curved 34\" Monitor", "Technology", "Monitors", 679.00, 0.30, "Quantum Display"),
    ("Nova Wireless Mechanical Keyboard", "Technology", "Accessories", 129.00, 0.42, "Nova Peripherals"),
    ("Nova Precision Ergonomic Mouse", "Technology", "Accessories", 79.00, 0.45, "Nova Peripherals"),
    ("Pulse Noise-Canceling Headset", "Technology", "Audio", 249.00, 0.38, "Pulse Acoustics"),
    ("Pulse Conference Speakerphone", "Technology", "Audio", 189.00, 0.36, "Pulse Acoustics"),
    ("Volt USB-C Docking Station", "Technology", "Accessories", 169.00, 0.40, "Volt Tech"),
    ("CloudDrive 2TB Portable SSD", "Technology", "Storage", 199.00, 0.34, "CloudDrive Inc"),
    ("ErgoMax Executive Mesh Chair", "Furniture", "Chairs", 489.00, 0.35, "ErgoMax Living"),
    ("ErgoMax Task Swivel Chair", "Furniture", "Chairs", 279.00, 0.33, "ErgoMax Living"),
    ("Lumina Electric Standing Desk", "Furniture", "Desks", 649.00, 0.32, "Lumina Office"),
    ("Lumina Walnut Conference Table", "Furniture", "Tables", 1150.00, 0.29, "Lumina Office"),
    ("OakCraft 5-Tier Bookcase", "Furniture", "Bookcases", 329.00, 0.34, "OakCraft Furnishings"),
    ("OakCraft Modular Filing Cabinet", "Furniture", "Storage", 259.00, 0.36, "OakCraft Furnishings"),
    ("StudioLED Architect Desk Lamp", "Furniture", "Lighting", 89.00, 0.46, "StudioLED"),
    ("Acoustic Felt Desk Divider", "Furniture", "Accessories", 119.00, 0.44, "Lumina Office"),
    ("BrightPage Premium Copy Paper (Case)", "Office Supplies", "Paper", 48.00, 0.39, "BrightPage Co"),
    ("BrightPage Recycled Notebooks (12-Pk)", "Office Supplies", "Paper", 32.00, 0.48, "BrightPage Co"),
    ("InkFlow Laser Toner Cartridge", "Office Supplies", "Supplies", 115.00, 0.41, "InkFlow Supplies"),
    ("InkFlow Gel Pens (24-Pack)", "Office Supplies", "Art & Writing", 24.00, 0.52, "InkFlow Supplies"),
    ("SecureBind Heavy Duty Shredder", "Office Supplies", "Machines", 219.00, 0.33, "SecureBind Corp"),
    ("SecureBind Thermal Laminator", "Office Supplies", "Machines", 139.00, 0.35, "SecureBind Corp"),
    ("DeskMate Bamboo Organizer Set", "Office Supplies", "Binders & Org", 42.00, 0.49, "DeskMate Studio"),
    ("DeskMate Heavy-Duty Binders (6-Pk)", "Office Supplies", "Binders & Org", 36.00, 0.47, "DeskMate Studio"),
    ("CloudRouter Wi-Fi 6E Mesh Kit", "Networking", "Routers", 349.00, 0.29, "CloudRouter Labs"),
    ("CloudRouter 16-Port Gigabit Switch", "Networking", "Switches", 229.00, 0.31, "CloudRouter Labs"),
    ("SafePower 1500VA UPS Battery", "Networking", "Power Backup", 215.00, 0.27, "SafePower Systems"),
    ("SafePower Surge Strip Pro", "Networking", "Power Backup", 45.00, 0.43, "SafePower Systems"),
]

FIRST_NAMES = [
    "Aarav", "Priya", "Liam", "Emma", "Noah", "Olivia", "Ethan", "Sophia",
    "Mason", "Isabella", "Lucas", "Mia", "Arjun", "Ananya", "Daniel", "Chloe",
    "James", "Harper", "Benjamin", "Amelia", "Rohan", "Kavya", "Alexander", "Ella",
]
LAST_NAMES = [
    "Sharma", "Patel", "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
    "Miller", "Davis", "Martinez", "Hernandez", "Verma", "Nair", "Wilson", "Anderson",
    "Taylor", "Thomas", "Moore", "Jackson", "Lee", "Clark", "Lewis", "Walker",
]


def _messy_date(dt: datetime, rng: np.random.Generator) -> str:
    """Format a datetime using inconsistent real-world date patterns."""
    choice = rng.random()
    if choice < 0.65:
        return dt.strftime("%Y-%m-%d")
    if choice < 0.80:
        return dt.strftime("%m/%d/%Y")
    if choice < 0.92:
        return dt.strftime("%d-%b-%Y")
    return dt.strftime("%Y/%m/%d")


def _messy_text(val: str, rng: np.random.Generator) -> str:
    """Inject random casing and whitespace inconsistencies."""
    choice = rng.random()
    if choice < 0.72:
        return val
    if choice < 0.82:
        return val.lower()
    if choice < 0.91:
        return f"  {val.upper()} "
    return f"{val}  "


def _messy_currency(amount: float, rng: np.random.Generator) -> str:
    """Format currency inconsistently with symbols, commas, or text prefixes."""
    choice = rng.random()
    if choice < 0.68:
        return f"{amount:.2f}"
    if choice < 0.85:
        return f"${amount:,.2f}"
    if choice < 0.94:
        return f"USD {amount:.2f}"
    return f" {amount:.1f} "


def generate_customers(n_customers: int, rng: np.random.Generator) -> pd.DataFrame:
    """Create raw customer records with missing values, inconsistent text, and duplicates."""
    rows = []
    start_signup = datetime(2022, 1, 1)

    for idx in range(1, n_customers + 1):
        cid = f"CUST-{idx:04d}"
        first = FIRST_NAMES[int(rng.integers(0, len(FIRST_NAMES)))]
        last = LAST_NAMES[int(rng.integers(0, len(LAST_NAMES)))]
        full_name = f"{first} {last}"
        region = list(REGIONS.keys())[int(rng.integers(0, len(REGIONS)))]
        city, state = REGIONS[region][int(rng.integers(0, len(REGIONS[region])))]
        segment = str(rng.choice(SEGMENTS, p=[0.50, 0.32, 0.18]))
        signup_dt = start_signup + timedelta(days=int(rng.integers(0, 900)))

        email = f"{first.lower()}.{last.lower()}{idx}@example.com"
        if rng.random() < 0.06:
            email = None
        region_val = _messy_text(region, rng)
        if rng.random() < 0.03:
            region_val = None

        rows.append(
            {
                "customer_id": cid,
                "customer_name": full_name if rng.random() > 0.01 else f"  {full_name} ",
                "email": email,
                "segment": _messy_text(segment, rng),
                "region": region_val,
                "city": city,
                "state": state,
                "signup_date_raw": _messy_date(signup_dt, rng),
            }
        )

    df = pd.DataFrame(rows)
    # Inject ~15 exact/near duplicate customer rows
    dup_sample = df.sample(n=15, random_state=SEED).copy()
    df = pd.concat([df, dup_sample], ignore_index=True)
    return df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)


def generate_products(rng: np.random.Generator) -> pd.DataFrame:
    """Create raw product records with currency formatting noise and duplicates."""
    rows = []
    for idx, (name, cat, sub_cat, price, margin, supplier) in enumerate(PRODUCT_CATALOG, start=1):
        pid = f"PROD-{idx:03d}"
        cost = round(price * (1.0 - margin), 2)
        unit_cost_raw = _messy_currency(cost, rng)
        if rng.random() < 0.07:
            unit_cost_raw = None  # Missing unit cost to be imputed/recovered in cleaning

        rows.append(
            {
                "product_id": pid,
                "product_name": name,
                "category": _messy_text(cat, rng),
                "sub_category": _messy_text(sub_cat, rng),
                "unit_price_raw": _messy_currency(price, rng),
                "unit_cost_raw": unit_cost_raw,
                "supplier": supplier,
            }
        )

    df = pd.DataFrame(rows)
    dup_sample = df.sample(n=4, random_state=SEED).copy()
    df = pd.concat([df, dup_sample], ignore_index=True)
    return df


def generate_sales(
    n_transactions: int,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Create raw sales transactions spanning 2024-01-01 to 2026-11-30."""
    unique_cids = customers_df["customer_id"].drop_duplicates().tolist()
    unique_prods = products_df.drop_duplicates(subset=["product_id"]).reset_index(drop=True)

    # Bias product popularity (power-law-like weights so top products emerge clearly)
    prod_weights = np.linspace(3.2, 0.6, len(unique_prods))
    prod_weights = prod_weights / prod_weights.sum()

    # Date pool with steady growth + Q4 holiday boost
    all_dates = pd.date_range("2024-01-01", "2026-11-30", freq="D")
    date_weights = []
    for d in all_dates:
        yr_factor = {2024: 1.0, 2025: 1.18, 2026: 1.35}[d.year]
        season_factor = 1.45 if d.month in (10, 11, 12) else (1.15 if d.month in (3, 6, 9) else 0.95)
        date_weights.append(yr_factor * season_factor)
    date_weights = np.array(date_weights, dtype=float)
    date_weights /= date_weights.sum()

    channels = ["Online", "Direct Sales", "Partner", "Retail Store"]
    payments = ["Credit Card", "Wire Transfer", "Invoice", "UPI / Digital"]

    # Map clean base price for each product_id
    price_lookup = {}
    for _, row in unique_prods.iterrows():
        cleaned = str(row["unit_price_raw"]).replace("$", "").replace("USD", "").replace(",", "").strip()
        price_lookup[row["product_id"]] = float(cleaned)

    rows = []
    chosen_dates = rng.choice(len(all_dates), size=n_transactions, p=date_weights)
    chosen_prods = rng.choice(len(unique_prods), size=n_transactions, p=prod_weights)

    for idx in range(1, n_transactions + 1):
        order_dt = all_dates[int(chosen_dates[idx - 1])].to_pydatetime()
        ship_dt = order_dt + timedelta(days=int(rng.integers(1, 7)))
        pid = unique_prods.loc[int(chosen_prods[idx - 1]), "product_id"]
        cid = unique_cids[int(rng.integers(0, len(unique_cids)))]
        base_price = price_lookup[pid]
        # Slight price variation across promotions/years
        tx_price = round(base_price * float(rng.uniform(0.95, 1.05)), 2)
        qty = int(rng.choice([1, 2, 3, 4, 5, 8, 10], p=[0.42, 0.25, 0.14, 0.08, 0.05, 0.04, 0.02]))
        disc = float(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20], p=[0.50, 0.20, 0.15, 0.10, 0.05]))

        # Inject controlled anomalies
        qty_val: float | None = float(qty)
        if rng.random() < 0.015:
            qty_val = None  # Missing quantity
        elif rng.random() < 0.005:
            qty_val = float(-qty)  # Erroneous negative quantity sign

        disc_raw: str | None = f"{int(disc * 100)}%" if rng.random() < 0.35 else f"{disc:.2f}"
        if rng.random() < 0.04:
            disc_raw = None  # Missing discount

        region_override = None
        if rng.random() < 0.05:
            region_override = _messy_text(str(rng.choice(list(REGIONS.keys()))), rng)

        rows.append(
            {
                "transaction_id": f"TXN-{idx:06d}",
                "order_id": f"ORD-{order_dt.strftime('%Y%m')}-{((idx - 1) // 2) + 1000:05d}",
                "order_date_raw": _messy_date(order_dt, rng),
                "ship_date_raw": _messy_date(ship_dt, rng),
                "customer_id": cid,
                "product_id": pid,
                "quantity": qty_val,
                "unit_price_raw": _messy_currency(tx_price, rng),
                "discount_raw": disc_raw,
                "sales_channel": _messy_text(str(rng.choice(channels, p=[0.45, 0.25, 0.15, 0.15])), rng),
                "payment_method": str(rng.choice(payments)),
                "region_override": region_override,
            }
        )

    df = pd.DataFrame(rows)
    # Inject ~130 duplicate transaction rows
    dup_sample = df.sample(n=130, random_state=SEED).copy()
    df = pd.concat([df, dup_sample], ignore_index=True)
    return df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    rng = np.random.default_rng(SEED)

    customers_df = generate_customers(n_customers=480, rng=rng)
    products_df = generate_products(rng=rng)
    sales_df = generate_sales(n_transactions=5200, customers_df=customers_df, products_df=products_df, rng=rng)

    customers_path = RAW_DIR / "raw_customers.csv"
    products_path = RAW_DIR / "raw_products.csv"
    sales_path = RAW_DIR / "raw_sales.csv"

    customers_df.to_csv(customers_path, index=False)
    products_df.to_csv(products_path, index=False)
    sales_df.to_csv(sales_path, index=False)

    print(f"Generated {len(customers_df):,} raw customer rows -> {customers_path}")
    print(f"Generated {len(products_df):,} raw product rows  -> {products_path}")
    print(f"Generated {len(sales_df):,} raw sales rows    -> {sales_path}")


if __name__ == "__main__":
    main()
