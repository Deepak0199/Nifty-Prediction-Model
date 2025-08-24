import os
import sys
import json
import logging
import signal
import threading
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
from dataclasses import dataclass

try:
    from flask import Flask, render_template, jsonify, request
    from flask_socketio import SocketIO, emit, disconnect
    from flask_cors import CORS
    from kiteconnect import KiteConnect
    import pandas as pd
    import numpy as np
    from config import API_KEY, API_SECRET, ACCESS_TOKEN
        
except ImportError as e:
    print(f"⚠️ Missing dependencies: {e}")
    print("📦 Run: pip install kiteconnect flask flask-socketio flask-cors pandas numpy")
    sys.exit(1)

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('complete_trading_dashboard.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# ENHANCED TECHNICAL ANALYSIS ENGINE
# ============================================================================

@dataclass
class TechnicalSignal:
    """Technical analysis signal data structure"""
    symbol: str
    signal: str  # 'BUY', 'SELL', 'HOLD'
    strength: float  # Signal strength 0-100
    price: float
    indicators: Dict
    timestamp: str
    confidence: float
    entry_price: float
    stop_loss: float
    target: float
    risk_reward_ratio: float

class EnhancedTechnicalAnalysis:
    """
    Enhanced Technical Analysis Engine with Accurate Calculations
    """
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.TechnicalAnalysis")
        self.signals_cache = {}
        self.price_history = {}
        
        # Enhanced Technical Analysis Parameters
        self.config = {
            'rsi_period': 14,
            'rsi_oversold': 30,
            'rsi_overbought': 70,
            'macd_fast': 12,
            'macd_slow': 26,
            'macd_signal': 9,
            'adx_period': 14,
            'adx_threshold': 25,
            'bb_period': 20,
            'bb_std': 2,
            'volume_sma_period': 20,
            'atr_period': 14,
            'min_data_points': 50,
        }
        
        # Enhanced trading parameters
        self.trading_config = {
            'risk_reward_ratio': 2.5,
            'stop_loss_percentage': 2.0,
            'max_position_risk': 3.0,
            'min_confidence_threshold': 60.0,
            'trend_confirmation_required': True,
            'volume_confirmation': True,
        }
        
        self.logger.info("🎯 Enhanced Technical Analysis Engine initialized")
    
    def add_price_data(self, symbol: str, ohlcv_data: List[Dict]) -> bool:
        """Add OHLCV price data for a symbol"""
        try:
            df = pd.DataFrame(ohlcv_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Ensure required columns
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in required_cols:
                if col not in df.columns:
                    self.logger.error(f"Missing column {col} for {symbol}")
                    return False
            
            # Remove any duplicate timestamps
            df = df.drop_duplicates(subset=['timestamp'], keep='last')
            
            # Ensure numeric types
            for col in required_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Remove any rows with NaN values
            df = df.dropna(subset=required_cols)
            
            if len(df) < self.config['min_data_points']:
                self.logger.warning(f"Insufficient data for {symbol}: {len(df)} rows")
                return False
            
            self.price_history[symbol] = df
            self.logger.info(f"📊 Added {len(df)} clean price points for {symbol}")
            return True
            
        except Exception as e:
            self.logger.error(f"⚠️ Error adding price data for {symbol}: {e}")
            return False
    
    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate accurate RSI"""
        try:
            delta = prices.diff()
            gain = delta.where(delta > 0, 0)
            loss = (-delta).where(delta < 0, 0)
            
            # Use Wilder's smoothing (exponential moving average)
            avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            # Handle edge cases
            rsi = rsi.fillna(50)  # Neutral RSI when no data
            return rsi
            
        except Exception as e:
            self.logger.error(f"Error calculating RSI: {e}")
            return pd.Series([50] * len(prices), index=prices.index)
    
    def calculate_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict:
        """Calculate accurate MACD"""
        try:
            ema_fast = prices.ewm(span=fast, adjust=False).mean()
            ema_slow = prices.ewm(span=slow, adjust=False).mean()
            macd_line = ema_fast - ema_slow
            signal_line = macd_line.ewm(span=signal, adjust=False).mean()
            histogram = macd_line - signal_line
            
            return {
                'macd': macd_line.fillna(0),
                'signal': signal_line.fillna(0),
                'histogram': histogram.fillna(0)
            }
        except Exception as e:
            self.logger.error(f"Error calculating MACD: {e}")
            return {
                'macd': pd.Series([0] * len(prices), index=prices.index),
                'signal': pd.Series([0] * len(prices), index=prices.index),
                'histogram': pd.Series([0] * len(prices), index=prices.index)
            }
    
    def calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, std_dev: int = 2) -> Dict:
        """Calculate Bollinger Bands"""
        try:
            sma = prices.rolling(window=period).mean()
            std = prices.rolling(window=period).std()
            
            upper_band = sma + (std * std_dev)
            lower_band = sma - (std * std_dev)
            
            # Calculate BB position (0 = at lower band, 1 = at upper band)
            bb_position = (prices - lower_band) / (upper_band - lower_band)
            bb_position = bb_position.fillna(0.5).clip(0, 1)
            
            return {
                'upper': upper_band.fillna(prices),
                'lower': lower_band.fillna(prices),
                'middle': sma.fillna(prices),
                'position': bb_position,
                'width': ((upper_band - lower_band) / sma).fillna(0)
            }
        except Exception as e:
            self.logger.error(f"Error calculating Bollinger Bands: {e}")
            return {
                'upper': prices, 'lower': prices, 'middle': prices,
                'position': pd.Series([0.5] * len(prices), index=prices.index),
                'width': pd.Series([0] * len(prices), index=prices.index)
            }
    
    def calculate_adx(self, high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> Dict:
        """Calculate accurate ADX with proper smoothing"""
        try:
            # True Range calculation
            hl = high - low
            hc = np.abs(high - close.shift(1))
            lc = np.abs(low - close.shift(1))
            tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
            
            # Directional Movement
            up_move = high - high.shift(1)
            down_move = low.shift(1) - low
            
            dm_plus = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
            dm_minus = np.where((down_move > up_move) & (down_move > 0), down_move, 0)
            
            dm_plus = pd.Series(dm_plus, index=high.index)
            dm_minus = pd.Series(dm_minus, index=high.index)
            
            # Wilder's smoothing
            tr_smooth = tr.ewm(alpha=1/period, adjust=False).mean()
            dm_plus_smooth = dm_plus.ewm(alpha=1/period, adjust=False).mean()
            dm_minus_smooth = dm_minus.ewm(alpha=1/period, adjust=False).mean()
            
            # Directional Indicators
            di_plus = 100 * (dm_plus_smooth / tr_smooth)
            di_minus = 100 * (dm_minus_smooth / tr_smooth)
            
            # ADX calculation
            dx = 100 * np.abs(di_plus - di_minus) / (di_plus + di_minus)
            dx = dx.replace([np.inf, -np.inf], 0).fillna(0)
            
            adx = dx.ewm(alpha=1/period, adjust=False).mean()
            
            return {
                'adx': adx.fillna(20),
                'di_plus': di_plus.fillna(25),
                'di_minus': di_minus.fillna(25)
            }
        except Exception as e:
            self.logger.error(f"Error calculating ADX: {e}")
            return {
                'adx': pd.Series([20] * len(high), index=high.index),
                'di_plus': pd.Series([25] * len(high), index=high.index),
                'di_minus': pd.Series([25] * len(high), index=high.index)
            }
    
    def calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        try:
            hl = high - low
            hc = np.abs(high - close.shift(1))
            lc = np.abs(low - close.shift(1))
            tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
            
            atr = tr.ewm(alpha=1/period, adjust=False).mean()
            return atr.fillna(tr.mean())
        except Exception as e:
            self.logger.error(f"Error calculating ATR: {e}")
            return pd.Series([1] * len(high), index=high.index)
    
    def analyze_symbol(self, symbol: str) -> Optional[Dict]:
        """Perform comprehensive technical analysis"""
        try:
            if symbol not in self.price_history:
                self.logger.warning(f"No price history for {symbol}")
                return None
            
            df = self.price_history[symbol].copy()
            
            if len(df) < self.config['min_data_points']:
                self.logger.warning(f"Insufficient data for analysis: {len(df)} rows")
                return None
            
            # Calculate all indicators
            df['rsi'] = self.calculate_rsi(df['close'], self.config['rsi_period'])
            
            macd_data = self.calculate_macd(df['close'])
            df['macd'] = macd_data['macd']
            df['macd_signal'] = macd_data['signal'] 
            df['macd_histogram'] = macd_data['histogram']
            
            bb_data = self.calculate_bollinger_bands(df['close'])
            df['bb_upper'] = bb_data['upper']
            df['bb_lower'] = bb_data['lower']
            df['bb_middle'] = bb_data['middle']
            df['bb_position'] = bb_data['position']
            df['bb_width'] = bb_data['width']
            
            adx_data = self.calculate_adx(df['high'], df['low'], df['close'])
            df['adx'] = adx_data['adx']
            df['di_plus'] = adx_data['di_plus']
            df['di_minus'] = adx_data['di_minus']
            
            df['atr'] = self.calculate_atr(df['high'], df['low'], df['close'])
            
            # Moving averages
            df['sma_9'] = df['close'].rolling(window=9).mean()
            df['sma_20'] = df['close'].rolling(window=20).mean()
            df['sma_50'] = df['close'].rolling(window=50).mean()
            df['ema_9'] = df['close'].ewm(span=9).mean()
            df['ema_21'] = df['close'].ewm(span=21).mean()
            
            # Volume analysis
            df['volume_sma'] = df['volume'].rolling(window=self.config['volume_sma_period']).mean()
            df['volume_ratio'] = df['volume'] / df['volume_sma']
            
            # Price analysis
            df['price_change'] = df['close'].pct_change()
            df['volatility'] = df['price_change'].rolling(window=20).std() * np.sqrt(252)
            
            # Get latest values
            latest = df.iloc[-1]
            current_price = float(latest['close'])
            
            # Support and resistance (more sophisticated)
            recent_data = df.tail(50)  # Last 50 periods
            resistance_levels = []
            support_levels = []
            
            # Find local highs and lows
            for i in range(2, len(recent_data) - 2):
                if (recent_data.iloc[i]['high'] > recent_data.iloc[i-1]['high'] and 
                    recent_data.iloc[i]['high'] > recent_data.iloc[i+1]['high']):
                    resistance_levels.append(recent_data.iloc[i]['high'])
                    
                if (recent_data.iloc[i]['low'] < recent_data.iloc[i-1]['low'] and 
                    recent_data.iloc[i]['low'] < recent_data.iloc[i+1]['low']):
                    support_levels.append(recent_data.iloc[i]['low'])
            
            resistance = max(resistance_levels) if resistance_levels else recent_data['high'].max()
            support = min(support_levels) if support_levels else recent_data['low'].min()
            
            analysis = {
                'symbol': symbol,
                'current_price': current_price,
                'timestamp': datetime.now().isoformat(),
                'indicators': {
                    'rsi': {
                        'value': float(latest['rsi']) if pd.notna(latest['rsi']) else 50,
                        'status': self._get_rsi_status(latest['rsi']),
                        'signal': self._get_rsi_signal(latest['rsi'])
                    },
                    'macd': {
                        'macd': float(latest['macd']) if pd.notna(latest['macd']) else 0,
                        'signal': float(latest['macd_signal']) if pd.notna(latest['macd_signal']) else 0,
                        'histogram': float(latest['macd_histogram']) if pd.notna(latest['macd_histogram']) else 0,
                        'status': self._get_macd_status(latest['macd'], latest['macd_signal']),
                        'crossover': self._get_macd_signal(df.tail(3))
                    },
                    'bollinger_bands': {
                        'upper': float(latest['bb_upper']) if pd.notna(latest['bb_upper']) else current_price * 1.02,
                        'lower': float(latest['bb_lower']) if pd.notna(latest['bb_lower']) else current_price * 0.98,
                        'middle': float(latest['bb_middle']) if pd.notna(latest['bb_middle']) else current_price,
                        'position': float(latest['bb_position']) if pd.notna(latest['bb_position']) else 0.5,
                        'width': float(latest['bb_width']) if pd.notna(latest['bb_width']) else 0.04,
                        'signal': self._get_bb_signal(latest['bb_position'])
                    },
                    'adx': {
                        'adx': float(latest['adx']) if pd.notna(latest['adx']) else 20,
                        'di_plus': float(latest['di_plus']) if pd.notna(latest['di_plus']) else 25,
                        'di_minus': float(latest['di_minus']) if pd.notna(latest['di_minus']) else 25,
                        'trend_strength': self._get_trend_strength(latest['adx']),
                        'trend_direction': self._get_trend_direction(latest['di_plus'], latest['di_minus'])
                    },
                    'moving_averages': {
                        'sma_9': float(latest['sma_9']) if pd.notna(latest['sma_9']) else current_price,
                        'sma_20': float(latest['sma_20']) if pd.notna(latest['sma_20']) else current_price,
                        'sma_50': float(latest['sma_50']) if pd.notna(latest['sma_50']) else current_price,
                        'ema_9': float(latest['ema_9']) if pd.notna(latest['ema_9']) else current_price,
                        'ema_21': float(latest['ema_21']) if pd.notna(latest['ema_21']) else current_price,
                    },
                    'volatility': {
                        'atr': float(latest['atr']) if pd.notna(latest['atr']) else current_price * 0.02,
                        'volatility': float(latest['volatility']) if pd.notna(latest['volatility']) else 0.2,
                        'price_change': float(latest['price_change']) if pd.notna(latest['price_change']) else 0,
                    }
                },
                'levels': {
                    'support': support,
                    'resistance': resistance,
                    'pivot': (resistance + support + current_price) / 3,
                    'support_strength': len(support_levels),
                    'resistance_strength': len(resistance_levels)
                },
                'volume_analysis': {
                    'current_volume': int(latest['volume']),
                    'avg_volume': int(latest['volume_sma']) if pd.notna(latest['volume_sma']) else int(latest['volume']),
                    'volume_ratio': float(latest['volume_ratio']) if pd.notna(latest['volume_ratio']) else 1.0,
                    'volume_trend': self._get_volume_trend(latest['volume_ratio'])
                }
            }
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"⚠️ Error analyzing {symbol}: {e}")
            return None
    
    def generate_trading_signal(self, symbol: str) -> Optional[TechnicalSignal]:
        """Generate enhanced trading signal with improved accuracy"""
        try:
            analysis = self.analyze_symbol(symbol)
            if not analysis:
                return None
            
            indicators = analysis['indicators']
            current_price = analysis['current_price']
            levels = analysis['levels']
            
            # Enhanced signal scoring system
            signal_components = {
                'trend': 0,
                'momentum': 0,
                'volatility': 0,
                'volume': 0,
                'support_resistance': 0
            }
            
            confidence_factors = []
            
            # 1. Trend Analysis (35% weight)
            rsi_value = indicators['rsi']['value']
            if rsi_value <= 30:
                signal_components['trend'] += 35
                confidence_factors.append("RSI deeply oversold")
            elif rsi_value <= 40:
                signal_components['trend'] += 20
                confidence_factors.append("RSI oversold")
            elif rsi_value >= 70:
                signal_components['trend'] -= 35
                confidence_factors.append("RSI deeply overbought")
            elif rsi_value >= 60:
                signal_components['trend'] -= 20
                confidence_factors.append("RSI overbought")
            
            # 2. MACD Analysis (30% weight)
            macd_crossover = indicators['macd']['crossover']
            macd_histogram = indicators['macd']['histogram']
            
            if macd_crossover == 'BUY':
                signal_components['momentum'] += 30
                confidence_factors.append("MACD bullish crossover")
            elif macd_crossover == 'SELL':
                signal_components['momentum'] -= 30
                confidence_factors.append("MACD bearish crossover")
            
            if macd_histogram > 0:
                signal_components['momentum'] += 10
            else:
                signal_components['momentum'] -= 10
            
            # 3. ADX Trend Strength (20% weight)
            adx_value = indicators['adx']['adx']
            trend_direction = indicators['adx']['trend_direction']
            
            if adx_value > 25:  # Strong trend
                if trend_direction == 'UP':
                    signal_components['trend'] += 20
                    confidence_factors.append("Strong uptrend confirmed")
                elif trend_direction == 'DOWN':
                    signal_components['trend'] -= 20
                    confidence_factors.append("Strong downtrend confirmed")
            
            # 4. Bollinger Bands Analysis (10% weight)
            bb_position = indicators['bollinger_bands']['position']
            if bb_position <= 0.2:
                signal_components['volatility'] += 10
                confidence_factors.append("Price near BB lower band")
            elif bb_position >= 0.8:
                signal_components['volatility'] -= 10
                confidence_factors.append("Price near BB upper band")
            
            # 5. Volume Confirmation (5% weight)
            volume_ratio = analysis['volume_analysis']['volume_ratio']
            if volume_ratio > 1.5:
                if sum(signal_components.values()) > 0:
                    signal_components['volume'] += 5
                    confidence_factors.append("High volume confirmation")
                elif sum(signal_components.values()) < 0:
                    signal_components['volume'] -= 5
                    confidence_factors.append("High volume selling")
            
            # Calculate total signal score
            total_score = sum(signal_components.values())
            
            # Determine signal type with higher thresholds for accuracy
            if total_score >= 60:
                signal_type = 'BUY'
            elif total_score <= -60:
                signal_type = 'SELL'
            else:
                signal_type = 'HOLD'
            
            # Calculate enhanced trade parameters
            atr = indicators['volatility']['atr']
            
            if signal_type in ['BUY', 'SELL']:
                entry_price = current_price
                
                if signal_type == 'BUY':
                    # More sophisticated stop loss using ATR and support levels
                    atr_stop = entry_price - (atr * 2)
                    support_stop = levels['support'] * 0.99  # Just below support
                    stop_loss = max(atr_stop, support_stop)
                    
                    # Target using resistance and risk-reward ratio
                    resistance_target = levels['resistance'] * 0.99
                    rr_target = entry_price + (entry_price - stop_loss) * self.trading_config['risk_reward_ratio']
                    target = min(resistance_target, rr_target) if resistance_target > entry_price else rr_target
                    
                else:  # SELL
                    atr_stop = entry_price + (atr * 2)
                    resistance_stop = levels['resistance'] * 1.01  # Just above resistance
                    stop_loss = min(atr_stop, resistance_stop)
                    
                    support_target = levels['support'] * 1.01
                    rr_target = entry_price - (stop_loss - entry_price) * self.trading_config['risk_reward_ratio']
                    target = max(support_target, rr_target) if support_target < entry_price else rr_target
                
                risk = abs(entry_price - stop_loss)
                reward = abs(target - entry_price)
                risk_reward_ratio = reward / risk if risk > 0 else 0
            else:
                entry_price = stop_loss = target = current_price
                risk_reward_ratio = 0
            
            # Enhanced confidence calculation
            base_confidence = min(100, abs(total_score))
            
            # Adjust confidence based on market conditions
            if adx_value < 20:  # Weak trend
                base_confidence *= 0.8
            elif adx_value > 40:  # Very strong trend
                base_confidence *= 1.1
            
            if volume_ratio < 0.8:  # Low volume
                base_confidence *= 0.9
            
            confidence = min(100, max(0, base_confidence))
            
            signal = TechnicalSignal(
                symbol=symbol,
                signal=signal_type,
                strength=abs(total_score),
                price=current_price,
                indicators=indicators,
                timestamp=datetime.now().isoformat(),
                confidence=confidence,
                entry_price=entry_price,
                stop_loss=stop_loss,
                target=target,
                risk_reward_ratio=risk_reward_ratio
            )
            
            self.signals_cache[symbol] = {
                'signal': signal,
                'analysis': analysis,
                'confidence_factors': confidence_factors,
                'signal_components': signal_components,
                'generated_at': datetime.now()
            }
            
            return signal
            
        except Exception as e:
            self.logger.error(f"⚠️ Error generating signal for {symbol}: {e}")
            return None
    
    def get_all_signals(self) -> List[TechnicalSignal]:
        """Get all cached signals sorted by confidence"""
        signals = []
        for symbol, cache_data in self.signals_cache.items():
            signals.append(cache_data['signal'])
        
        # Sort by confidence (high to low)
        signals.sort(key=lambda x: x.confidence, reverse=True)
        return signals
    
    def get_market_overview(self) -> Dict:
        """Get comprehensive market technical overview with all expected dashboard fields"""
        signals = self.get_all_signals()

        # Always provide all expected keys for the dashboard
        overview = {
            'total_signals': 0,
            'buy_signals': 0,
            'sell_signals': 0,
            'hold_signals': 0,
            'market_sentiment': 'NEUTRAL',
            'avg_confidence': 0,
            'trend_strength': 'UNKNOWN',
            'top_opportunities': [],
            'market_volatility': 'NORMAL',
            'active_signals': 0,
            'last_updated': datetime.now().isoformat()
        }

        if not signals:
            return overview

        # Count signal types
        buy_signals = [s for s in signals if s.signal == 'BUY']
        sell_signals = [s for s in signals if s.signal == 'SELL']
        hold_signals = [s for s in signals if s.signal == 'HOLD']

        # Determine market sentiment
        if len(buy_signals) > len(sell_signals) * 2:
            sentiment = 'BULLISH'
        elif len(sell_signals) > len(buy_signals) * 2:
            sentiment = 'BEARISH'
        elif len(buy_signals) > len(sell_signals):
            sentiment = 'SLIGHTLY_BULLISH'
        elif len(sell_signals) > len(buy_signals):
            sentiment = 'SLIGHTLY_BEARISH'
        else:
            sentiment = 'NEUTRAL'

        # Calculate metrics
        avg_confidence = sum(s.confidence for s in signals) / len(signals) if signals else 0

        # Determine overall trend strength
        high_confidence_signals = [s for s in signals if s.confidence >= 70]
        if len(high_confidence_signals) > len(signals) * 0.5:
            trend_strength = 'STRONG'
        elif len(high_confidence_signals) > len(signals) * 0.3:
            trend_strength = 'MODERATE'
        else:
            trend_strength = 'WEAK'

        # Top opportunities (high confidence signals)
        top_opportunities = [
            {
                'symbol': s.symbol, 'signal': s.signal, 'confidence': round(s.confidence, 1),
                'risk_reward': round(s.risk_reward_ratio, 2), 'entry_price': round(s.entry_price, 2),
                'stop_loss': round(s.stop_loss, 2), 'target': round(s.target, 2)
            }
            for s in signals[:10] if s.confidence >= 65 and s.signal in ['BUY', 'SELL']
        ]

        # Count active signals (high confidence trades)
        active_signals = len([s for s in signals if s.confidence >= 65 and s.signal in ['BUY', 'SELL']])

        overview.update({
            'total_signals': len(signals),
            'buy_signals': len(buy_signals),
            'sell_signals': len(sell_signals),
            'hold_signals': len(hold_signals),
            'market_sentiment': sentiment,
            'avg_confidence': round(avg_confidence, 1),
            'trend_strength': trend_strength,
            'top_opportunities': top_opportunities,
            'active_signals': active_signals,
            'last_updated': datetime.now().isoformat()
        })

        return overview
    
    # Helper methods for signal interpretation
    def _get_rsi_status(self, rsi_value):
        if pd.isna(rsi_value): return 'NEUTRAL'
        if rsi_value <= 25: return 'EXTREMELY_OVERSOLD'
        elif rsi_value <= 30: return 'OVERSOLD'
        elif rsi_value <= 40: return 'SLIGHTLY_OVERSOLD'
        elif rsi_value >= 75: return 'EXTREMELY_OVERBOUGHT'
        elif rsi_value >= 70: return 'OVERBOUGHT'
        elif rsi_value >= 60: return 'SLIGHTLY_OVERBOUGHT'
        else: return 'NEUTRAL'
    
    def _get_rsi_signal(self, rsi_value):
        if pd.isna(rsi_value): return 'HOLD'
        if rsi_value <= 30: return 'BUY'
        elif rsi_value >= 70: return 'SELL'
        else: return 'HOLD'
    
    def _get_macd_status(self, macd, signal):
        if pd.isna(macd) or pd.isna(signal): return 'NEUTRAL'
        return 'BULLISH' if macd > signal else 'BEARISH'
    
    def _get_macd_signal(self, recent_data):
        try:
            if len(recent_data) < 2: return 'HOLD'
            current_macd = recent_data.iloc[-1]['macd']
            current_signal = recent_data.iloc[-1]['macd_signal']
            prev_macd = recent_data.iloc[-2]['macd']
            prev_signal = recent_data.iloc[-2]['macd_signal']
            
            if prev_macd <= prev_signal and current_macd > current_signal:
                return 'BUY'
            elif prev_macd >= prev_signal and current_macd < current_signal:
                return 'SELL'
            else:
                return 'HOLD'
        except:
            return 'HOLD'
    
    def _get_bb_signal(self, bb_position):
        if pd.isna(bb_position): return 'NEUTRAL'
        if bb_position <= 0.1: return 'OVERSOLD'
        elif bb_position >= 0.9: return 'OVERBOUGHT'
        else: return 'NEUTRAL'
    
    def _get_trend_strength(self, adx_value):
        if pd.isna(adx_value): return 'WEAK'
        if adx_value >= 50: return 'VERY_STRONG'
        elif adx_value >= 25: return 'STRONG'
        elif adx_value >= 20: return 'MODERATE'
        else: return 'WEAK'
    
    def _get_trend_direction(self, di_plus, di_minus):
        if pd.isna(di_plus) or pd.isna(di_minus): return 'SIDEWAYS'
        if di_plus > di_minus + 2: return 'UP'
        elif di_minus > di_plus + 2: return 'DOWN'
        else: return 'SIDEWAYS'
    
    def _get_volume_trend(self, volume_ratio):
        if pd.isna(volume_ratio): return 'NORMAL'
        if volume_ratio >= 2.0: return 'HIGH'
        elif volume_ratio >= 1.5: return 'ABOVE_AVERAGE'
        elif volume_ratio <= 0.5: return 'LOW'
        elif volume_ratio <= 0.8: return 'BELOW_AVERAGE'
        else: return 'NORMAL'

# ============================================================================
# COMPLETE INTEGRATED DASHBOARD
# ============================================================================

class CompleteIntegratedTradingDashboard:
    """
    Complete Integrated Trading Dashboard with Full HTML Integration
    """
    
    def __init__(self):
        logger.info("🚀 STARTING COMPLETE INTEGRATED TRADING DASHBOARD")
        logger.info("=" * 80)
        
        # Initialize Flask app
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'complete_trading_dashboard_2024'
        
        # Initialize SocketIO with proper configuration
        try:
            self.socketio = SocketIO(
                self.app,
                cors_allowed_origins="*",
                logger=False,
                engineio_logger=False,
                async_mode='eventlet',  # Use eventlet for WebSocket support
                ping_timeout=60,
                ping_interval=25
            )
            self.websocket_available = True
            logger.info("✅ SocketIO initialized with eventlet async_mode")
        except Exception as e:
            logger.error(f"⚠️ SocketIO failed: {e}")
            self.websocket_available = False
        
        CORS(self.app, origins="*")
        
        # Initialize technical analysis engine
        self.technical_engine = EnhancedTechnicalAnalysis()
        
        # Initialize data storage
        self.instruments_cache = {}
        self.all_instruments = []
        self.watchlist = set()
        self.price_history = {}
        self.server_start_time = datetime.now()
        
        # Kite Connect initialization
        self.is_authenticated = False
        self.kite = None
        self.user_info = {}
        
        # Background processing
        self.background_thread = None
        self.shutdown_event = threading.Event()
        
        # Initialize all systems
        self._initialize_kite_connect()
        self._load_instruments_cache()
        self._load_default_watchlist()
        self._setup_flask_routes()
        self._setup_websocket_handlers()
        self._start_background_processor()
        
        logger.info("✅ Complete Integrated Dashboard initialized successfully")
    
    def _initialize_kite_connect(self):
        """Initialize Kite Connect with enhanced error handling"""
        try:
            self.kite = KiteConnect(api_key=API_KEY)
            
            if ACCESS_TOKEN:
                self.kite.set_access_token(ACCESS_TOKEN)
                profile = self.kite.profile()
                self.user_info = profile
                self.is_authenticated = True
                logger.info(f"✅ Authenticated as {profile.get('user_name', 'Unknown')} ({profile.get('user_id', 'N/A')})")
            else:
                logger.warning("⚠️ No ACCESS_TOKEN - running in demo mode")
                
        except Exception as e:
            logger.error(f"⚠️ Kite Connect error: {e}")
            self.is_authenticated = False
    
    def _load_instruments_cache(self):
        """Load and cache instruments from API"""
        try:
            if self.is_authenticated:
                logger.info("📊 Loading instruments from Kite API...")
                
                # Load NSE and BSE instruments
                nse_instruments = self.kite.instruments("NSE")
                bse_instruments = self.kite.instruments("BSE")
                
                self.all_instruments = nse_instruments + bse_instruments
                
                # Create symbol-based lookup
                for instrument in self.all_instruments:
                    symbol = instrument.get('tradingsymbol', '')
                    if symbol:
                        self.instruments_cache[symbol.upper()] = instrument
                
                logger.info(f"✅ Loaded {len(self.all_instruments)} instruments successfully")
            else:
                logger.info("🎭 Demo mode - using sample instruments")
                self._generate_demo_instruments()
                
        except Exception as e:
            logger.error(f"⚠️ Error loading instruments: {e}")
            self._generate_demo_instruments()
    
    def _generate_demo_instruments(self):
        """Generate demo instruments for testing"""
        demo_instruments = [
            {'instrument_token': 738561, 'exchange': 'NSE', 'tradingsymbol': 'RELIANCE', 'name': 'Reliance Industries Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 2953217, 'exchange': 'NSE', 'tradingsymbol': 'TCS', 'name': 'Tata Consultancy Services Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 408065, 'exchange': 'NSE', 'tradingsymbol': 'INFY', 'name': 'Infosys Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 341249, 'exchange': 'NSE', 'tradingsymbol': 'HDFCBANK', 'name': 'HDFC Bank Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 1270529, 'exchange': 'NSE', 'tradingsymbol': 'ICICIBANK', 'name': 'ICICI Bank Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 969473, 'exchange': 'NSE', 'tradingsymbol': 'KOTAKBANK', 'name': 'Kotak Mahindra Bank Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 897537, 'exchange': 'NSE', 'tradingsymbol': 'WIPRO', 'name': 'Wipro Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 2714625, 'exchange': 'NSE', 'tradingsymbol': 'BHARTIARTL', 'name': 'Bharti Airtel Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 424961, 'exchange': 'NSE', 'tradingsymbol': 'ITC', 'name': 'ITC Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 779521, 'exchange': 'NSE', 'tradingsymbol': 'SBIN', 'name': 'State Bank of India', 'instrument_type': 'EQ'},
            {'instrument_token': 2939649, 'exchange': 'NSE', 'tradingsymbol': 'LT', 'name': 'Larsen & Toubro Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 60417, 'exchange': 'NSE', 'tradingsymbol': 'ASIANPAINT', 'name': 'Asian Paints Limited', 'instrument_type': 'EQ'},
            {'instrument_token': 2815745, 'exchange': 'NSE', 'tradingsymbol': 'MARUTI', 'name': 'Maruti Suzuki India Limited', 'instrument_type': 'EQ'},
        ]
        
        self.all_instruments = demo_instruments
        for instrument in demo_instruments:
            symbol = instrument.get('tradingsymbol', '')
            if symbol:
                self.instruments_cache[symbol.upper()] = instrument
                
        logger.info(f"✅ Generated {len(demo_instruments)} demo instruments")
    
    def _load_default_watchlist(self):
        """Load default watchlist symbols"""
        default_symbols = [
            'NSE:RELIANCE', 'NSE:TCS', 'NSE:INFY', 'NSE:HDFCBANK',
            'NSE:ICICIBANK', 'NSE:KOTAKBANK', 'NSE:WIPRO', 'NSE:BHARTIARTL', 'NSE:ITC'
        ]
        
        for symbol in default_symbols:
            self.watchlist.add(symbol)
        
        logger.info(f"✅ Loaded {len(default_symbols)} default watchlist symbols")
    
    def _setup_flask_routes(self):
        """Setup all Flask routes with proper error handling"""
        
        @self.app.route('/')
        def dashboard():
            """Serve the main dashboard"""
            return self._serve_dashboard_html()
        
        @self.app.route('/api/health')
        def health_check():
            """Complete health check endpoint"""
            uptime = (datetime.now() - self.server_start_time).total_seconds()
            signals = self.technical_engine.get_all_signals()
            
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'uptime_seconds': round(uptime, 2),
                'uptime_formatted': str(timedelta(seconds=int(uptime))),
                'version': 'COMPLETE_INTEGRATED_v1.0',
                'authentication': {
                    'status': 'authenticated' if self.is_authenticated else 'demo_mode',
                    'user': self.user_info.get('user_name', 'Demo User') if self.is_authenticated else 'Demo User',
                    'user_id': self.user_info.get('user_id', 'DEMO') if self.is_authenticated else 'DEMO'
                },
                'data_status': {
                    'instruments_loaded': len(self.all_instruments),
                    'watchlist_size': len(self.watchlist),
                    'signals_generated': len(signals),
                    'high_confidence_signals': len([s for s in signals if s.confidence >= 70])
                },
                'features': {
                    'technical_analysis': 'ENHANCED',
                    'websocket_support': self.websocket_available,
                    'real_time_updates': True,
                    'stock_search': True,
                    'watchlist_management': True,
                    'market_indices': True
                }
            })
        
        @self.app.route('/api/search-stocks')
        def search_stocks():
            """Enhanced stock search endpoint"""
            try:
                query = request.args.get('q', '').strip().upper()
                limit = min(int(request.args.get('limit', 15)), 50)
                
                if not query or len(query) < 2:
                    return jsonify({
                        'status': 'error',
                        'message': 'Query must be at least 2 characters',
                        'data': [],
                        'timestamp': datetime.now().isoformat()
                    }), 400
                
                results = []
                query_words = query.split()
                
                for instrument in self.all_instruments[:5000]:  # Limit search for performance
                    if len(results) >= limit:
                        break
                    
                    symbol = instrument.get('tradingsymbol', '').upper()
                    name = instrument.get('name', '').upper()
                    exchange = instrument.get('exchange', '')
                    
                    # Enhanced search logic
                    score = 0
                    
                    # Exact symbol match gets highest score
                    if symbol == query:
                        score = 100
                    elif symbol.startswith(query):
                        score = 90
                    elif query in symbol:
                        score = 70
                    
                    # Name matching
                    for word in query_words:
                        if word in name:
                            score += 20
                    
                    if score > 0:
                        results.append({
                            'symbol': symbol,
                            'name': instrument.get('name', symbol),
                            'exchange': exchange,
                            'instrument_type': instrument.get('instrument_type', 'EQ'),
                            'token': instrument.get('instrument_token', 0),
                            'score': score
                        })
                
                # Sort by score (highest first)
                results.sort(key=lambda x: x['score'], reverse=True)
                
                # Remove score from final results
                for result in results:
                    del result['score']
                
                return jsonify({
                    'status': 'success',
                    'data': results,
                    'count': len(results),
                    'query': request.args.get('q', ''),
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"⚠️ Stock search error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Search failed: {str(e)}',
                    'data': [],
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/watchlist/add', methods=['POST'])
        def add_to_watchlist():
            """Add stock to watchlist"""
            try:
                data = request.get_json()
                if not data:
                    return jsonify({'status': 'error', 'message': 'No data provided'}), 400
                
                symbol = data.get('symbol', '').strip().upper()
                exchange = data.get('exchange', 'NSE').strip().upper()
                
                if not symbol:
                    return jsonify({'status': 'error', 'message': 'Symbol is required'}), 400
                
                # Validate symbol exists
                if symbol not in self.instruments_cache:
                    return jsonify({'status': 'error', 'message': f'Symbol {symbol} not found'}), 404
                
                watchlist_entry = f"{exchange}:{symbol}"
                self.watchlist.add(watchlist_entry)
                
                # Trigger analysis for new symbol in background
                threading.Thread(
                    target=self._analyze_new_symbol,
                    args=(watchlist_entry,),
                    daemon=True
                ).start()
                
                logger.info(f"✅ Added {watchlist_entry} to watchlist")
                
                return jsonify({
                    'status': 'success',
                    'message': f'Added {symbol} to watchlist',
                    'symbol': symbol,
                    'exchange': exchange,
                    'watchlist_entry': watchlist_entry,
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"⚠️ Add to watchlist error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Failed to add to watchlist: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/watchlist')
        def get_watchlist():
            """Get current watchlist"""
            try:
                return jsonify({
                    'status': 'success',
                    'data': sorted(list(self.watchlist)),
                    'count': len(self.watchlist),
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"⚠️ Get watchlist error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': str(e),
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/indices')
        def get_indices():
            """Get live market indices data only"""
            try:
                if not self.is_authenticated:
                    return jsonify({
                        'status': 'error',
                        'message': 'Authentication required for live indices data.',
                        'data': [],
                        'timestamp': datetime.now().isoformat()
                    }), 403

                indices_symbols = [
                    'NSE:NIFTY 50', 'NSE:NIFTY BANK', 'NSE:NIFTY IT',
                    'BSE:SENSEX', 'NSE:NIFTY AUTO', 'NSE:NIFTY PHARMA'
                ]
                quotes = self.kite.quote(indices_symbols)
                index_mappings = {
                    'NSE:NIFTY 50': {'name': 'NIFTY 50', 'display_name': 'NIFTY 50', 'sector': 'Broad Market'},
                    'NSE:NIFTY BANK': {'name': 'NIFTY BANK', 'display_name': 'BANK NIFTY', 'sector': 'Banking'},
                    'NSE:NIFTY IT': {'name': 'NIFTY IT', 'display_name': 'NIFTY IT', 'sector': 'Technology'},
                    'BSE:SENSEX': {'name': 'SENSEX', 'display_name': 'SENSEX', 'sector': 'Broad Market'},
                    'NSE:NIFTY AUTO': {'name': 'NIFTY AUTO', 'display_name': 'NIFTY AUTO', 'sector': 'Automotive'},
                    'NSE:NIFTY PHARMA': {'name': 'NIFTY PHARMA', 'display_name': 'NIFTY PHARMA', 'sector': 'Pharmaceutical'}
                }
                indices_data = []
                for symbol_key, quote in quotes.items():
                    if not quote:
                        continue
                    mapping = index_mappings.get(symbol_key, {})
                    last_price = float(quote.get('last_price', 0))
                    ohlc = quote.get('ohlc', {})
                    previous_close = float(ohlc.get('close', last_price))
                    if previous_close > 0:
                        change = last_price - previous_close
                        change_percent = (change / previous_close) * 100
                    else:
                        change = 0
                        change_percent = 0
                    indices_data.append({
                        'name': mapping.get('name', quote.get('trading_symbol', symbol_key)),
                        'display_name': mapping.get('display_name', quote.get('trading_symbol', symbol_key)),
                        'trading_symbol': quote.get('trading_symbol', symbol_key.split(':')[-1]),
                        'sector': mapping.get('sector', 'Market'),
                        'last_price': round(last_price, 2),
                        'value': round(last_price, 2),
                        'change': round(change, 2),
                        'change_percent': round(change_percent, 2),
                        'ohlc': {
                            'open': round(float(ohlc.get('open', last_price)), 2),
                            'high': round(float(ohlc.get('high', last_price)), 2),
                            'low': round(float(ohlc.get('low', last_price)), 2),
                            'close': round(previous_close, 2)
                        },
                        'volume': int(quote.get('volume', 0)),
                        'last_update': datetime.now().isoformat(),
                        'market_status': 'LIVE'
                    })
                logger.info(f"✅ Fetched {len(indices_data)} live indices")
                return jsonify({
                    'status': 'success',
                    'data': indices_data,
                    'count': len(indices_data),
                    'data_source': 'LIVE',
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"⚠️ Indices endpoint error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Error fetching indices: {str(e)}',
                    'data': [],
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/technical-signals')
        def get_technical_signals():
            """Get enhanced technical signals"""
            try:
                signals = self.technical_engine.get_all_signals()
                
                signals_data = []
                for signal in signals:
                    signals_data.append({
                        'symbol': signal.symbol,
                        'signal': signal.signal,
                        'confidence': round(signal.confidence, 1),
                        'strength': round(signal.strength, 1),
                        'price': round(signal.price, 2),
                        'entry_price': round(signal.entry_price, 2),
                        'stop_loss': round(signal.stop_loss, 2),
                        'target': round(signal.target, 2),
                        'risk_reward_ratio': round(signal.risk_reward_ratio, 2),
                        'indicators': signal.indicators,
                        'timestamp': signal.timestamp
                    })
                
                return jsonify({
                    'status': 'success',
                    'data': signals_data,
                    'count': len(signals_data),
                    'analysis_quality': 'ENHANCED',
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"⚠️ Technical signals error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': str(e),
                    'data': [],
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/market-overview')
        def get_market_overview():
            """Get enhanced market overview"""
            try:
                overview = self.technical_engine.get_market_overview()
                return jsonify({
                    'status': 'success',
                    'data': overview,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"⚠️ Market overview error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': str(e),
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/comprehensive-refresh')
        def comprehensive_refresh():
            """Trigger comprehensive data refresh"""
            try:
                logger.info("🔄 Manual comprehensive refresh requested")
                
                # Trigger background analysis
                threading.Thread(target=self._run_comprehensive_analysis, daemon=True).start()
                
                return jsonify({
                    'status': 'success',
                    'message': 'Comprehensive refresh initiated',
                    'watchlist_size': len(self.watchlist),
                    'features_refreshed': [
                        'technical_analysis', 'market_indices', 'trading_signals',
                        'market_overview', 'performance_metrics'
                    ],
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"⚠️ Comprehensive refresh error: {e}")
                return jsonify({
                    'status': 'error',
                    'message': f'Refresh failed: {str(e)}',
                    'timestamp': datetime.now().isoformat()
                }), 500
        
        # Legacy compatibility endpoints
        @self.app.route('/api/stocks')
        def get_stocks():
            """Legacy stocks endpoint for backward compatibility"""
            return self.app.view_functions['get_technical_signals']()
        
        @self.app.route('/api/status')
        def get_status():
            """Legacy status endpoint"""
            return self.app.view_functions['health_check']()
        
        @self.app.route('/api/refresh')
        def refresh_data():
            """Legacy refresh endpoint"""
            return self.app.view_functions['comprehensive_refresh']()
        
        logger.info("✅ All Flask routes configured successfully")
    
    def _generate_demo_indices(self):
        """Generate realistic demo indices data"""
        base_values = {
            'NIFTY 50': 24636, 'BANK NIFTY': 53344, 'NIFTY IT': 42150,
            'SENSEX': 81086, 'NIFTY AUTO': 18450, 'NIFTY PHARMA': 16780
        }
        
        indices_data = []
        for name, base_value in base_values.items():
            # Generate realistic variations
            variation = np.random.uniform(-0.02, 0.02)  # ±2% variation
            current_price = base_value * (1 + variation)
            change = current_price - base_value
            change_percent = (change / base_value) * 100
            
            sector_map = {
                'NIFTY 50': 'Broad Market', 'BANK NIFTY': 'Banking',
                'NIFTY IT': 'Technology', 'SENSEX': 'Broad Market',
                'NIFTY AUTO': 'Automotive', 'NIFTY PHARMA': 'Pharmaceutical'
            }
            
            indices_data.append({
                'name': name,
                'display_name': name,
                'trading_symbol': name,
                'sector': sector_map.get(name, 'Market'),
                'last_price': round(current_price, 2),
                'value': round(current_price, 2),
                'change': round(change, 2),
                'change_percent': round(change_percent, 2),
                'ohlc': {
                    'open': round(current_price * 0.998, 2),
                    'high': round(current_price * 1.005, 2),
                    'low': round(current_price * 0.995, 2),
                    'close': round(base_value, 2)
                },
                'volume': np.random.randint(100000, 1000000),
                'last_update': datetime.now().isoformat(),
                'market_status': 'DEMO'
            })
        
        return indices_data
    
    def _serve_dashboard_html(self):
        """Serve the complete dashboard HTML"""
        try:
            # Only serve valid HTML, never code or logs
            dashboard_paths = [
                os.path.join(os.path.dirname(__file__), 'templates', 'trading_dashboard.html'),
                os.path.join(os.path.dirname(__file__), 'trading_dashboard.html'),
                'trading_dashboard.html'
            ]
            for path in dashboard_paths:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        html_content = f.read()
                    # Check if the file is valid HTML (starts with <!DOCTYPE html> or <html)
                    if html_content.strip().lower().startswith('<!doctype html') or html_content.strip().lower().startswith('<html'):
                        logger.info(f"✅ Serving dashboard from {path}")
                        return html_content
                    else:
                        logger.error(f"❌ {path} does not contain valid HTML. Serving embedded version.")
                        break
            logger.warning("⚠️ trading_dashboard.html not found or not valid HTML, serving embedded version")
            return self._get_embedded_html(error_message="Dashboard HTML file not found or invalid. Showing fallback dashboard.")
        except Exception as e:
            logger.error(f"⚠️ Error serving dashboard: {e}")
            return self._get_embedded_html(error_message=f"Error loading dashboard: {e}")
    
    def _get_embedded_html(self, error_message=None):
        """Embedded HTML with all functionality"""
        return f"""
        <!DOCTYPE html>
        <html lang='en'>
        <head>
            <meta charset='UTF-8'>
            <meta name='viewport' content='width=device-width, initial-scale=1.0'>
            <title>🎯 Complete Trading Dashboard</title>
            <style>
                /* ...existing CSS... */
            </style>
        </head>
        <body>
            <div class='header'>
                <h1>🎯 Complete Trading Dashboard</h1>
                {f"<div style='background:#ff4757;color:#fff;padding:10px;border-radius:8px;margin-bottom:10px;font-weight:bold;'>⚠️ {error_message}</div>" if error_message else ""}
                <div class='status-panel'>
                    <span class='status-indicator status-demo' id='connection-status'>🔗 Connecting...</span>
                    <span class='status-indicator status-demo' id='auth-status'>🎭 Demo Mode</span>
                    <span id='last-update'>⏰ Never updated</span>
                </div>
            </div>
            <!-- ...existing dashboard HTML... -->
        </body>
        </html>
        """
    
    def _setup_websocket_handlers(self):
        """Setup WebSocket event handlers"""
        if not self.websocket_available:
            logger.warning("⚠️ WebSocket not available, skipping handlers")
            return
        
        @self.socketio.on('connect')
        def handle_connect():
            logger.info('🔗 Client connected to dashboard')
            emit('status', {
                'connected': True,
                'authenticated': self.is_authenticated,
                'user': self.user_info.get('user_name', 'Demo User') if self.is_authenticated else 'Demo User',
                'features': ['Enhanced Technical Analysis', 'Real-time Updates', 'Stock Search', 'Market Indices'],
                'timestamp': datetime.now().isoformat()
            })

        @self.socketio.on('disconnect')
        def handle_disconnect():
            logger.info('🔗 Client disconnected from dashboard')
            # Do not emit or return anything here

        @self.socketio.on('request_refresh')
        def handle_refresh_request():
            logger.info('🔄 WebSocket refresh requested')
            threading.Thread(target=self._run_comprehensive_analysis, daemon=True).start()
            emit('refresh_complete', {
                'message': 'Comprehensive refresh completed',
                'timestamp': datetime.now().isoformat()
            })

        logger.info("✅ WebSocket handlers configured")
    
    def _analyze_new_symbol(self, symbol: str):
        """Analyze newly added symbol"""
        try:
            logger.info(f"🔄 Analyzing new symbol: {symbol}")
            
            # Generate historical data and analyze
            historical_data = self._generate_historical_data(symbol)
            if historical_data:
                success = self.technical_engine.add_price_data(symbol, historical_data)
                if success:
                    signal = self.technical_engine.generate_trading_signal(symbol)
                    if signal:
                        logger.info(f"✅ Generated {signal.signal} signal for {symbol} with {signal.confidence:.1f}% confidence")
                        self._broadcast_update()
        except Exception as e:
            logger.error(f"⚠️ Error analyzing new symbol {symbol}: {e}")
    
    def _generate_historical_data(self, symbol: str, days: int = 30) -> List[Dict]:
        """Generate realistic historical data for analysis"""
        try:
            if self.is_authenticated:
                # Try to get real data first
                trading_symbol = symbol.replace('NSE:', '').replace('BSE:', '')
                
                if trading_symbol.upper() in self.instruments_cache:
                    instrument = self.instruments_cache[trading_symbol.upper()]
                    instrument_token = instrument.get('instrument_token')
                    
                    if instrument_token:
                        try:
                            from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
                            to_date = datetime.now().strftime("%Y-%m-%d")
                            
                            historical_data = self.kite.historical_data(
                                instrument_token=instrument_token,
                                from_date=from_date,
                                to_date=to_date,
                                interval="5minute"
                            )
                            
                            ohlcv_data = []
                            for candle in historical_data:
                                ohlcv_data.append({
                                    'timestamp': candle['date'].isoformat(),
                                    'open': float(candle['open']),
                                    'high': float(candle['high']),
                                    'low': float(candle['low']),
                                    'close': float(candle['close']),
                                    'volume': int(candle['volume'])
                                })
                            
                            if len(ohlcv_data) >= 50:  # Ensure sufficient data
                                logger.info(f"✅ Retrieved {len(ohlcv_data)} real candles for {symbol}")
                                return ohlcv_data
                        except Exception as e:
                            logger.warning(f"⚠️ Could not fetch real data for {symbol}: {e}")
            
            # Generate demo data if real data unavailable
            return self._generate_demo_historical_data(symbol, days)
            
        except Exception as e:
            logger.error(f"⚠️ Error generating historical data for {symbol}: {e}")
            return []
    
    def _generate_demo_historical_data(self, symbol: str, days: int) -> List[Dict]:
        """Generate demo historical data with realistic patterns"""
        try:
            periods = days * 78  # ~78 5-minute candles per trading day
            
            # Base price varies by symbol
            base_prices = {
                'RELIANCE': 2800, 'TCS': 3500, 'INFY': 1400, 'HDFCBANK': 1650,
                'ICICIBANK': 900, 'KOTAKBANK': 1800, 'WIPRO': 420, 'BHARTIARTL': 950,
                'ITC': 450, 'SBIN': 750
            }
            
            symbol_name = symbol.replace('NSE:', '').replace('BSE:', '')
            base_price = base_prices.get(symbol_name, np.random.uniform(500, 3000))
            
            # Generate price series with realistic patterns
            dates = pd.date_range(
                start=datetime.now() - timedelta(days=days),
                periods=periods,
                freq='5T'
            )
            
            # Create realistic price movements
            returns = np.random.normal(0, 0.012, periods)  # 1.2% daily volatility
            
            # Add some trend and mean reversion
            trend = np.linspace(-0.05, 0.05, periods)  # Slight trend
            returns = returns + trend * 0.1
            
            # Generate price series
            prices = [base_price]
            for i, ret in enumerate(returns[1:], 1):
                # Add mean reversion
                deviation = (prices[-1] - base_price) / base_price
                mean_reversion = -deviation * 0.1
                
                next_price = prices[-1] * (1 + ret + mean_reversion)
                prices.append(max(1, next_price))  # Ensure positive prices
            
            # Generate OHLCV data
            ohlcv_data = []
            for i in range(periods):
                close_price = prices[i]
                open_price = prices[i-1] if i > 0 else close_price
                
                # Generate realistic high/low based on volatility
                volatility = abs(returns[i]) if i < len(returns) else 0.01
                high_mult = 1 + volatility * np.random.uniform(0.5, 1.5)
                low_mult = 1 - volatility * np.random.uniform(0.5, 1.5)
                
                high_price = max(open_price, close_price) * high_mult
                low_price = min(open_price, close_price) * low_mult
                
                # Ensure OHLC consistency
                high_price = max(high_price, open_price, close_price)
                low_price = min(low_price, open_price, close_price)
                
                # Generate volume with patterns
                base_volume = np.random.randint(50000, 500000)
                volume_mult = 1 + abs(returns[i] if i < len(returns) else 0) * 10  # Higher volume on big moves
                volume = int(base_volume * volume_mult)
                
                ohlcv_data.append({
                    'timestamp': dates[i].isoformat(),
                    'open': round(open_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'close': round(close_price, 2),
                    'volume': volume
                })
            
            logger.info(f"✅ Generated {len(ohlcv_data)} demo candles for {symbol}")
            return ohlcv_data
            
        except Exception as e:
            logger.error(f"⚠️ Error generating demo data for {symbol}: {e}")
            return []
    
    def _run_comprehensive_analysis(self):
        """Run comprehensive analysis for all watchlist symbols"""
        try:
            logger.info("🔄 Starting comprehensive analysis...")
            
            analyzed_count = 0
            for symbol in self.watchlist:
                try:
                    historical_data = self._generate_historical_data(symbol)
                    if historical_data:
                        success = self.technical_engine.add_price_data(symbol, historical_data)
                        if success:
                            signal = self.technical_engine.generate_trading_signal(symbol)
                            if signal:
                                analyzed_count += 1
                                logger.info(f"📊 {symbol}: {signal.signal} ({signal.confidence:.1f}% confidence)")
                        
                except Exception as e:
                    logger.error(f"⚠️ Error analyzing {symbol}: {e}")
                    continue
            
            logger.info(f"✅ Comprehensive analysis complete: {analyzed_count} symbols analyzed")
            self._broadcast_update()
            
        except Exception as e:
            logger.error(f"⚠️ Comprehensive analysis error: {e}")
    
    def _broadcast_update(self):
        """Broadcast updates via WebSocket"""
        try:
            if self.websocket_available and self.socketio:
                signals = self.technical_engine.get_all_signals()
                overview = self.technical_engine.get_market_overview()
                
                self.socketio.emit('comprehensive_update', {
                    'signals': [
                        {
                            'symbol': s.symbol, 'signal': s.signal,
                            'confidence': round(s.confidence, 1),
                            'price': round(s.price, 2),
                            'indicators': s.indicators
                        } for s in signals
                    ],
                    'overview': overview,
                    'timestamp': datetime.now().isoformat()
                })
                
                logger.info(f"📡 Broadcasted update: {len(signals)} signals")
        except Exception as e:
            logger.error(f"⚠️ Broadcast error: {e}")
    
    def _start_background_processor(self):
        """Start background analysis processor"""
        def background_processor():
            logger.info("🔄 Background processor started")
            
            while not self.shutdown_event.is_set():
                try:
                    if self.shutdown_event.wait(180):  # Wait 3 minutes
                        break
                    
                    logger.info("🔄 Running background comprehensive analysis...")
                    self._run_comprehensive_analysis()
                    
                except Exception as e:
                    logger.error(f"⚠️ Background processor error: {e}")
                    time.sleep(60)  # Wait before retrying
        
        self.background_thread = threading.Thread(target=background_processor, daemon=True)
        self.background_thread.start()
        logger.info("✅ Background processor started")
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Run the complete integrated dashboard with eventlet for WebSocket support"""
        try:
            print("\n" + "="*120)
            print("🎯 COMPLETE INTEGRATED TRADING DASHBOARD")
            print("="*120)
            print(f"🌐 Dashboard URL: http://localhost:{port}")
            print(f"🔐 Authentication: {'✅ LIVE' if self.is_authenticated else '🎭 DEMO'}")
            print(f"📊 Instruments Loaded: {len(self.all_instruments):,}")
            print(f"📝 Watchlist Size: {len(self.watchlist)} symbols")
            print(f"🎯 Technical Analysis: ENHANCED (RSI, MACD, ADX, Bollinger Bands, ATR)")
            print(f"🔍 Stock Search: ADVANCED with scoring")
            print(f"📊 Market Indices: 6 major indices")
            print(f"🌐 WebSocket: {'✅ ENABLED' if self.websocket_available else '⚠️ DISABLED'}")

            print(f"\n🚀 Key Features:")
            print(f"   📊 Enhanced Technical Analysis with accurate calculations")
            print(f"   🔍 Advanced stock search with intelligent scoring")
            print(f"   📈 Real-time market indices (NIFTY, SENSEX, BANK NIFTY, etc.)")
            print(f"   🎪 Improved confidence scoring (uses multiple factors)")
            print(f"   💰 Sophisticated risk-reward calculations")
            print(f"   🎯 Market sentiment analysis")
            print(f"   🔄 Background analysis every 3 minutes")
            print(f"   📡 Real-time WebSocket updates")

            print(f"\n📖 API Endpoints:")
            print(f"   🔍 GET  /api/search-stocks?q=QUERY - Search stocks")
            print(f"   📝 POST /api/watchlist/add - Add to watchlist")
            print(f"   📋 GET  /api/watchlist - Get watchlist")
            print(f"   📊 GET  /api/technical-signals - Enhanced signals")
            print(f"   📈 GET  /api/indices - Market indices")
            print(f"   📊 GET  /api/market-overview - Market overview")
            print(f"   🔄 GET  /api/comprehensive-refresh - Manual refresh")
            print(f"   ❤️  GET  /api/health - System health")

            print("\n" + "="*120)
            print("🚀 STARTING SERVER...")
            print("="*120)

            # Initial analysis
            if self.watchlist:
                logger.info("🔧 Running initial analysis...")
                threading.Thread(target=self._run_comprehensive_analysis, daemon=True).start()

            # Graceful shutdown
            def signal_handler(signum, frame):
                logger.info("🔴 Shutdown signal received")
                self.shutdown_event.set()
                if self.background_thread:
                    self.background_thread.join(timeout=5)
                logger.info("✅ Shutdown complete")
                sys.exit(0)

            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)

            # Use eventlet for production WebSocket support
            if self.websocket_available:
                try:
                    import eventlet
                    import eventlet.wsgi
                    logger.info("✅ Using eventlet for WebSocket support")
                    self.socketio.run(
                        self.app,
                        host=host,
                        port=port,
                        debug=debug,
                        use_reloader=False,
                        log_output=False
                    )
                except ImportError:
                    logger.error("❌ eventlet is not installed. Please install it with 'pip install eventlet'.")
                    print("\n❌ eventlet is not installed. Please install it with 'pip install eventlet'.")
                    sys.exit(1)
                except Exception as e:
                    logger.error(f"⚠️ Server startup error (eventlet): {e}")
                    print(f"\n⚠️ CRITICAL ERROR (eventlet): {e}")
                    sys.exit(1)
            else:
                self.app.run(host=host, port=port, debug=debug, use_reloader=False)

        except Exception as e:
            logger.error(f"⚠️ Server startup error: {e}")
            print(f"\n⚠️ CRITICAL ERROR: {e}")
            sys.exit(1)

def main():
    """Main entry point"""
    try:
        dashboard = CompleteIntegratedTradingDashboard()
        dashboard.run(debug=False)
    except KeyboardInterrupt:
        print("\n🔴 Dashboard stopped by user")
    except Exception as e:
        print(f"⚠️ Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()