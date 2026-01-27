import io
import pandas as pd
from app.services.parser.base import BankParser
from app.services.bank_config import get_bank_config


class GenericCSVParser(BankParser):

    def can_parse(self, filename: str, content: bytes) -> bool:
        return filename.lower().endswith(".csv")

    def parse(self, content: bytes, bank_key: str = "generic") -> pd.DataFrame:
        bank_config = get_bank_config(bank_key)
        income_keywords = bank_config["income_keywords"]
        expense_keywords = bank_config["expense_keywords"]
        
        df = pd.read_csv(io.BytesIO(content))
        df.columns = [c.lower().strip() for c in df.columns]

        df = df.rename(columns={
            "fecha": "date",
            "concepto": "description",
            "importe": "amount",
        })

        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
        df["description"] = df["description"].astype(str)
        
        # Correct amount signs based on keywords
        df["amount"] = df.apply(
            lambda row: self._correct_amount_sign(
                row["amount"], 
                row["description"],
                income_keywords,
                expense_keywords
            ),
            axis=1
        )

        return df[["date", "amount", "description"]].dropna()

    def _correct_amount_sign(self, amount: float, description: str, income_keywords: list, expense_keywords: list) -> float:
        """Correct the sign of the amount based on description keywords."""
        desc_lower = description.lower()
        
        is_income = any(keyword in desc_lower for keyword in income_keywords)
        is_expense = any(keyword in desc_lower for keyword in expense_keywords)
        
        if is_income and amount < 0:
            return -amount
        elif is_expense and amount > 0:
            return -amount
        
        return amount
