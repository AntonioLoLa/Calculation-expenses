"""CaixaBank statement parser."""

import io

import pandas as pd

from app.services.bank_config import get_bank_config
from app.services.keywords import correct_amount_sign
from app.services.parser.base import NORMALIZED_COLUMNS, BankParser


class CaixaBankParser(BankParser):
    """Parser for CaixaBank CSV exports (``Concepto;Fecha;Importe;Saldo``)."""

    def can_parse(self, filename: str, content: bytes) -> bool:  # noqa: ARG002, D102
        lines = content.splitlines()
        if not lines:
            return False
        header = lines[0].decode("utf-8", errors="ignore").lower()
        return "concepto;fecha;importe" in header

    def parse(self, content: bytes, bank_key: str = "caixabank") -> pd.DataFrame:  # noqa: D102
        config = get_bank_config(bank_key)

        df = pd.read_csv(io.BytesIO(content), sep=";", decimal=",")
        df = df.rename(
            columns={
                "Concepto": "description",
                "Fecha": "date",
                "Importe": "amount",
            }
        )

        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

        # CaixaBank amounts arrive as European-formatted strings such as
        # "1.400,94EUR" -> strip the currency, drop thousands dots, swap decimal.
        df["amount"] = (
            df["amount"]
            .astype(str)
            .str.replace("EUR", "", regex=False)
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
        )
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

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
