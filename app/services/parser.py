from __future__ import annotations
import io
import pandas as pd

REQUIRED_COLS = {"date", "amount", "description"}

def _normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df

def _coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    # Date
    df["date"] = pd.to_datetime(
        df["date"],
        dayfirst=True,
        errors="coerce",
    )

    # Amount (EU format safe)
    def parse_amount(x) -> float:
        if pd.isna(x):
            return None

        x = str(x).upper().strip()

        # remove currency
        x = x.replace("EUR", "").replace("€", "").replace("$", "")

        # remove spaces
        x = x.replace(" ", "")

        # handle european format
        x = x.replace(".", "")   # thousands
        x = x.replace(",", ".")  # decimals

        try:
            return float(x)
        except ValueError:
            return None

    df["amount"] = df["amount"].apply(parse_amount)

    # Description
    df["description"] = df["description"].astype(str).fillna("").str.strip()

    return df


def parse_file(filename: str, content: bytes) -> pd.DataFrame:
    name = filename.lower().strip()
    if name.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(content))
    elif name.endswith(".xlsx") or name.endswith(".xls"):
        df = pd.read_excel(io.BytesIO(content))
    else:
        raise ValueError("Unsupported file type. Please upload CSV or Excel (.xlsx).")

    df = _normalize_cols(df)

    # map typical columns if they come with different names
    col_map = {
        "fecha": "date",
        "concepto": "description",
        "detalle": "description",
        "importe": "amount",
        "monto": "amount",
        "cantidad": "amount",
    }
    for src, dst in col_map.items():
        if src in df.columns and dst not in df.columns:
            df[dst] = df[src]

    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}. Required: {sorted(REQUIRED_COLS)}")

    df = df[list(REQUIRED_COLS)].copy()
    df = _coerce_types(df)

    # filter out invalid rows
    df = df.dropna(subset=["date", "amount"])
    df = df[df["description"].str.len() > 0]

    return df
