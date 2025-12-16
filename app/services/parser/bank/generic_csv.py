import io
import pandas as pd
from app.services.parser.base import BankParser


class GenericCSVParser(BankParser):

    def can_parse(self, filename: str, content: bytes) -> bool:
        return filename.lower().endswith(".csv")

    def parse(self, content: bytes) -> pd.DataFrame:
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

        return df[["date", "amount", "description"]].dropna()
