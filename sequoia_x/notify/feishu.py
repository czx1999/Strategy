"""飞书通知模块：将选股结果通过 Webhook 推送至飞书群。"""

import json
from datetime import date

import requests

from sequoia_x.core.config import Settings
from sequoia_x.core.logger import get_logger

logger = get_logger(__name__)


class FeishuNotifier:
    """飞书 Webhook 推送器。

    根据策略的 webhook_key 路由到对应的飞书机器人。
    若 webhook_key 未在 Settings.strategy_webhooks 中配置，
    则 fallback 到 Settings.feishu_webhook_url。
    """

    _STRATEGY_REASONS = {
        "MaVolumeStrategy": "5日均线上穿20日均线；成交量超过20日均量1.5倍",
        "TurtleTradeStrategy": "突破前20日最高价；成交额超过1亿元；收阳且上涨",
        "HighTightFlagStrategy": "20日振幅收窄；收盘接近20日高点；今日缩量",
        "LimitUpShakeoutStrategy": "昨日涨停；今日放量收阴但未跌破昨收",
        "UptrendLimitDownStrategy": "20日均线高于60日均线；今日放量跌停",
        "RpsBreakoutStrategy": "120日涨幅位于全市场前10%；收盘距120日高点不超过10%",
        "PrivatePlacementStrategy": "近期存在定增公告",
        "TripleVolumeStrategy": "今日成交量达昨日3倍；收阳且收盘高于昨收",
        "VolumeMainForceBullStrategy": "今日成交量达昨日3倍；近5日主力净流入合计大于0；MA5>MA10>MA20>MA60；当日涨幅在0%~10%之间",
    }

    _STRATEGY_SHORT_REASONS = {
        "MaVolumeStrategy": "均线金叉+放量",
        "TurtleTradeStrategy": "突破20日高+成交过亿",
        "HighTightFlagStrategy": "高窄旗形+缩量",
        "LimitUpShakeoutStrategy": "涨停后放量洗盘",
        "UptrendLimitDownStrategy": "上升趋势+放量跌停",
        "RpsBreakoutStrategy": "120日强势+接近前高",
        "PrivatePlacementStrategy": "近期定增",
        "TripleVolumeStrategy": "三倍量+收阳上涨",
        "VolumeMainForceBullStrategy": "3倍量+主力净流入+多头排列",
    }

    _STRATEGY_LABELS = {
        "MaVolumeStrategy": "均线放量",
        "TurtleTradeStrategy": "海龟突破",
        "HighTightFlagStrategy": "高窄旗形",
        "LimitUpShakeoutStrategy": "涨停洗盘",
        "UptrendLimitDownStrategy": "上升趋势跌停",
        "RpsBreakoutStrategy": "RPS突破",
        "PrivatePlacementStrategy": "定增公告",
        "TripleVolumeStrategy": "三倍量",
        "VolumeMainForceBullStrategy": "倍量主力多头",
    }

    def __init__(self, settings: Settings) -> None:
        """
        初始化 FeishuNotifier。

        Args:
            settings: Settings 实例，提供 Webhook URL 配置。
        """
        self.settings = settings
        self._name_cache: dict[str, str] = {}
        self._custom_meta: dict[str, dict[str, str]] = {}

    def _label_of(self, strategy_name: str) -> str:
        meta = self._custom_meta.get(strategy_name) or {}
        return meta.get("label") or self._STRATEGY_LABELS.get(
            strategy_name, strategy_name.removesuffix("Strategy")
        )

    def _reason_of(self, strategy_name: str) -> str:
        meta = self._custom_meta.get(strategy_name) or {}
        return meta.get("reason") or self._STRATEGY_REASONS.get(strategy_name, "满足策略条件")

    def _short_reason_of(self, strategy_name: str) -> str:
        meta = self._custom_meta.get(strategy_name) or {}
        return meta.get("short_reason") or self._STRATEGY_SHORT_REASONS.get(
            strategy_name, "满足策略条件"
        )

    @staticmethod
    def _to_xueqiu_code(code: str) -> str:
        """将纯数字代码转为雪球格式：6开头→SH，4/8开头→BJ，其余→SZ。"""
        if code.startswith("6"):
            return f"SH{code}"
        elif code.startswith(("4", "8")):
            return f"BJ{code}"
        return f"SZ{code}"

    @staticmethod
    def _load_local_names() -> dict[str, str]:
        """读取本地股票名称缓存（code,name），作为 baostock 不可用时的回退。"""
        import csv
        from pathlib import Path

        path = Path("data/stock_names.csv")
        if not path.exists():
            return {}
        try:
            with path.open(encoding="utf-8") as f:
                return {
                    row["code"].strip(): row["name"].strip()
                    for row in csv.DictReader(f)
                    if row.get("code") and row.get("name")
                }
        except Exception as exc:
            logger.warning(f"本地股票名称缓存读取失败：{exc}")
            return {}

    @staticmethod
    def _get_stock_names(symbols: list[str]) -> dict[str, str]:
        """通过一次 baostock 批量查询获取股票名称，失败时回退本地缓存。"""
        import time

        import baostock as bs

        requested = set(symbols)
        if not requested:
            return {}

        for attempt in range(3):
            try:
                login_result = bs.login()
                if login_result.error_code != "0":
                    raise RuntimeError(login_result.error_msg)

                rs = bs.query_stock_basic(code_name="", code="")
                if rs.error_code != "0":
                    raise RuntimeError(rs.error_msg)

                mapping: dict[str, str] = {}
                while rs.next():
                    row = rs.get_row_data()
                    code = row[0].split(".")[-1]
                    if code in requested:
                        mapping[code] = row[1]
                return mapping
            except Exception as exc:
                if attempt == 2:
                    local = FeishuNotifier._load_local_names()
                    if local:
                        hit = {s: local[s] for s in requested if s in local}
                        logger.warning(
                            f"股票名称批量查询失败，改用本地缓存（命中 {len(hit)}/{len(requested)}）：{exc}"
                        )
                        return hit
                    logger.warning(f"股票名称批量查询失败，将仅显示代码：{exc}")
                    return {}
                time.sleep(2 ** (attempt + 1))
            finally:
                bs.logout()

        return {}

    def _get_cached_stock_names(self, symbols: list[str]) -> dict[str, str]:
        missing = [symbol for symbol in symbols if symbol not in self._name_cache]
        if missing:
            self._name_cache.update(self._get_stock_names(missing))
        return {symbol: self._name_cache[symbol] for symbol in symbols if symbol in self._name_cache}

    def _symbol_link(self, symbol: str, names: dict[str, str]) -> str:
        name = names.get(symbol, "")
        label = f"{symbol} {name}".strip()
        return f"[{label}](https://xueqiu.com/S/{self._to_xueqiu_code(symbol)})"

    def _build_card(self, symbols: list[str], strategy_name: str) -> dict:
        today = date.today().strftime("%Y-%m-%d")
        names = self._get_cached_stock_names(symbols)

        links: list[str] = []
        for code in symbols:
            links.append(self._symbol_link(code, names))

        symbol_text = " ".join(links) if links else "（无选股结果）"

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"📈 Sequoia-X 选股播报 | {strategy_name}",
                    },
                    "template": "blue",
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**日期：** {today}\n**策略：** {strategy_name}\n**选股数量：** {len(symbols)}",
                        },
                    },
                    {"tag": "hr"},
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**选股列表：**\n{symbol_text}",
                        },
                    },
                ],
            },
        }

    def _build_summary_card(
        self, results: dict[str, list[str]], names: dict[str, str]
    ) -> dict:
        """构建策略统计和多策略共振汇总卡片。"""
        today = date.today().strftime("%Y-%m-%d")
        symbol_matches: dict[str, list[str]] = {}
        for strategy_name, symbols in results.items():
            for symbol in symbols:
                symbol_matches.setdefault(symbol, []).append(strategy_name)

        unique_symbols = set(symbol_matches)
        total_matches = sum(len(symbols) for symbols in results.values())
        overlaps = {
            symbol: names
            for symbol, names in symbol_matches.items()
            if len(names) >= 2
        }

        summary_lines = [
            f"**日期：** {today}",
            f"**策略数量：** {len(results)}",
            f"**去重股票数：** {len(unique_symbols)}",
            f"**策略命中总数：** {total_matches}",
            f"**多策略共振：** {len(overlaps)} 只",
            "",
            "**策略数量概览：**",
        ]
        for strategy_name, symbols in results.items():
            label = self._label_of(strategy_name)
            summary_lines.append(f"- {label}：{len(symbols)} 只")

        if overlaps:
            summary_lines.extend(["", "**多策略共振名单：**"])
            for symbol, strategy_names in sorted(
                overlaps.items(), key=lambda item: (-len(item[1]), item[0])
            ):
                labels = " + ".join(self._label_of(name) for name in strategy_names)
                summary_lines.append(f"{self._symbol_link(symbol, names)}：{labels}")

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": "Sequoia-X 策略汇总",
                    },
                    "template": "blue",
                },
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": "\n".join(summary_lines),
                        },
                    },
                ],
            },
        }

    def _build_detail_cards(
        self, results: dict[str, list[str]], names: dict[str, str]
    ) -> list[dict]:
        """构建带有雪球链接和策略名称的分页明细卡片（股票后只跟策略名称）。"""
        lines: list[str] = []
        for strategy_name, symbols in results.items():
            if not symbols:
                continue
            label = self._label_of(strategy_name)
            lines.append(f"**{label}（{len(symbols)} 只）**")
            lines.extend(f"{self._symbol_link(symbol, names)}：{label}" for symbol in symbols)
            lines.append("")

        chunks: list[list[str]] = []
        current: list[str] = []
        current_size = 0
        for line in lines:
            line_size = len(line) + 1
            if current and current_size + line_size > 12_000:
                chunks.append(current)
                current = []
                current_size = 0
            current.append(line)
            current_size += line_size
        if current:
            chunks.append(current)

        cards: list[dict] = []
        for index, chunk in enumerate(chunks, start=1):
            cards.append(
                {
                    "msg_type": "interactive",
                    "card": {
                        "header": {
                            "title": {
                                "tag": "plain_text",
                                "content": f"Sequoia-X 策略明细 {index}/{len(chunks)}",
                            },
                            "template": "blue",
                        },
                        "elements": [
                            {
                                "tag": "div",
                                "text": {
                                    "tag": "lark_md",
                                    "content": "\n".join(chunk).strip(),
                                },
                            }
                        ],
                    },
                }
            )
        return cards

    def send(
        self,
        symbols: list[str],
        strategy_name: str,
        webhook_key: str = "default",
    ) -> None:
        """
        将选股结果格式化为飞书卡片消息并 POST 至对应 Webhook。

        根据 webhook_key 从 Settings 中查找专属 URL；
        若未配置，则 fallback 到 feishu_webhook_url。

        Args:
            symbols: 选股结果代码列表。
            strategy_name: 策略名称，用于卡片标题。
            webhook_key: 策略标识，用于路由到对应飞书机器人。

        Raises:
            不抛出异常，HTTP 失败时记录 ERROR 日志。
        """
        url = self.settings.get_webhook_url(webhook_key)
        payload = self._build_card(symbols, strategy_name)

        try:
            resp = requests.post(
                url,
                data=json.dumps(payload),
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            # 解析飞书真正的返回体
            resp_json = resp.json()

            # 飞书真正的成功标志是内部的 code == 0
            if resp.status_code != 200 or resp_json.get("code") != 0:
                logger.error(
                    f"飞书推送失败 [{webhook_key}] "
                    f"HTTP状态={resp.status_code} 飞书响应={resp.text}"
                )
            else:
                logger.info(f"飞书推送成功 [{webhook_key}]，共 {len(symbols)} 只股票")

        except requests.RequestException as exc:
            logger.error(f"飞书推送请求异常 [{webhook_key}]：{exc}")

    def send_summary(self, results: dict[str, list[str]], webhook_key: str = "default") -> None:
        """发送一张策略汇总卡片，并按内容长度发送分页明细。"""
        url = self.settings.get_webhook_url(webhook_key)
        symbols = sorted({symbol for symbols in results.values() for symbol in symbols})
        names = self._get_cached_stock_names(symbols)
        payloads = [
            self._build_summary_card(results, names),
            *self._build_detail_cards(results, names),
        ]

        for index, payload in enumerate(payloads, start=1):
            try:
                resp = requests.post(
                    url,
                    data=json.dumps(payload),
                    headers={"Content-Type": "application/json"},
                    timeout=10,
                )
                resp_json = resp.json()
                if resp.status_code != 200 or resp_json.get("code") != 0:
                    logger.error(
                        f"飞书汇总推送失败 [{webhook_key}] 卡片 {index}/{len(payloads)} "
                        f"HTTP状态={resp.status_code} 飞书响应={resp.text}"
                    )
                    return
            except requests.RequestException as exc:
                logger.error(
                    f"飞书汇总推送请求异常 [{webhook_key}] "
                    f"卡片 {index}/{len(payloads)}：{exc}"
                )
                return

        total = sum(len(symbols) for symbols in results.values())
        unique = len({symbol for symbols in results.values() for symbol in symbols})
        logger.info(
            f"飞书汇总推送成功，共 {len(payloads)} 张卡片，"
            f"策略命中 {total} 条，去重 {unique} 只"
        )
