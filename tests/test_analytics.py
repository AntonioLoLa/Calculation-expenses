import pandas as pd

from app.services.analytics import analyze
from app.services.parser.factory import parse_file


def _frame():
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-03-01", "2025-03-02", "2025-03-25", "2025-04-10"]),
            "amount": [-720.0, -60.0, 1850.0, -40.0],
            "description": ["ALQUILER PISO", "MERCADONA", "NOMINA TRF", "MERCADONA"],
        }
    )


def test_totals_and_balance():
    result = analyze(_frame(), lang="es", bank="caixabank")
    totals = result["totals"]
    assert totals["total_spend"] == 820.0
    assert totals["total_incomes"] == 1850.0
    assert totals["balance"] == 1030.0


def test_category_breakdown_is_sorted_with_shares():
    breakdown = analyze(_frame(), bank="caixabank")["category_breakdown"]
    assert breakdown[0]["category"] == "rent"
    assert breakdown[0]["amount"] == 720.0
    assert abs(sum(c["share"] for c in breakdown) - 1.0) < 1e-6


def test_monthly_balance_spans_all_months():
    months = [m["month"] for m in analyze(_frame())["monthly_balance"]]
    assert months == ["2025-03", "2025-04"]


def test_recommendation_triggers_on_concentration():
    # Rent is ~88% of spending, above the 40% threshold.
    result = analyze(_frame(), lang="en")
    assert any("concentrated" in r for r in result["recommendations"])


def test_empty_frame_does_not_crash():
    empty = pd.DataFrame({"date": [], "amount": [], "description": []})
    result = analyze(empty)
    assert result["totals"]["total_spend"] == 0.0
    assert result["category_breakdown"] == []
    assert result["human_summary"]["main_category"] is None


def test_end_to_end_with_sample_file(sample_bytes):
    df = parse_file("expenses_sample.csv", sample_bytes, bank="caixabank")
    result = analyze(df, bank="caixabank")
    assert result["totals"]["total_spend"] > 0
    assert result["totals"]["total_incomes"] > 0
    assert len(result["monthly_balance"]) == 3


def test_recurring_charges_are_not_anomalies():
    months = ["2025-01", "2025-02", "2025-03"]
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(
                [f"{m}-01" for m in months]
                + [f"{m}-{d:02d}" for m in months for d in range(5, 15)]
                + ["2025-03-20"]
            ),
            "amount": [-720.0] * 3 + [-20.0] * 30 + [-900.0],
            "description": ["ALQUILER PISO"] * 3 + ["MERCADONA"] * 30 + ["TIENDA ELECTRONICA"],
        }
    )
    anomalies = analyze(df, lang="en", bank="caixabank")["anomalies"]
    assert len(anomalies) == 1
    assert "900" in anomalies[0]


def test_positive_amounts_count_as_income_without_keywords():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-03-01", "2025-03-02"]),
            "amount": [1500.0, -200.0],
            "description": ["ACME LTD", "SUPERMARKET"],
        }
    )
    totals = analyze(df, lang="en", bank="generic")["totals"]
    assert totals["total_incomes"] == 1500.0
    assert totals["total_spend"] == 200.0
