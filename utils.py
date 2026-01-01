"""
Utility Functions Module
Helper functions for signal detection, formatting, and analysis
"""

import pandas as pd
import numpy as np
from datetime import timedelta


def detect_signal(indicator_name, value, current_price=None):
    """
    Detect bullish/bearish/neutral signal from indicator value
    
    Args:
        indicator_name: Name of the indicator
        value: Indicator value
        current_price: Current price (optional, for comparison indicators)
    
    Returns:
        Tuple: (emoji, sentiment_text)
    """
    if value is None or pd.isna(value):
        return "⚪", "Neutral"
    
    if indicator_name == "RSI":
        if value < 30:
            return "🟢", "Bullish"
        elif value < 40:
            return "🟡", "Neutral"
        elif value > 70:
            return "🔴", "Bearish"
        else:
            return "⚪", "Neutral"
    
    elif indicator_name == "ADX":
        if value > 25:
            return "🟢", "Strong"
        elif value > 20:
            return "🟡", "Moderate"
        else:
            return "⚪", "Weak"
    
    elif indicator_name == "Stochastics":
        if value < 20:
            return "🟢", "Bullish"
        elif value > 80:
            return "🔴", "Bearish"
        else:
            return "⚪", "Neutral"
    
    elif indicator_name == "BB_Position":
        if "Below Lower" in str(value):
            return "🟢", "Bullish"
        elif "Above Upper" in str(value):
            return "🔴", "Bearish"
        else:
            return "⚪", "Neutral"
    
    elif indicator_name == "VWAP" and current_price:
        diff_pct = ((current_price - value) / value) * 100
        if diff_pct < -1:
            return "🟢", "Below"
        elif diff_pct > 1:
            return "🔴", "Above"
        else:
            return "⚪", "Near"
    
    elif indicator_name == "EMA" and current_price:
        if current_price > value * 1.01:
            return "🟢", "Above"
        elif current_price < value * 0.99:
            return "🔴", "Below"
        else:
            return "⚪", "Near"
    
    elif indicator_name == "SMA" and current_price:
        if current_price > value:
            return "🟢", "Above"
        elif current_price < value:
            return "🔴", "Below"
        else:
            return "⚪", "At"
    
    return "⚪", "Neutral"


def calculate_time_in_zone(rsi_series, upper_threshold=70, lower_threshold=30):
    """
    Calculate duration RSI has spent in overbought/oversold zone
    
    Args:
        rsi_series: Pandas Series of RSI values
        upper_threshold: Overbought threshold
        lower_threshold: Oversold threshold
    
    Returns:
        Tuple: (duration, zone_type)
    """
    if len(rsi_series) < 2:
        return None, None
    
    current_rsi = rsi_series.iloc[-1]
    
    if current_rsi < lower_threshold:
        condition = rsi_series < lower_threshold
        zone_type = "oversold"
    elif current_rsi > upper_threshold:
        condition = rsi_series > upper_threshold
        zone_type = "overbought"
    else:
        return None, None
    
    crosses = condition.astype(int).diff()
    entry_points = crosses[crosses == 1].index
    
    if len(entry_points) == 0:
        return None, zone_type
    
    last_entry = entry_points[-1]
    time_in_zone = rsi_series.index[-1] - last_entry
    
    return time_in_zone, zone_type


def format_duration(td):
    """
    Format timedelta into readable string
    
    Args:
        td: Timedelta object
    
    Returns:
        String: Formatted duration
    """
    if td is None:
        return "N/A"
    
    total_hours = td.total_seconds() / 3600
    
    if total_hours < 24:
        return f"{total_hours:.1f}h"
    else:
        days = total_hours / 24
        return f"{days:.1f}d"


def aggregate_signals(signals):
    """
    Aggregate multiple signals into overall sentiment
    
    Args:
        signals: List of (emoji, sentiment) tuples
    
    Returns:
        String: Overall signal summary
    """
    if not signals:
        return "⚪ No Signals"
    
    bullish_count = sum(1 for s, txt in signals if s == "🟢")
    bearish_count = sum(1 for s, txt in signals if s == "🔴")
    total_signals = len(signals)
    
    if bullish_count >= total_signals * 0.67:
        return f"🟢 Strong Bullish ({bullish_count}/{total_signals})"
    elif bullish_count > bearish_count:
        return f"🟡 Bullish Bias ({bullish_count}/{total_signals})"
    elif bearish_count >= total_signals * 0.67:
        return f"🔴 Strong Bearish ({bearish_count}/{total_signals})"
    elif bearish_count > bullish_count:
        return f"🟠 Bearish Bias ({bearish_count}/{total_signals})"
    else:
        return f"⚪ Mixed ({bullish_count}B/{bearish_count}B)"


def style_rsi_value(val):
    """
    Apply color styling to RSI values
    
    Args:
        val: RSI value string
    
    Returns:
        String: CSS styling
    """
    try:
        v = float(val)
        if v < 30:
            return 'background-color: #28a745; color: white; font-weight: bold'
        elif v < 40:
            return 'background-color: #5cb85c; color: white'
        elif v > 70:
            return 'background-color: #dc3545; color: white; font-weight: bold'
        else:
            return ''
    except:
        return ''
