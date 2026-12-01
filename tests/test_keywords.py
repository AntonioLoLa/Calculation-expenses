import pandas as pd

from app.services.keywords import categorize, contains_any, correct_amount_sign


def test_contains_any_is_case_insensitive():
    descriptions = pd.Series(["NOMINA MARZO", "Mercadona", "bizum recibido"])
    result = contains_any(descriptions, ["nomina", "bizum recibido"])
    assert result.tolist() == [True, False, True]


def test_contains_any_escapes_special_characters():
    # "trf." must match literally, not as "trf<any-char>".
    descriptions = pd.Series(["TRF.INTERNACIONAL", "TRFX"])
    result = contains_any(descriptions, ["trf."])
    assert result.tolist() == [True, False]


def test_correct_amount_sign_forces_income_positive_and_expense_negative():
    amounts = pd.Series([-100.0, 50.0, -20.0])
    descriptions = pd.Series(["BIZUM RECIBIDO", "BIZUM ENVIADO", "MERCADONA"])
    corrected = correct_amount_sign(
        amounts,
        descriptions,
        income_keywords=["bizum recibido"],
        expense_keywords=["bizum enviado"],
    )
    # income flipped positive, expense flipped negative, neutral row untouched.
    assert corrected.tolist() == [100.0, -50.0, -20.0]


def test_categorize_first_rule_wins_and_falls_back_to_other():
    descriptions = pd.Series(["MERCADONA C/AGER", "UBER TRIP", "UNKNOWN SHOP"])
    rules = {
        "groceries": ["mercadona"],
        "transport": ["uber"],
    }
    assert categorize(descriptions, rules).tolist() == ["groceries", "transport", "other"]
