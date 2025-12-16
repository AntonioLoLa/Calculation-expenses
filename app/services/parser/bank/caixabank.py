import io
import pandas as pd


class CaixaBankParser:
    """
    Parser for CaixaBank CSV exports
    """

    def can_parse(self, filename: str, content: bytes) -> bool:
        header = content.splitlines()[0].decode("utf-8", errors="ignore").lower()
        return "concepto;fecha;importe" in header

    def parse(self, content: bytes) -> pd.DataFrame:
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

        return df[["date", "amount", "description"]].dropna()
