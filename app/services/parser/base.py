"""Common interface shared by all bank parsers."""

from abc import ABC, abstractmethod

import pandas as pd

#: Normalized columns every parser must return.
NORMALIZED_COLUMNS = ["date", "amount", "description"]


class BankParser(ABC):
    """Contract that every bank parser must follow."""

    @abstractmethod
    def can_parse(self, filename: str, content: bytes) -> bool:
        """Return True if this parser can handle the file."""

    @abstractmethod
    def parse(self, content: bytes, bank_key: str) -> pd.DataFrame:
        """Return a normalized DataFrame with ``date``, ``amount`` and ``description``."""
