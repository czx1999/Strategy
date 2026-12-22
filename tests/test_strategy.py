"""策略引擎属性测试。"""

import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from hypothesis import given, settings as h_settings
from hypothesis import strategies as st

from sequoia_x.core.config import Settings
from sequoia_x.data.engine import DataEngine
from sequoia_x.strategy.ma_volume import MaVolumeStrategy
from sequoia_x.strategy.triple_volume import TripleVolumeStrategy


# Feature: sequoia-x-v2, Property 9: 策略 run() 返回值类型正确
@given(
    symbols=st.lists(
        st.text(min_size=6, max_size=6, alphabet="0123456789"),
        min_size=0, max_size=3, unique=True,
    )
)
@h_settings(max_examples=30, deadline=None)
def test_strategy_run_returns_list_of_str(symbols: list[str]) -> None:
    """属性 9：run() 应返回 list[str]，每个元素为非空字符串。"""
    with tempfile.TemporaryDirectory() as tmp_dir:
        settings = Settings(
            db_path=str(Path(tmp_dir) / "test.db"),
            start_date="2024-01-01",
            feishu_webhook_url="https://example.com/hook",
        )
        engine = DataEngine(settings)

        with patch.object(engine, "get_all_symbols", return_value=symbols):
            with patch.object(engine, "get_ohlcv", return_value=pd.DataFrame()):
                strategy = MaVolumeStrategy(engine=engine, settings=settings)
                result = strategy.run()

    assert isinstance(result, list)
    assert all(isinstance(s, str) and len(s) > 0 for s in result)


def test_triple_volume_conditions() -> None:
    """三倍量策略：今日量>=昨日3倍、收阳、收盘高于昨收，三者同时满足才入选。"""
    import numpy as np

    def frame(closes: list[float], opens: list[float], volumes: list[float]) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": ["2026-12-17", "2026-12-18"][: len(closes)],
                "open": opens,
                "high": [max(o, c) for o, c in zip(opens, closes)],
                "low": [min(o, c) for o, c in zip(opens, closes)],
                "close": closes,
                "volume": volumes,
                "turnover": [1e8] * len(closes),
            }
        )

    data = {
        "000001": frame([10.0, 11.0], [10.0, 10.0], [100.0, 300.0]),  # 达标（恰好3倍）
        "000002": frame([10.0, 11.0], [10.0, 10.0], [100.0, 299.0]),  # 量不足3倍
        "000003": frame([10.0, 11.0], [10.0, 12.0], [100.0, 500.0]),  # 收阴
        "000004": frame([12.0, 10.8], [12.0, 10.5], [100.0, 500.0]),  # 收阳但未高于昨收
        "000005": frame([10.0], [10.0], [100.0]),  # K线不足2根
    }

    with tempfile.TemporaryDirectory() as tmp_dir:
        settings = Settings(
            db_path=str(Path(tmp_dir) / "test.db"),
            start_date="2024-01-01",
            feishu_webhook_url="https://example.com/hook",
        )
        engine = DataEngine(settings)
        with patch.object(engine, "get_local_symbols", return_value=list(data)):
            with patch.object(engine, "get_ohlcv", side_effect=lambda s: data[s]):
                strategy = TripleVolumeStrategy(engine=engine, settings=settings)
                result = strategy.run()

    assert result == ["000001"]
    assert np.allclose(data["000001"]["volume"].iloc[-1], 300.0)
