import pytest

from app.services.parser.bank.caixabank import CaixaBankParser
from app.services.parser.bank.generic_csv import GenericCSVParser
from app.services.parser.factory import parse_file


def test_caixabank_parser_detects_and_parses(caixabank_bytes):
    parser = CaixaBankParser()
    assert parser.can_parse("export.csv", caixabank_bytes)

    df = parser.parse(caixabank_bytes, bank_key="caixabank")
    assert list(df.columns) == ["date", "amount", "description"]
    assert len(df) == 4

    # European amount "1.850,00EUR" -> 1850.0 and detected as income.
    nomina = df[df["description"].str.contains("NOMINA")].iloc[0]
    assert nomina["amount"] == pytest.approx(1850.0)

    # "BIZUM RECIBIDO" arrived negative but the keyword forces it positive.
    bizum = df[df["description"].str.contains("BIZUM RECIBIDO")].iloc[0]
    assert bizum["amount"] == pytest.approx(30.0)


def test_generic_parser_parses_plain_csv(generic_bytes):
    parser = GenericCSVParser()
    assert parser.can_parse("data.csv", generic_bytes)

    df = parser.parse(generic_bytes, bank_key="generic")
    assert list(df.columns) == ["date", "amount", "description"]
    assert len(df) == 3


def test_generic_parser_rejects_missing_columns():
    bad = b"foo,bar\n1,2\n"
    with pytest.raises(ValueError, match="Missing required columns"):
        GenericCSVParser().parse(bad, bank_key="generic")


def test_factory_routes_caixabank_format(caixabank_bytes):
    df = parse_file("statement.csv", caixabank_bytes, bank="caixabank")
    assert len(df) == 4


def test_factory_rejects_unsupported_format():
    with pytest.raises(ValueError, match="Unsupported"):
        parse_file("notes.txt", b"hello world", bank="generic")


def test_english_template_is_categorized_with_generic_rules():
    from pathlib import Path

    from app.services.analytics import analyze

    content = Path("data/templates/template_en.csv").read_bytes()
    df = parse_file("template_en.csv", content, bank="generic")
    categories = {c["category"] for c in analyze(df, bank="generic")["category_breakdown"]}
    assert {"rent", "groceries", "subscriptions"} <= categories
