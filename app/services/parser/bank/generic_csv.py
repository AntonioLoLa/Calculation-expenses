"""Generic CSV/XLSX parser used as a fallback for any bank."""

from __future__ import annotations

import io
from typing import Any

import pandas as pd

from app.services.bank_config import get_bank_config
from app.services.keywords import correct_amount_sign
from app.services.parser.base import NORMALIZED_COLUMNS, BankParser

#: Common source column names mapped onto the normalized schema.
COLUMN_ALIASES = {
    "fecha": "date",
    "concepto": "description",
    "detalle": "description",
    "importe": "amount",
    "monto": "amount",
    "cantidad": "amount",
}


def _to_amount(series: pd.Series[Any]) -> pd.Series[float]:
    """Parse amounts, tolerating both US (``45.20``) and European (``1.400,94EUR``) formats."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().all():
        return numeric

    # Fallback for European-formatted strings: strip currency, drop thousands
    # separators, then convert the comma decimal to a dot.
    cleaned = (
        series.astype(str)
        .str.upper()
        .str.replace(r"[^0-9,.\-]", "", regex=True)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return numeric.fillna(pd.to_numeric(cleaned, errors="coerce"))


class GenericCSVParser(BankParser):
    """Fallback parser for generic CSV/Excel statements (used for any bank)."""

    def can_parse(self, filename: str, content: bytes) -> bool:  # noqa: ARG002, D102
        name = filename.lower().strip()
        return name.endswith((".csv", ".xlsx", ".xls"))

    def parse(self, content: bytes, bank_key: str = "generic") -> pd.DataFrame:  # noqa: D102
        config = get_bank_config(bank_key)

        df = self._read(content)
        df.columns = pd.Index([str(c).strip().lower() for c in df.columns])
        df = df.rename(
            columns={src: dst for src, dst in COLUMN_ALIASES.items() if src in df.columns}
        )

        missing = {"date", "amount", "description"} - set(df.columns)
        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}. "
                "Expected date, amount and description (or known aliases)."
            )

        # Generic statements are expected in ISO-ish dates; let pandas infer
        # (forcing dayfirst would corrupt unambiguous YYYY-MM-DD values).
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["amount"] = _to_amount(df["amount"])
        df["description"] = df["description"].astype(str).str.strip()
        df["amount"] = correct_amount_sign(
            df["amount"],
            df["description"],
            config["income_keywords"],
            config["expense_keywords"],
        )

        df = df.dropna(subset=["date", "amount"])
        df = df[df["description"].str.len() > 0]
        return df[NORMALIZED_COLUMNS].reset_index(drop=True)

    @staticmethod
    def _read(content: bytes) -> pd.DataFrame:
        buffer = io.BytesIO(content)
        # CSV is the common case; fall back to Excel when the bytes aren't CSV.
        try:
            return pd.read_csv(buffer)
        except (UnicodeDecodeError, pd.errors.ParserError):
            buffer.seek(0)
            return pd.read_excel(buffer)
