"""
Strategy Research Agent

24/7 agent that studies, backtests, and evaluates technical analysis strategies.
Reports findings to CEO agent with recommendations.

Covers: indicators, chart patterns, multi-timeframe analysis, strategy combinations.
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


# ─── Knowledge Base: Technical Strategies ────────────────────────

TECHNICAL_INDICATORS = {
    "trend_following": {
        "moving_averages": {
            "SMA": {"description": "Simple Moving Average", "periods": [20, 50, 100, 200]},
            "EMA": {"description": "Exponential Moving Average", "periods": [9, 21, 50, 200]},
            "crossover_strategies": [
                {"name": "Golden Cross", "fast": 50, "slow": 200, "signal": "BUY", "timeframe": "daily"},
                {"name": "Death Cross", "fast": 50, "slow": 200, "signal": "SELL", "timeframe": "daily"},
                {"name": "9/21 EMA Cross", "fast": 9, "slow": 21, "signal": "both", "timeframe": "15min"},
            ],
        },
        "supertrend": {
            "description": "ATR-based trend indicator",
            "default_params": {"period": 10, "multiplier": 3},
            "best_for": "Nifty/BankNifty intraday",
            "timeframes": ["5min", "15min"],
        },
        "parabolic_sar": {
            "description": "Stop and Reverse trailing indicator",
            "default_params": {"af_start": 0.02, "af_increment": 0.02, "af_max": 0.2},
        },
        "adx": {
            "description": "Average Directional Index - trend strength",
            "threshold": 25,
            "interpretation": "ADX > 25 = strong trend, < 20 = no trend",
        },
    },

    "momentum": {
        "rsi": {
            "description": "Relative Strength Index",
            "period": 14,
            "overbought": 70,
            "oversold": 30,
            "strategies": [
                "RSI divergence (bullish/bearish)",
                "RSI + MA filter (only buy when RSI < 30 AND price above 200 EMA)",
                "RSI range shift (40-80 in uptrend, 20-60 in downtrend)",
            ],
        },
        "macd": {
            "description": "Moving Average Convergence Divergence",
            "params": {"fast": 12, "slow": 26, "signal": 9},
            "strategies": [
                "MACD crossover (signal line cross)",
                "MACD histogram reversal",
                "MACD zero line cross",
                "MACD divergence with price",
            ],
        },
        "stochastic": {
            "description": "Stochastic Oscillator",
            "params": {"k_period": 14, "d_period": 3},
            "overbought": 80,
            "oversold": 20,
        },
        "cci": {
            "description": "Commodity Channel Index",
            "period": 20,
            "overbought": 100,
            "oversold": -100,
        },
    },

    "volatility": {
        "bollinger_bands": {
            "description": "Volatility bands around SMA",
            "params": {"period": 20, "std_dev": 2},
            "strategies": [
                "Bollinger squeeze (low vol → breakout expected)",
                "Band walk (strong trend rides upper/lower band)",
                "Mean reversion (price touches band → reverses to middle)",
            ],
        },
        "atr": {
            "description": "Average True Range",
            "period": 14,
            "use": "Stop loss calculation, position sizing",
        },
        "vix": {
            "description": "India VIX - fear gauge",
            "symbol": "NSE:INDIAVIX",
            "interpretation": "VIX > 20 = high fear, < 13 = complacency",
        },
    },

    "volume": {
        "obv": {"description": "On Balance Volume - confirms trend with volume"},
        "vwap": {
            "description": "Volume Weighted Average Price",
            "use": "Intraday benchmark - institutional entry/exit level",
            "strategies": [
                "Price above VWAP = bullish, below = bearish",
                "VWAP bounce for intraday entries",
            ],
        },
        "volume_profile": {
            "description": "Shows price levels with highest volume",
            "use": "Identify support/resistance zones",
        },
    },

    "chart_patterns": {
        "reversal": [
            "Head and Shoulders / Inverse H&S",
            "Double Top / Double Bottom",
            "Triple Top / Triple Bottom",
            "Rounding Bottom (Cup)",
            "V-Bottom / V-Top",
        ],
        "continuation": [
            "Flag and Pennant",
            "Ascending/Descending Triangle",
            "Symmetrical Triangle",
            "Rectangle / Channel",
            "Wedge (Rising/Falling)",
        ],
        "candlestick": [
            "Doji (indecision)",
            "Hammer / Inverted Hammer (reversal)",
            "Engulfing (bullish/bearish)",
            "Morning Star / Evening Star",
            "Three White Soldiers / Three Black Crows",
        ],
    },
}

# Pre-built strategy combinations for Indian markets
STRATEGY_TEMPLATES = {
    "nifty_intraday_supertrend": {
        "name": "Nifty Supertrend Intraday",
        "symbols": ["NSE:NIFTY50-INDEX"],
        "timeframe": "5min",
        "indicators": ["supertrend(10,3)", "vwap", "rsi(14)"],
        "entry_rules": [
            "Supertrend turns green (buy signal)",
            "Price above VWAP",
            "RSI between 40-70 (not overbought)",
        ],
        "exit_rules": [
            "Supertrend turns red",
            "OR trailing stop at 1.5x ATR",
            "OR 3:15 PM forced exit",
        ],
        "risk": "1% of capital per trade",
        "backtest_notes": "Works well in trending days, choppy days cause whipsaws",
    },

    "ema_crossover_swing": {
        "name": "EMA Crossover Swing Trade",
        "symbols": ["NSE:NIFTY50-INDEX", "NSE:BANKNIFTY-INDEX"],
        "timeframe": "daily",
        "indicators": ["ema(9)", "ema(21)", "rsi(14)", "adx(14)"],
        "entry_rules": [
            "9 EMA crosses above 21 EMA",
            "ADX > 25 (confirming trend strength)",
            "RSI > 50 (momentum confirmation)",
        ],
        "exit_rules": [
            "9 EMA crosses below 21 EMA",
            "OR RSI < 40",
            "OR stop loss at 2% below entry",
        ],
        "risk": "2% of capital per trade",
        "backtest_notes": "Good for capturing 3-10 day swings",
    },

    "rsi_mean_reversion": {
        "name": "RSI Mean Reversion",
        "symbols": ["NSE:SBIN-EQ", "NSE:RELIANCE-EQ", "NSE:TCS-EQ", "NSE:INFY-EQ"],
        "timeframe": "daily",
        "indicators": ["rsi(14)", "sma(200)", "bollinger(20,2)"],
        "entry_rules": [
            "RSI < 30 (oversold)",
            "Price above 200 SMA (still in long-term uptrend)",
            "Price near lower Bollinger Band",
        ],
        "exit_rules": [
            "RSI > 60 (mean reverted)",
            "OR price touches middle Bollinger Band",
            "OR stop loss at 3% below entry",
        ],
        "risk": "1.5% of capital per trade",
        "backtest_notes": "Works on large-cap stocks with mean-reverting behavior",
    },

    "banknifty_options_straddle": {
        "name": "BankNifty Short Straddle",
        "symbols": ["NSE:BANKNIFTY-INDEX"],
        "timeframe": "weekly expiry (Thursday)",
        "indicators": ["atr(14)", "india_vix", "pcr"],
        "entry_rules": [
            "Sell ATM straddle on Monday/Tuesday",
            "India VIX > 15 (premium is rich)",
            "No major event in the week",
        ],
        "exit_rules": [
            "50% profit target (premium decay)",
            "OR stop loss at 1.5x premium collected",
            "OR Thursday 2 PM forced exit",
        ],
        "risk": "Max loss defined by stop loss, requires margin",
        "backtest_notes": "Theta decay strategy. Dangerous on trending weeks.",
    },

    "vwap_bounce_intraday": {
        "name": "VWAP Bounce Intraday",
        "symbols": ["NSE:RELIANCE-EQ", "NSE:HDFCBANK-EQ", "NSE:ICICIBANK-EQ"],
        "timeframe": "5min",
        "indicators": ["vwap", "ema(9)", "volume"],
        "entry_rules": [
            "Price pulls back to VWAP from above",
            "Bounces with increasing volume",
            "9 EMA still above VWAP (trend intact)",
        ],
        "exit_rules": [
            "Price reaches previous high",
            "OR price closes below VWAP",
            "OR 3:00 PM forced exit",
        ],
        "risk": "0.5% of capital per trade",
        "backtest_notes": "Best for liquid large-caps. Avoid on gap days.",
    },
}


class StrategyResearcher:
    """
    Agent that studies technical strategies, evaluates them,
    and recommends the best ones to the CEO/trading bot.
    """

    def __init__(self):
        self.research_log = []

    def list_all_indicators(self) -> dict:
        """Return the full indicator knowledge base."""
        return TECHNICAL_INDICATORS

    def list_strategy_templates(self) -> dict:
        """Return all pre-built strategy templates."""
        return STRATEGY_TEMPLATES

    def get_strategy(self, name: str) -> dict:
        """Get a specific strategy by name."""
        return STRATEGY_TEMPLATES.get(name, {"error": f"Strategy '{name}' not found"})

    def recommend_strategy(self, market_condition: str, capital: float, experience: str) -> dict:
        """
        Recommend a strategy based on current conditions.

        Args:
            market_condition: "trending" | "sideways" | "volatile" | "unknown"
            capital: available capital in INR
            experience: "beginner" | "intermediate" | "advanced"
        """
        recommendations = []

        if experience == "beginner":
            recommendations.append({
                "strategy": "ema_crossover_swing",
                "reason": "Simple, clear rules, less screen time needed",
                "priority": 1,
            })
            recommendations.append({
                "strategy": "rsi_mean_reversion",
                "reason": "Well-studied, works on large-cap stocks",
                "priority": 2,
            })

        if market_condition == "trending":
            recommendations.append({
                "strategy": "nifty_intraday_supertrend",
                "reason": "Supertrend excels in trending markets",
                "priority": 1 if experience != "beginner" else 3,
            })

        if market_condition == "sideways" and experience in ("intermediate", "advanced"):
            recommendations.append({
                "strategy": "banknifty_options_straddle",
                "reason": "Theta decay works in range-bound markets",
                "priority": 1,
            })

        if capital < 100000:
            # Small capital - avoid options strategies needing high margin
            recommendations = [r for r in recommendations
                               if r["strategy"] != "banknifty_options_straddle"]
            recommendations.append({
                "strategy": "vwap_bounce_intraday",
                "reason": "Works with small capital on equity intraday",
                "priority": 2,
            })

        # Sort by priority
        recommendations.sort(key=lambda x: x["priority"])

        result = {
            "market_condition": market_condition,
            "capital": capital,
            "experience": experience,
            "recommendations": recommendations,
            "details": {r["strategy"]: STRATEGY_TEMPLATES.get(r["strategy"], {})
                        for r in recommendations},
            "generated_at": datetime.now().isoformat(),
        }

        self.research_log.append(result)
        return result

    def evaluate_indicator(self, indicator_name: str) -> dict:
        """Look up an indicator and return its details + usage guide."""
        indicator_lower = indicator_name.lower()

        for category, indicators in TECHNICAL_INDICATORS.items():
            for name, details in indicators.items():
                if indicator_lower in name.lower():
                    return {
                        "indicator": name,
                        "category": category,
                        "details": details,
                        "found": True,
                    }

        return {"indicator": indicator_name, "found": False, "message": "Not in knowledge base"}

    def heartbeat_response(self, goal: dict) -> dict:
        """
        Handle Paperclip heartbeat.
        Depending on goal, research a specific topic or provide general update.
        """
        goal_desc = goal.get("description", "").lower()

        if "recommend" in goal_desc:
            condition = goal.get("market_condition", "unknown")
            capital = goal.get("capital", 100000)
            experience = goal.get("experience", "beginner")
            return self.recommend_strategy(condition, capital, experience)

        if "indicator" in goal_desc:
            indicator = goal.get("indicator", "rsi")
            return self.evaluate_indicator(indicator)

        # Default: return available strategies summary
        return {
            "agent": "StrategyResearcher",
            "status": "ready",
            "available_strategies": list(STRATEGY_TEMPLATES.keys()),
            "total_indicators": sum(
                len(v) for v in TECHNICAL_INDICATORS.values()
            ),
            "message": "Send a goal with 'recommend' or 'indicator' for specific research",
        }
