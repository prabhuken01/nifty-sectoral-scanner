"""
Data Loading Module
Handles Yahoo Finance data fetching with caching
"""

import yfinance as yf
import pandas as pd
from datetime import timedelta
import streamlit as st


@st.cache_data(ttl=3600)
def load_sector_data(tickers, target_date, period="3mo", interval="1d"):
    """
    Load historical data for multiple tickers from Yahoo Finance
    
    Args:
        tickers: Dictionary of {sector_name: ticker_symbol}
        target_date: Target date string (YYYY-MM-DD)
        period: Lookback period (1w, 1mo, 3mo, 6mo, 1y)
        interval: Data interval (1d, 1h)
    
    Returns:
        Dictionary of {sector_name: DataFrame}
    """
    data = {}
    
    days_map = {
        "1w": 30, 
        "1mo": 90, 
        "3mo": 150, 
        "6mo": 250, 
        "1y": 400
    }
    
    for name, ticker_sym in tickers.items():
        try:
            ticker = yf.Ticker(ticker_sym)
            
            # Calculate date range
            end_date = (pd.to_datetime(target_date) + timedelta(days=1)).strftime('%Y-%m-%d')
            start_date = (pd.to_datetime(target_date) - timedelta(days=days_map.get(period, 150))).strftime('%Y-%m-%d')
            
            # Fetch data
            df = ticker.history(start=start_date, end=end_date, interval=interval, prepost=False)
            
            if not df.empty:
                # Clean timezone info
                df.index = pd.to_datetime(df.index).tz_localize(None)
                
                # Filter to target date
                target_dt = pd.to_datetime(target_date)
                df = df[df.index <= target_dt]
                
                # Validate minimum data
                if df.empty or len(df) < 20:
                    continue
                
                data[name] = df
            
        except Exception as e:
            # Silent fail - don't break entire load
            pass
    
    return data


def validate_data(df, min_rows=20):
    """
    Validate DataFrame has sufficient data
    
    Args:
        df: DataFrame to validate
        min_rows: Minimum number of rows required
    
    Returns:
        Boolean: True if valid
    """
    if df is None or df.empty:
        return False
    
    if len(df) < min_rows:
        return False
    
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    if not all(col in df.columns for col in required_cols):
        return False
    
    return True
