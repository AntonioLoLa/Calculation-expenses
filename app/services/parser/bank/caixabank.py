import io
import pandas as pd
from app.services.bank_config import get_bank_config


class CaixaBankParser:
    """
    Parser for CaixaBank CSV exports
    """

    def can_parse(self, filename: str, content: bytes) -> bool:
        header = content.splitlines()[0].decode("utf-8", errors="ignore").lower()
        return "concepto;fecha;importe" in header

    def parse(self, content: bytes, bank_key: str = "caixabank") -> pd.DataFrame:
        bank_config = get_bank_config(bank_key)
        income_keywords = bank_config["income_keywords"]
        expense_keywords = bank_config["expense_keywords"]
        
        df = pd.read_csv(
            io.BytesIO(content),
            sep=";",
            decimal=","
        )

        df = df.rename(columns={
            "Concepto": "description",
            "Fecha": "date",
            "Importe": "amount",
        })

        df["date"] = pd.to_datetime(
            df["date"],
            dayfirst=True,
            errors="coerce"
        )

        df["amount"] = (
            df["amount"]
            .astype(str)
            .str.replace("EUR", "", regex=False)
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
            .astype(float)
        )

        df["description"] = df["description"].astype(str).str.strip()

        # Reclassify amounts based on keywords to ensure correct sign
        df["amount"] = df.apply(
            lambda row: self._correct_amount_sign(
                row["amount"], 
                row["description"],
                income_keywords,
                expense_keywords
            ),
            axis=1
        )

        # Drop invalid rows
        df = df.dropna(subset=["date", "amount"])
        df = df[df["description"].str.len() > 0]

        return df[["date", "amount", "description"]]

    def _correct_amount_sign(self, amount: float, description: str, income_keywords: list, expense_keywords: list) -> float:
        """
        Correct the sign of the amount based on description keywords.
        
        Rules:
        - If income keyword detected, amount should be positive
        - If expense keyword detected, amount should be negative
        - Otherwise, respect original sign
        """
        desc_lower = description.lower()
        
        # Check for income keywords
        is_income = any(keyword in desc_lower for keyword in income_keywords)
        
        # Check for expense keywords
        is_expense = any(keyword in desc_lower for keyword in expense_keywords)
        
        if is_income and amount < 0:
            return -amount  # Convert to positive
        elif is_expense and amount > 0:
            return -amount  # Convert to negative
        
        return amount
