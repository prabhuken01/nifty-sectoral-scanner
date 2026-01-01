"""
Nifty Sectoral Scanner v5.2 - Main Application
Professional RSI-based sectoral rotation analysis
"""

import streamlit as st
import pandas as pd
from datetime import datetime

# Import custom modules
from config import SECTORS, SECTOR_INDICATORS, APP_CONFIG, INDICATOR_PARAMS
from data_loader import load_sector_data
from indicators import (
    calculate_rsi, calculate_bollinger_bands, calculate_atr,
    calculate_adx, calculate_stochastic, calculate_vwap,
    calculate_sma, calculate_ema, calculate_volume_ratio
)
from utils import (
    detect_signal, calculate_time_in_zone, format_duration,
    aggregate_signals, style_rsi_value
)

# Indicator Explanations (for tooltips)
INDICATOR_EXPLANATIONS = {
    'RSI': 'Relative Strength Index: Momentum oscillator (0-100). <30 = Oversold, >70 = Overbought',
    'BB': 'Bollinger Bands: Volatility indicator. Price near upper = overbought, near lower = oversold',
    'BB_Width': 'Bollinger Band Width: Measures volatility. Low width = consolidation/squeeze',
    'ATR': 'Average True Range: Measures volatility in price movement. Higher = more volatile',
    'ADX': 'Average Directional Index: Trend strength. >25 = strong trend, <20 = weak/ranging',
    'EMA': 'Exponential Moving Average: Trend indicator. Price above EMA = bullish, below = bearish',
    'SMA': 'Simple Moving Average: Long-term trend. Price above = uptrend, below = downtrend',
    'Stochastic': 'Stochastic Oscillator: Momentum indicator. <20 = oversold, >80 = overbought',
    'VWAP': 'Volume Weighted Average Price: Average price weighted by volume. Price below VWAP = potential value',
    'Volume': 'Volume Ratio: Current volume vs 20-day average. >1.5x = high activity',
    'Signal': 'Aggregated signal from all indicators: 🟢 Bullish | 🔴 Bearish | ⚪ Mixed'
}


def calc_rsi_metrics(df, name, use_median=False):
    """Calculate RSI-based metrics for ranking"""
    if len(df) < 20:
        return None
    
    close = df['Close']
    rsi_series = calculate_rsi(close, INDICATOR_PARAMS['RSI']['period']).dropna()
    
    if len(rsi_series) < 15:
        return None
    
    current_rsi = rsi_series.iloc[-1]
    hist_center_rsi = rsi_series.median() if use_median else rsi_series.mean()
    center_type = "Median" if use_median else "Mean"
    
    duration, zone_type = calculate_time_in_zone(
        rsi_series,
        INDICATOR_PARAMS['RSI']['overbought'],
        INDICATOR_PARAMS['RSI']['oversold']
    )
    duration_str = format_duration(duration)
    
    # RSI Classification
    if current_rsi < 30:
        severity = "🔴 OVERSOLD"
        rsi_depth = 30 - current_rsi
        status_detail = f"{severity} | Depth: {rsi_depth:.1f} pts | Duration: {duration_str}"
    elif current_rsi < 40:
        severity = "🟠 Near Oversold"
        rsi_depth = 40 - current_rsi
        status_detail = f"{severity} | {rsi_depth:.1f} pts from 40"
    elif current_rsi > 75:
        severity = "🟢 OVERBOUGHT"
        rsi_depth = current_rsi - 75
        status_detail = f"{severity} | Depth: {rsi_depth:.1f} pts | Duration: {duration_str}"
    elif current_rsi > 70:
        severity = "🟡 Near Overbought"
        rsi_depth = current_rsi - 70
        status_detail = f"{severity} | {rsi_depth:.1f} pts from 70"
    else:
        severity = "⚪ NEUTRAL"
        status_detail = f"{severity} | Zone: 40-70"
    
    vol_ratio, vol_class = calculate_volume_ratio(df)
    
    return {
        'name': name,
        'RSI': current_rsi,
        'Hist_Center': hist_center_rsi,
        'Center_Type': center_type,
        'Status_Detail': status_detail,
        'Vol_Ratio': vol_ratio,
        'Vol_Class': vol_class
    }


def analyze_sector_comprehensive(df, sector_name):
    """Comprehensive sector analysis with relevant indicators"""
    if len(df) < 20:
        return None
    
    sector_config = SECTOR_INDICATORS.get(sector_name, {
        'primary': 'Trend',
        'indicators': ['BB', 'RSI'],
        'chart_pattern': 'Standard',
        'logic': 'General analysis'
    })
    
    close = df['Close']
    current_price = close.iloc[-1]
    
    indicators_data = {}
    signals = []
    
    # Always calculate Bollinger Bands
    bb_upper, bb_mid, bb_lower, bb_pos = calculate_bollinger_bands(
        close,
        INDICATOR_PARAMS['BB']['period'],
        INDICATOR_PARAMS['BB']['std']
    )
    if bb_upper:
        bb_width = ((bb_upper - bb_lower) / bb_mid) * 100
        indicators_data['BB_Width'] = f"{bb_width:.2f}%"
        indicators_data['BB_Position'] = f"{bb_pos[0]} | {bb_pos[1]}"
        
        signal, sentiment = detect_signal("BB_Position", bb_pos[0])
        if sentiment != "Neutral":
            signals.append((signal, sentiment))
    
    # Calculate only relevant indicators for this sector
    relevant_indicators = sector_config['indicators']
    
    if 'RSI' in relevant_indicators:
        rsi_series = calculate_rsi(close, INDICATOR_PARAMS['RSI']['period']).dropna()
        if len(rsi_series) > 0:
            rsi_val = rsi_series.iloc[-1]
            indicators_data['RSI'] = f"{rsi_val:.1f}"
            signal, sentiment = detect_signal("RSI", rsi_val)
            if sentiment != "Neutral":
                signals.append((signal, sentiment))
    
    if 'ATR' in relevant_indicators:
        atr = calculate_atr(df, INDICATOR_PARAMS['ATR']['period'])
        if atr:
            indicators_data['ATR'] = f"{atr:.2f}"
    
    if 'ADX' in relevant_indicators:
        adx_val, trend = calculate_adx(df, INDICATOR_PARAMS['ADX']['period'])
        if adx_val:
            indicators_data['ADX'] = f"{adx_val:.1f} ({trend})"
            signal, sentiment = detect_signal("ADX", adx_val)
            signals.append((signal, sentiment))
    
    if 'EMA' in relevant_indicators:
        ema = calculate_ema(close, INDICATOR_PARAMS['EMA']['period'])
        if ema:
            indicators_data['EMA20'] = f"{ema:.2f}"
            signal, sentiment = detect_signal("EMA", ema, current_price)
            if sentiment != "Near":
                signals.append((signal, f"Price {sentiment} EMA"))
    
    if 'Stochastics' in relevant_indicators:
        stoch = calculate_stochastic(df, INDICATOR_PARAMS['STOCH']['period'])
        if stoch:
            indicators_data['Stochastic'] = f"{stoch:.1f}"
            signal, sentiment = detect_signal("Stochastics", stoch)
            if sentiment != "Neutral":
                signals.append((signal, sentiment))
    
    if 'VWAP' in relevant_indicators:
        vwap = calculate_vwap(df, INDICATOR_PARAMS['VWAP']['lookback'])
        if vwap:
            price_vs_vwap = ((current_price - vwap) / vwap) * 100
            indicators_data['VWAP'] = f"₹{vwap:.2f}"
            indicators_data['Price_vs_VWAP'] = f"{price_vs_vwap:+.2f}%"
            signal, sentiment = detect_signal("VWAP", vwap, current_price)
            if sentiment != "Near":
                signals.append((signal, f"Price {sentiment} VWAP"))
    
    if 'SMA' in relevant_indicators:
        sma = calculate_sma(close, INDICATOR_PARAMS['SMA']['period'])
        if sma:
            indicators_data['SMA200'] = f"{sma:.2f}"
            signal, sentiment = detect_signal("SMA", sma, current_price)
            if sentiment != "At":
                signals.append((signal, f"Price {sentiment} SMA"))
    
    if 'Volume' in relevant_indicators:
        vol_ratio, _ = calculate_volume_ratio(df)
        if vol_ratio:
            indicators_data['Volume_Ratio'] = f"{vol_ratio:.2f}x"
    
    overall_signal = aggregate_signals(signals)
    
    return {
        'Sector': sector_name,
        'Primary': sector_config['primary'],
        'Signal': overall_signal,
        'Price': f"₹{current_price:.2f}",
        **indicators_data,
        'Pattern': sector_config['chart_pattern'],
        'Logic': sector_config['logic']
    }


# === STREAMLIT UI ===
st.set_page_config(
    layout=APP_CONFIG['layout'],
    page_title=APP_CONFIG['page_title']
)

st.title(f"🎯 {APP_CONFIG['title']} - Professional Edition")
st.markdown("*100% RSI Ranking | Sector-Specific Analysis | Signal Aggregation*")

# Sidebar Configuration
st.sidebar.header("⚙️ Configuration")

date_input = st.sidebar.date_input("Select Date", value=datetime.now().date())
interval = st.sidebar.selectbox("Interval", ["1d", "1h"], index=0)
period = st.sidebar.selectbox("Lookback", ["1w", "1mo", "3mo", "6mo", "1y"], index=2)
center_method = st.sidebar.radio("RSI Center", ["Mean (Average)", "Median"], index=0)
use_median = (center_method == "Median")

if st.sidebar.button("🔄 Refresh Data", type="primary"):
    st.cache_data.clear()

st.sidebar.markdown("---")
st.sidebar.markdown("""
### ✨ Features:
✅ 100% RSI Ranking  
✅ Sector-Specific Indicators  
✅ Signal Aggregation  
✅ Fixed VWAP Calculation  
✅ BB Position Granularity  
✅ Clean Output  
✅ Historical Backtesting  
✅ Hover Tooltips
""")

# Indicator Help Section
with st.sidebar.expander("ℹ️ Indicator Guide"):
    st.markdown("**📊 Key Indicators:**")
    st.markdown("• **RSI**: Momentum (30/70 levels)")
    st.markdown("• **BB**: Volatility bands")
    st.markdown("• **ADX**: Trend strength")
    st.markdown("• **ATR**: Price volatility")
    st.markdown("• **VWAP**: Volume-weighted price")
    st.markdown("• **EMA/SMA**: Trend direction")
    st.markdown("• **Stochastic**: Momentum oscillator")
    st.markdown("\n*Hover over indicators in tables for details*")

# Load Data
st.markdown("---")
with st.spinner("📡 Loading sectoral data..."):
    data = load_sector_data(SECTORS, date_input.strftime("%Y-%m-%d"), period, interval)

if data:
    st.success(f"✅ Loaded {len(data)}/{len(SECTORS)} sectors | {interval.upper()} | {period}")
    
    # === SECTION 1: RSI RANKING ===
    st.markdown("---")
    st.subheader("🏆 Sectoral Rankings (100% RSI-Based)")
    
    with st.expander("ℹ️ Understanding RSI Rankings", expanded=False):
        st.markdown("""
        **RSI (Relative Strength Index)** measures momentum on a 0-100 scale:
        - **< 30**: 🔴 **OVERSOLD** - Potential reversal upward (buying opportunity)
        - **30-40**: 🟠 Near oversold zone
        - **40-70**: ⚪ Neutral zone
        - **70-75**: 🟡 Near overbought zone
        - **> 75**: 🟢 **OVERBOUGHT** - Potential reversal downward
        
        Sectors are ranked from **lowest RSI (most oversold)** to **highest RSI (most overbought)**.
        """)
    
    with st.spinner("🧮 Computing rankings..."):
        metrics = [calc_rsi_metrics(df, name, use_median) for name, df in data.items()]
        metrics = [m for m in metrics if m is not None]
        
        if metrics:
            sorted_metrics = sorted(metrics, key=lambda x: x['RSI'])
            
            rank_data = []
            for rank, m in enumerate(sorted_metrics, 1):
                rank_data.append({
                    'Rank': rank,
                    'Sector': m['name'],
                    'RSI': f"{m['RSI']:.1f}",
                    'Status': m['Status_Detail'],
                    f'Hist {m["Center_Type"]}': f"{m['Hist_Center']:.2f}",
                    'Volume': f"{m['Vol_Ratio']:.2f}x {m['Vol_Class']}" if m['Vol_Ratio'] else "N/A"
                })
            
            df_rank = pd.DataFrame(rank_data)
            
            st.dataframe(
                df_rank.style.applymap(style_rsi_value, subset=['RSI']),
                use_container_width=True,
                height=450
            )
            
            csv1 = df_rank.to_csv(index=False)
            st.download_button(
                "📥 Download Rankings CSV",
                csv1,
                f"rsi_rankings_{interval}_{date_input}.csv",
                "text/csv",
                key="download_rankings"
            )
        else:
            st.warning("⚠️ No RSI metrics calculated")
    
    # === SECTION 2: COMPREHENSIVE ANALYSIS ===
    st.markdown("---")
    st.subheader("📊 Comprehensive Sector Analysis (Multi-Indicator)")
    
    with st.expander("ℹ️ Understanding Multi-Indicator Analysis", expanded=False):
        st.markdown("""
        **Each sector uses specific indicators** based on its market behavior:
        
        | Sector Type | Primary Focus | Key Indicators | Why? |
        |------------|---------------|----------------|------|
        | **Financials** | Volatility | BB, ATR | Reactive to news, compression = breakout setup |
        | **Trend Sectors** (IT, Pharma) | Persistence | ADX, EMA | Long orderly moves in channels |
        | **Momentum** (Auto, Metals) | Speed | RSI, Stoch, VWAP | Quick moves, parabolic growth |
        | **Mean Reversion** (FMCG) | Snap-back | BB, RSI, SMA | Rubber-band effect from extremes |
        
        **Signal Aggregation Logic:**
        - 🟢 **Strong Bullish**: 67%+ indicators bullish
        - 🟡 **Bullish Bias**: More bullish than bearish
        - 🔴 **Strong Bearish**: 67%+ indicators bearish
        - 🟠 **Bearish Bias**: More bearish than bullish
        - ⚪ **Mixed**: Equal signals or neutral
        """)
    
    with st.spinner("🧮 Analyzing sectors comprehensively..."):
        comprehensive_data = []
        
        for name, df in data.items():
            result = analyze_sector_comprehensive(df, name)
            if result:
                comprehensive_data.append(result)
        
        if comprehensive_data:
            df_comp = pd.DataFrame(comprehensive_data)
            
            # Reorder columns for better readability
            priority_cols = ['Sector', 'Primary', 'Signal', 'Price', 'BB_Width', 'BB_Position']
            other_cols = [c for c in df_comp.columns 
                         if c not in priority_cols and c not in ['Pattern', 'Logic']]
            final_order = priority_cols + other_cols + ['Pattern', 'Logic']
            final_order = [c for c in final_order if c in df_comp.columns]
            
            df_comp = df_comp[final_order]
            
            # Display with Streamlit native dataframe with column config for tooltips
            st.markdown("*📌 Hover over column headers for explanations*")
            
            st.dataframe(
                df_comp,
                use_container_width=True,
                height=600,
                column_config={
                    "Sector": st.column_config.TextColumn("Sector", help="Nifty sectoral index"),
                    "Primary": st.column_config.TextColumn("Primary", help="Primary analysis type for this sector"),
                    "Signal": st.column_config.TextColumn("Signal", help=INDICATOR_EXPLANATIONS['Signal']),
                    "Price": st.column_config.TextColumn("Price", help="Current closing price"),
                    "BB_Width": st.column_config.TextColumn("BB Width", help=INDICATOR_EXPLANATIONS['BB_Width']),
                    "BB_Position": st.column_config.TextColumn("BB Position", help=INDICATOR_EXPLANATIONS['BB']),
                    "RSI": st.column_config.TextColumn("RSI", help=INDICATOR_EXPLANATIONS['RSI']),
                    "ATR": st.column_config.TextColumn("ATR", help=INDICATOR_EXPLANATIONS['ATR']),
                    "ADX": st.column_config.TextColumn("ADX", help=INDICATOR_EXPLANATIONS['ADX']),
                    "EMA20": st.column_config.TextColumn("EMA20", help=INDICATOR_EXPLANATIONS['EMA']),
                    "Stochastic": st.column_config.TextColumn("Stochastic", help=INDICATOR_EXPLANATIONS['Stochastic']),
                    "VWAP": st.column_config.TextColumn("VWAP", help=INDICATOR_EXPLANATIONS['VWAP']),
                    "Price_vs_VWAP": st.column_config.TextColumn("Price vs VWAP", help="Percentage difference from VWAP"),
                    "SMA200": st.column_config.TextColumn("SMA200", help=INDICATOR_EXPLANATIONS['SMA']),
                    "Volume_Ratio": st.column_config.TextColumn("Volume", help=INDICATOR_EXPLANATIONS['Volume']),
                    "Pattern": st.column_config.TextColumn("Pattern", help="Expected chart pattern for this sector"),
                    "Logic": st.column_config.TextColumn("Logic", help="Market behavior logic for this sector type")
                }
            )
            csv2 = df_comp.to_csv(index=False)
            st.download_button(
                "📥 Download Comprehensive Analysis CSV",
                csv2,
                f"comprehensive_analysis_{interval}_{date_input}.csv",
                "text/csv",
                key="download_comprehensive"
            )
            
            # === SECTION 3: DETAILED INSIGHTS ===
            st.markdown("---")
            st.subheader("🔍 Sector-Wise Detailed Insights")
            
            selected_sectors = st.multiselect(
                "Select sectors for detailed breakdown:",
                [row['Sector'] for row in comprehensive_data],
                default=[row['Sector'] for row in comprehensive_data[:3]],
                help="Choose which sectors to analyze in detail"
            )
            
            if selected_sectors:
                for sector_name in selected_sectors:
                    sector_data = next((item for item in comprehensive_data if item['Sector'] == sector_name), None)
                    
                    if sector_data:
                        with st.expander(f"📌 {sector_name} - Detailed View", expanded=True):
                            # Get sector configuration for explanation
                            sector_config = SECTOR_INDICATORS.get(sector_name, {})
                            
                            # Display why these indicators matter for this sector
                            if sector_config:
                                st.info(f"""
                                **Why these indicators for {sector_name}?**
                                - **Primary Focus**: {sector_config.get('primary', 'N/A')}
                                - **Key Indicators**: {', '.join(sector_config.get('indicators', []))}
                                - **Expected Pattern**: {sector_config.get('chart_pattern', 'N/A')}
                                - **Market Logic**: {sector_config.get('logic', 'N/A')}
                                """)
                            
                            # Header metrics
                            col1, col2, col3 = st.columns(3)
                            
                            with col1:
                                st.metric(
                                    "Primary Type", 
                                    sector_data['Primary'],
                                    help="The main analytical approach for this sector"
                                )
                                st.metric("Current Price", sector_data['Price'])
                            
                            with col2:
                                st.metric(
                                    "Signal Summary", 
                                    sector_data['Signal'],
                                    help=INDICATOR_EXPLANATIONS['Signal']
                                )
                                if 'BB_Width' in sector_data:
                                    st.metric(
                                        "BB Width", 
                                        sector_data['BB_Width'],
                                        help=INDICATOR_EXPLANATIONS['BB_Width']
                                    )
                            
                            with col3:
                                st.metric(
                                    "Chart Pattern", 
                                    sector_data['Pattern'],
                                    help="Expected price pattern for this sector type"
                                )
                            
                            # Indicators with explanations in two columns
                            st.markdown("**📊 Technical Indicators:**")
                            
                            indicator_cols = [k for k in sector_data.keys() 
                                            if k not in ['Sector', 'Primary', 'Signal', 'Price', 
                                                        'Pattern', 'Logic']]
                            
                            ind_col1, ind_col2 = st.columns(2)
                            
                            for i, ind in enumerate(indicator_cols):
                                with ind_col1 if i % 2 == 0 else ind_col2:
                                    # Get explanation for this indicator
                                    explanation = INDICATOR_EXPLANATIONS.get(ind.split('_')[0], "Technical indicator")
                                    
                                    # Create styled box with tooltip
                                    st.markdown(f"""
                                    <div style="
                                        border-left: 3px solid #1f77b4; 
                                        padding: 10px; 
                                        margin: 5px 0; 
                                        background-color: #f0f2f6;
                                        border-radius: 5px;
                                    " title="{explanation}">
                                        <strong>{ind}:</strong> {sector_data[ind]}<br>
                                        <small style="color: #666;">{explanation[:80]}...</small>
                                    </div>
                                    """, unsafe_allow_html=True)
                            
                            # Market logic commentary
                            st.markdown("**💡 Market Behavior Logic:**")
                            st.success(sector_data['Logic'])
                            
                            # Additional context based on primary type
                            st.markdown("**🎯 Trading Implications:**")
                            primary_type = sector_data['Primary']
                            
                            if primary_type == 'Volatility':
                                st.warning("""
                                **Volatility-Focused Sectors:**
                                - Watch for BB squeeze (low width) → Anticipate breakout
                                - ATR expansion = increased volatility = wider stops needed
                                - News-driven moves: Be ready for quick reversals
                                - Best for: Short-term trades, option strategies
                                """)
                            
                            elif primary_type == 'Trend':
                                st.info("""
                                **Trend-Following Sectors:**
                                - ADX > 25 = strong trend, ride it with trailing stops
                                - Price above EMA = stay long, below = stay short
                                - Look for channel patterns, trade bounces off boundaries
                                - Best for: Swing trades, position building
                                """)
                            
                            elif primary_type == 'Momentum':
                                st.success("""
                                **Momentum-Driven Sectors:**
                                - RSI extremes signal exhaustion → potential reversal
                                - Stochastic crossovers = entry/exit signals
                                - Volume confirmation critical for momentum continuation
                                - Best for: Quick scalps, momentum trades
                                """)
                            
                            elif primary_type == 'Mean Reversion':
                                st.error("""
                                **Mean Reversion Sectors:**
                                - Extreme RSI (>70/<30) + BB touch = reversal setup
                                - Price far from SMA = rubber band snap-back coming
                                - Avoid chasing, wait for overextension
                                - Best for: Counter-trend trades, value entries
                                """)
            
            # === SUMMARY STATISTICS ===
            st.markdown("---")
            st.subheader("📈 Summary Statistics")
            
            col1, col2, col3, col4 = st.columns(4)
            
            bullish_sectors = sum(1 for s in comprehensive_data if '🟢' in s['Signal'])
            bearish_sectors = sum(1 for s in comprehensive_data if '🔴' in s['Signal'])
            mixed_sectors = len(comprehensive_data) - bullish_sectors - bearish_sectors
            
            with col1:
                st.metric("🟢 Bullish Sectors", bullish_sectors)
            
            with col2:
                st.metric("🔴 Bearish Sectors", bearish_sectors)
            
            with col3:
                st.metric("⚪ Mixed/Neutral", mixed_sectors)
            
            with col4:
                st.metric("📊 Total Analyzed", len(comprehensive_data))
            
            # Market sentiment gauge
            st.markdown("---")
            st.subheader("🌡️ Overall Market Sentiment")
            
            bullish_pct = (bullish_sectors / len(comprehensive_data)) * 100
            bearish_pct = (bearish_sectors / len(comprehensive_data)) * 100
            
            if bullish_pct > 60:
                sentiment = "🟢 **BULLISH** - Majority sectors showing strength"
                color = "green"
            elif bearish_pct > 60:
                sentiment = "🔴 **BEARISH** - Majority sectors showing weakness"
                color = "red"
            else:
                sentiment = "🟡 **MIXED** - Market in rotation/consolidation"
                color = "orange"
            
            st.markdown(f"<h3 style='text-align: center; color: {color};'>{sentiment}</h3>", unsafe_allow_html=True)
            
            # Sentiment breakdown bar
            fig_data = {
                'Sentiment': ['Bullish', 'Bearish', 'Mixed'],
                'Count': [bullish_sectors, bearish_sectors, mixed_sectors],
                'Percentage': [bullish_pct, bearish_pct, (mixed_sectors/len(comprehensive_data))*100]
            }
            
            st.markdown("**Sentiment Breakdown:**")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown(f"🟢 **Bullish**: {bullish_pct:.1f}%")
                st.progress(bullish_pct / 100)
            
            with col2:
                st.markdown(f"🔴 **Bearish**: {bearish_pct:.1f}%")
                st.progress(bearish_pct / 100)
            
            with col3:
                mixed_pct = (mixed_sectors/len(comprehensive_data))*100
                st.markdown(f"⚪ **Mixed**: {mixed_pct:.1f}%")
                st.progress(mixed_pct / 100)
            
        else:
            st.warning("⚠️ No comprehensive analysis data available")
    
else:
    st.error("❌ No data loaded. Please check date/interval settings or try refreshing.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray; font-size: 0.9em;'>
    <p>🎯 Nifty Sectoral Scanner v5.2 | Professional Edition</p>
    <p>Data source: Yahoo Finance | Real-time RSI-based sectoral rotation analysis</p>
    <p>⚠️ <strong>For educational purposes only. Not financial advice.</strong></p>
    <p>Built with ❤️ using Streamlit | © 2024</p>
</div>
""", unsafe_allow_html=True)
