"""三倍量策略：今日成交量较昨日放大三倍以上且收阳上涨。"""

import pandas as pd

from sequoia_x.core.logger import get_logger
from sequoia_x.strategy.base import BaseStrategy

logger = get_logger(__name__)


class TripleVolumeStrategy(BaseStrategy):
    """三倍量选股策略。

    选股条件（向量化，严禁 iterrows）：
    1. 今日放量：今日 volume >= 昨日 volume * 3.0
    2. 今日收阳：今日 close > 今日 open
    3. 今日上涨：今日 close > 昨日 close

    Attributes:
        webhook_key: 路由到 'triple_volume' 专属飞书机器人。
    """

    webhook_key: str = "triple_volume"
    _MIN_BARS: int = 2  # 至少需要 2 根 K 线（昨日、今日）

    def run(self) -> list[str]:
        """
        遍历全市场，返回满足三倍量+收阳上涨条件的股票代码列表。

        Returns:
            满足条件的股票代码列表。
        """
        symbols = self.engine.get_local_symbols()
        selected: list[str] = []

        for symbol in symbols:
            try:
                df = self.engine.get_ohlcv(symbol)
                if len(df) < self._MIN_BARS:
                    continue

                # 取最近两根 K 线（向量化索引，无 iterrows）
                prev = df.iloc[-2]  # 昨日
                today = df.iloc[-1]  # 今日

                prev_volume = float(prev["volume"])
                today_volume = float(today["volume"])
                today_open = float(today["open"])
                today_close = float(today["close"])
                prev_close = float(prev["close"])

                # 条件 1：今日成交量 >= 昨日成交量的 3 倍（昨日量需为正，避免脏数据误判）
                triple_volume = prev_volume > 0 and today_volume >= prev_volume * 3.0
                # 条件 2：今日收阳
                bullish_today = today_close > today_open
                # 条件 3：今日上涨
                rising_today = today_close > prev_close

                if triple_volume and bullish_today and rising_today:
                    selected.append(symbol)

            except Exception as exc:
                logger.warning(f"[{symbol}] TripleVolumeStrategy 计算失败：{exc}")
                continue

        logger.info(f"TripleVolumeStrategy 选出 {len(selected)} 只股票")
        return selected
