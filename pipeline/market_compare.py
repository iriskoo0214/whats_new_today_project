"""종목이 움직인 게 시장 때문인지 종목 때문인지 지수와 비교해 한 줄로 만든다.

홈 카드 본문 아래에 붙는다. LLM을 쓰지 않는다 — 같은 거래일의 종목 등락률과
지수 등락률만 빼보는 계산이라 규칙으로 충분하고, 지어낼 여지도 없다.

기준 지수: 국내는 코스피(.KQ 종목은 코스닥), 해외는 S&P 500.
민감도(베타)는 보지 않으므로 원래 크게 출렁이는 종목은 '종목 영향'이 자주 나온다.
그래서 문구를 단정하지 않고 "커 보여요"로 쓴다.
"""

from datetime import date
from typing import Dict, Optional

import prices
from portfolio import Holding

INDEXES = {
    "kospi": ("^KS11", "코스피"),
    "kosdaq": ("^KQ11", "코스닥"),
    "sp500": ("^GSPC", "S&P500"),
}

# 종목과 지수의 차이가 max(이 값, 종목 등락폭의 절반) 이내면 시장 흐름으로 본다
MIN_GAP_PCT = 1.0
CALM_PCT = 0.5       # 종목이 이 안에서 움직이면 '잠잠'
MARKET_MOVE_PCT = 0.5  # 지수가 이 이상 같은 방향이면 '시장도 거들었다'


def _fmt(pct: float) -> str:
    return "0.00%" if abs(pct) < 0.005 else "{:+.2f}%".format(pct)


def describe(stock_pct: float, index_pct: float, index_name: str) -> dict:
    """등락률 두 개 → {"kind", "label", "text"}."""
    index = "{} {}".format(index_name, _fmt(index_pct))
    gap = stock_pct - index_pct

    if abs(gap) <= max(MIN_GAP_PCT, abs(stock_pct) * 0.5):
        if abs(stock_pct) < CALM_PCT:
            return {"kind": "calm", "label": "잠잠",
                    "text": "{}처럼 큰 움직임이 없었어요.".format(index)}
        return {"kind": "market", "label": "시장 영향",
                "text": "{}와 비슷해요. 시장 흐름을 따라간 것으로 보여요.".format(index)}

    if stock_pct * index_pct > 0 and abs(index_pct) >= MARKET_MOVE_PCT \
            and abs(stock_pct) > abs(index_pct):
        return {"kind": "both", "label": "시장+종목",
                "text": "{}보다 {:.1f}%p 더 {}. 종목만의 이유도 있어 보여요.".format(
                    index, abs(gap), "올랐어요" if gap > 0 else "내렸어요")}

    return {"kind": "stock", "label": "종목 영향",
            "text": "{}보다 {:.1f}%p {}. 종목만의 이유가 커 보여요.".format(
                index, abs(gap), "높아요" if gap > 0 else "낮아요")}


def _index_key(holding: Holding) -> str:
    if not holding.is_kr:
        return "sp500"
    symbol = prices.yf_symbol(holding) or ""
    return "kosdaq" if symbol.endswith(".KQ") else "kospi"


def _pct_on(closes: Dict[date, float], day: date) -> Optional[float]:
    """day의 전 거래일 대비 등락률. 그날이나 전날 값이 없으면 None."""
    earlier = [d for d in closes if d < day]
    if day not in closes or not earlier:
        return None
    return (closes[day] / closes[max(earlier)] - 1) * 100.0


def apply(briefs) -> int:
    """briefs의 market_note를 채우고 채운 개수를 돌려준다.

    지수를 못 받았거나 종목 시세와 같은 거래일 값이 없으면 비워 둔다 —
    다른 날 지수와 비교하면 틀린 말이 된다.
    """
    cache: Dict[str, Dict[date, float]] = {}
    done = 0
    for b in briefs:
        q = b.quote
        if not q.ok or q.change_pct is None or q.as_of is None:
            continue
        key = _index_key(b.holding)
        symbol, name = INDEXES[key]
        if key not in cache:
            try:
                cache[key] = {d: float(c) for d, c in prices._yf_closes(symbol)}
            except Exception as e:        # 지수를 못 받아도 브리핑은 나가야 한다
                print("[시장 비교] {} 실패 → {}: {}".format(name, type(e).__name__, e))
                cache[key] = {}
        index_pct = _pct_on(cache[key], q.as_of)
        if index_pct is None:
            continue
        b.market_note = describe(q.change_pct, index_pct, name)
        done += 1
    return done
