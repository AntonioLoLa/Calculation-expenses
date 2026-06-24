from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

CAIXABANK_CSV = (
    "Concepto;Fecha;Importe;Saldo\n"
    "NOMINA (TRF) ACME;25/03/2025;1.850,00EUR;3.420,15EUR\n"
    "MERCADONA C/AGER;03/03/2025;-62,41EUR;2.637,74EUR\n"
    "BIZUM RECIBIDO LAURA;12/03/2025;-30,00EUR;2.455,61EUR\n"  # wrong sign on purpose
    "NETFLIX.COM;05/03/2025;-13,99EUR;2.564,85EUR\n"
)

GENERIC_CSV = (
    "date,amount,description\n"
    "2025-03-03,-62.41,Mercadona\n"
    "2025-03-25,1850.00,Nomina mensual\n"
    "2025-03-05,-13.99,Netflix\n"
)


@pytest.fixture
def caixabank_bytes() -> bytes:
    return CAIXABANK_CSV.encode("utf-8")


@pytest.fixture
def generic_bytes() -> bytes:
    return GENERIC_CSV.encode("utf-8")


@pytest.fixture
def sample_bytes() -> bytes:
    return (DATA_DIR / "expenses_sample.csv").read_bytes()
