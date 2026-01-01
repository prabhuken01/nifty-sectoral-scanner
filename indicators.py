"""
Technical Indicators Module
All indicator calculations and technical analysis logic
"""

import pandas as pd
import numpy as np


def calculate_rsi(prices, period=14):
    """
    Calculate Relative Strength Index (RSI)
    
    Args:
        prices: Pandas Series of closing prices
        period: RSI period (default: 14)
    
    Returns:
        Pandas Series of RSI values
    """
    if len(prices) < period + 1:
        return pd.Series([np.nan] * len(prices), index=prices.index)
    
    delta = prices.diff()
    gain = delta.clip(lower=0).ewm(span=period, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(span=period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    
    return 100 - (100 / (1 + rs))


def calculate_bollinger_bands(prices, period=20, std=2):
    """
    Calculate Bollinger Bands with position analysis
    
    Args:
        prices: Pandas Series of closing prices
        period: Moving average period (default: 20)
        std: Standard deviation multiplier (default: 2)
    
    Returns:
        Tuple: (upper_band, middle_band, lower_band, position_info)
    """
    if len(prices) < period:
        return None, None, None, None
    
    sma = prices.rolling(period).mean()
    std_dev = prices.rolling(period).std()
    upper = sma + (std_dev * std)
    lower = sma - (std_dev * std)
    
    current_price = prices.iloc[-1]
    upper_val = upper.iloc[-1]
    lower_val = lower.iloc[-1]
    mid_val = sma.iloc[-1]
    
    # Calculate position within bands
    if current_price > upper_val:
        bb_position = "🔴 Above Upper"
        position_pct = ((current_price - upper_val) / upper_val) * 100
        position_detail = f"{position_pct:.1f}% above"
    elif current_price < lower_val:
        bb_position = "🟢 Below Lower"
        position_pct = ((lower_val - current_price) / lower_val) * 100
        position_detail = f"{position_pct:.1f}% below"
    else:
        band_range = upper_val - lower_val
        position_in_band = (current_price - lower_val) / band_range
        
        if position_in_band > 0.75:
            bb_position = "🟡 Upper Range"
            position_detail = f"{position_in_band*100:.0f}% of band"
        elif position_in_band < 0.25:
            bb_position = "🟡 Lower Range"
            position_detail = f"{position_in_band*100:.0f}% of band"
        else:
            bb_position = "⚪ Middle"
            position_detail = f"{position_in_band*100:.0f}% of band"
    
    return upper_val, mid_val, lower_val, (bb_position, position_detail)


def calculate_atr(df, period=14):
    """
    Calculate Average True Range (ATR)
    
    Args:
        df: DataFrame with High, Low, Close columns
        period: ATR period (default: 14)
    
    Returns:
        Float: Current ATR value
    """
    if len(df) < period + 1:
        return None
    
    high = df['High']
    low = df['Low']
    close = df['Close']
    
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    
    return atr.iloc[-1] if not atr.empty and not pd.isna(atr.iloc[-1]) else None


def calculate_adx(df, period=14):
    """
    Calculate Average Directional Index (ADX)
    
    Args:
        df: DataFrame with High, Low, Close columns
        period: ADX period (default: 14)
    
    Returns:
        Tuple: (adx_value, trend_strength)
    """
    if len(df) < period + 1:
        return None, None
    
    high = df['High']
    low = df['Low']
    close = df['Close']
    
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0
    
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    atr = tr.rolling(period).mean()
    plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
    
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = dx.rolling(period).mean()
    
    adx_val = adx.iloc[-1] if not adx.empty and not pd.isna(adx.iloc[-1]) else None
    
    if adx_val:
        if adx_val > 25:
            trend = "Strong"
        elif adx_val > 20:
            trend = "Moderate"
        else:
            trend = "Weak"
    else:
        trend = None
    
    return adx_val, trend


def calculate_stochastic(df, period=14):
    """
    Calculate Stochastic Oscillator
    
    Args:
        df: DataFrame with High, Low, Close columns
        period: Stochastic period (default: 14)
    
    Returns:
        Float: Current Stochastic %K value
    """
    if len(df) < period:
        return None
    
    low_min = df['Low'].rolling(period).min()
    high_max = df['High'].rolling(period).max()
    
    k = 100 * ((df['Close'] - low_min) / (high_max - low_min))
    return k.iloc[-1] if not k.empty and not pd.isna(k.iloc[-1]) else None


def calculate_vwap(df, lookback=20):
    """
    Calculate Volume Weighted Average Price (VWAP)
    Uses recent data for more relevant calculation
    
    Args:
        df: DataFrame with High, Low, Close, Volume columns
        lookback: Number of recent bars to use (default: 20)
    
    Returns:
        Float: VWAP value
    """
    if len(df) < 2:
        return None
    
    recent_df = df.tail(min(lookback, len(df)))
    typical_price = (recent_df['High'] + recent_df['Low'] + recent_df['Close']) / 3
    
    cumulative_tp_vol = (typical_price * recent_df['Volume']).sum()
    cumulative_vol = recent_df['Volume'].sum()
    
    if cumulative_vol > 0:
        return cumulative_tp_vol / cumulative_vol
    return None


def calculate_sma(prices, period=200):
    """
    Calculate Simple Moving Average (SMA)
    
    Args:
        prices: Pandas Series of closing prices
        period: SMA period (default: 200)
    
    Returns:
        Float: Current SMA value
    """
    if len(prices) < period:
        return None
    return prices.rolling(period).mean().iloc[-1]


def calculate_ema(prices, period=20):
    """
    Calculate Exponential Moving Average (EMA)
    
    Args:
        prices: Pandas Series of closing prices
        period: EMA period (default: 20)
    
    Returns:
        Float: Current EMA value
    """
    if len(prices) < period:
        return None
    return prices.ewm(span=period, adjust=False).mean().iloc[-1]


def calculate_volume_ratio(df, period=20):
    """
    Calculate volume ratio vs average
    
    Args:
        df: DataFrame with Volume column
        period: Averaging period (default: 20)
    
    Returns:
        Tuple: (volume_ratio, volume_class)
    """
    try:
        volume = df['Volume']
        avg_vol = volume.rolling(period).mean().iloc[-1] if len(volume) >= period else volume.mean()
        vol_ratio = volume.iloc[-1] / avg_vol if avg_vol > 0 and not pd.isna(avg_vol) else None
        
        if vol_ratio and vol_ratio < 0.9:
            vol_class = "🔴 Weak"
        elif vol_ratio and vol_ratio > 1.1:
            vol_class = "🟢 Strong"
        else:
            vol_class = "⚪ Normal"
        
        return vol_ratio, vol_class
    except:
        return None, "⚪ N/A"
