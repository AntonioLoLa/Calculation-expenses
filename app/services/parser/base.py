from abc import ABC, abstractmethod
import pandas as pd


class BankParser(ABC):
    """
    Contract that every bank parser must follow
    """

    @abstractmethod
    def can_parse(self, filename: str, content: bytes) -> bool:
        """Return True if this parser can handle the file"""

    @abstractmethod
    def parse(self, content: bytes) -> pd.DataFrame:
        """Return normalized DataFrame with date, amount, description"""
