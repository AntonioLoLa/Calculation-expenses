import asyncio
import time

import pandas as pd
import pytest

from app.services import ai


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {"amount": [-50.0], "category": ["groceries"], "month": ["2025-03"]},
    )


def test_unreachable_ollama_fails_fast_then_backs_off(monkeypatch):
    # Port 9 (discard) is closed locally, so the connection is refused at once.
    monkeypatch.setattr(ai.settings, "ollama_url", "http://127.0.0.1:9/api/generate")
    monkeypatch.setattr(ai, "_unavailable_until", 0.0)

    with pytest.raises(ai.httpx.ConnectError):
        asyncio.run(ai.generate_ai_summary(_frame(), "en"))

    start = time.perf_counter()
    with pytest.raises(ConnectionError):
        asyncio.run(ai.generate_ai_summary(_frame(), "en"))
    assert time.perf_counter() - start < 0.1
