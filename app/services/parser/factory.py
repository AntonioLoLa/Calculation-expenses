"""Format detection: pick the first parser that accepts a file."""

import pandas as pd

from app.services.parser.bank.caixabank import CaixaBankParser
from app.services.parser.bank.generic_csv import GenericCSVParser
from app.services.parser.base import BankParser

PARSERS: list[BankParser] = [
    CaixaBankParser(),
    GenericCSVParser(),  # fallback
]


def parse_file(filename: str, content: bytes, bank: str = "caixabank") -> pd.DataFrame:
    """Detect the statement format and return a normalized DataFrame.

    Raises:
        ValueError: If no parser recognizes the file.
    """
    for parser in PARSERS:
        if parser.can_parse(filename, content):
            return parser.parse(content, bank_key=bank)

    raise ValueError("Unsupported or unrecognized bank statement format.")
