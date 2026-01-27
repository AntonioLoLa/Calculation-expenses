from app.services.parser.bank.caixabank import CaixaBankParser
from app.services.parser.bank.generic_csv import GenericCSVParser

PARSERS = [
    CaixaBankParser(),
    GenericCSVParser(),  # fallback
]


def parse_file(filename: str, content: bytes, bank: str = "caixabank"):
    for parser in PARSERS:
        if parser.can_parse(filename, content):
            return parser.parse(content, bank_key=bank)

    raise ValueError("Unsupported or unrecognized bank statement format.")
