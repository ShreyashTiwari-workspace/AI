"""Deterministic Telegram formatters for analysis, quick scan, and option trade."""
from __future__ import annotations

from app.core.analyzer import AnalysisResult


HR = "━" * 35


def _dir_emoji(direction: str) -> str:
    return {"BUY": "🟢", "SELL": "🔴", "NO TRADE": "⚪"}.get(direction, "⚪")


def render_analysis_fallback(r: AnalysisResult) -> str:
    d = _dir_emoji(r.direction)
    gs = r.groups
    bias = _market_bias(r)
    iv_state = r.options.get("iv_metrics", {}).get("iv_state", "")

    lines = [
        HR,
        f"📊 AI TRADING CO-PILOT | {r.instrument} ANALYSIS",
        f"🕐 Time: {r.ts.strftime('%H:%M')} IST | Session: {r.session}",
        HR,
        "",
        "🔍 SECTION 1: WHAT WE SEE",
        (
            f"{r.instrument} spot is {r.spot_price:.2f}. "
            f"Trend: {gs['trend']['state']}. Momentum: {gs['momentum']['state']}. "
            f"Volume: {gs['volume']['state']}. Volatility: {gs['volatility']['state']}. "
            f"Pattern: {r.pattern['name']} ({r.pattern['confidence']}). Regime: {r.regime}."
        ),
        "",
        "📐 SECTION 2: WHY THIS MAKES SENSE",
        (
            f"1. MTFS: {r.mtfs:+.2f}; IIS: {r.iis_primary_tf:+.1f}; "
            f"FCS: {r.fcs:+.1f}; confidence: {r.confidence_pct:.0f}%."
        ),
        (
            f"2. Options score: {r.options['score']:+.1f}; "
            f"IV Rank: {_fmt_optional(r.iv_rank)}"
            + (f" ({iv_state})." if iv_state else ".")
        ),
        f"3. Pattern score: {r.pattern['score']:+.0f}; news sentiment: {r.news_sentiment:+.2f}.",
        "",
        "📋 SECTION 3: TRADE PLAN",
        f"{d} TRADE TYPE: {r.trade_type}",
        f"{d} DIRECTION: {r.direction}",
    ]

    if r.direction != "NO TRADE" and r.risk.get("allow", True):
        lines.extend([
            f"🟢 ENTRY: {r.entry_price:.2f}",
            f"🟢 STOP LOSS: {r.stop_loss:.2f}",
            f"🟢 TARGET 1: {r.target_1:.2f}",
            f"🟢 TARGET 2: {r.target_2:.2f}",
            f"🟢 RISK:REWARD: {r.risk_reward:.2f}:1",
            f"🟢 POSITION SIZE: {r.position['lots']} lots ({r.position['units']} units)",
            f"🟢 MAX LOSS: Rs {r.position['risk_rs']:.0f}",
        ])
        if r.options.get("strategy"):
            s = r.options["strategy"]
            lines.append(f"🧠 STRATEGY: {s['strategy']} ({s['iv_state']})")
    else:
        lines.extend([
            f"🚫 No trade ticket generated. Bias: {bias}.",
            f"📍 Watch spot: {r.spot_price:.2f} | FCS: {r.fcs:+.1f} | MTFS: {r.mtfs:+.2f}",
        ])
        if r.options.get("strategy"):
            s = r.options["strategy"]
            lines.append(f"🧠 Strategy if trading: {s['strategy']} ({s['iv_state']})")

    lines.extend(["", "⚠️ SECTION 4: RISK FACTORS"])
    if r.iv_rank is not None:
        lines.append(f"* IV Rank: {r.iv_rank:.0f}" + (f" ({iv_state})" if iv_state else ""))
    if r.vix is not None:
        lines.append(f"* India VIX: {r.vix:.2f}")
    for warning in r.warnings:
        lines.append(f"* {warning}")
    for reason in r.rejected_reasons:
        if reason != "Direction = NO TRADE":
            lines.append(f"* Blocked: {reason}")
    if not r.warnings and not [x for x in r.rejected_reasons if x != "Direction = NO TRADE"]:
        lines.append("* No hard-risk block beyond low conviction.")

    lines.extend(["", "🚫 SECTION 5: AVOID IF"])
    if r.direction == "BUY":
        lines.append(f"* Price closes below {r.stop_loss:.2f} on 15m candle")
    elif r.direction == "SELL":
        lines.append(f"* Price closes above {r.stop_loss:.2f} on 15m candle")
    else:
        lines.append("* FCS stays between -35 and +35")
        lines.append("* No 15m candle close confirms breakout or breakdown")
    lines.append("* High-impact macro event is due within 30 minutes")

    conviction = "HIGH" if abs(r.fcs) >= 60 else "MODERATE" if abs(r.fcs) >= 35 else "LOW"
    lines.extend([
        "",
        "✅ SECTION 6: FINAL ADVICE",
        (
            f"{conviction} conviction. Current action: {r.direction}. "
            f"Do not force a trade unless confirmation improves. "
            "This is decision support — all trades carry risk."
        ),
        HR,
    ])
    return "\n".join(lines)


def render_quick(r: AnalysisResult) -> str:
    emoji = {"BUY": "🟢 BULLISH", "SELL": "🔴 BEARISH", "NO TRADE": "⚪ NEUTRAL"}[r.direction]
    lines = [
        f"⚡ QUICK SCAN | {r.instrument} | {r.ts.strftime('%H:%M')} IST",
        f"Direction: {emoji} (Confidence: {r.confidence_pct:.0f}%)",
        f"Trade Type: {r.trade_type}",
        f"Spot: {r.spot_price:.2f}",
    ]
    if r.direction != "NO TRADE":
        lines.extend([
            f"Entry: {r.entry_price:.2f}",
            f"SL: {r.stop_loss:.2f}",
            f"Target: {r.target_1:.2f} -> {r.target_2:.2f}",
        ])
    else:
        lines.append(f"Bias: {_market_bias(r)} | FCS {r.fcs:+.1f}")
    if r.iv_rank is not None:
        s = r.options.get("strategy", {}).get("strategy", "")
        lines.append(f"IV Rank: {r.iv_rank:.0f} -> {s}")
    return "\n".join(lines)


def render_options_trade(
    *, instrument: str, option_type: str, strike: float,
    premium: float, delta: float, gamma: float, theta: float, vega: float,
    iv: float, iv_rank: float, breakeven: float, verdict: str,
    caution: str, strategy_note: str,
) -> str:
    return "\n".join([
        f"🎯 OPTIONS ANALYSIS | {instrument} {strike:.0f} {option_type}",
        f"Current Premium: Rs {premium:.2f}",
        f"Delta: {delta:.3f}",
        f"Gamma: {gamma:.4f}",
        f"Theta: Rs {theta:.2f}/day",
        f"Vega: Rs {vega:.2f} per 1% IV",
        f"Breakeven: {breakeven:.2f}",
        f"IV at Strike: {iv * 100:.1f}% | IV Rank: {iv_rank:.0f}",
        "",
        f"VERDICT: {verdict}",
        f"CAUTION: {caution}",
        f"STRATEGY: {strategy_note}",
    ])


def _market_bias(r: AnalysisResult) -> str:
    if r.fcs >= 15:
        return "bullish watchlist, wait for confirmation"
    if r.fcs <= -15:
        return "bearish watchlist, wait for confirmation"
    return "neutral/choppy"


def _fmt_optional(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0f}"
