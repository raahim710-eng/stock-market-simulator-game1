from flask import Flask, request, jsonify, session, send_file
from flask_socketio import SocketIO, emit, join_room, leave_room
import yfinance as yf
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = 'stock_market_game_secret'
socketio = SocketIO(app, cors_allowed_origins="*")

# HTML Head template (shared across all pages)
HTML_HEAD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        @keyframes bounce {{
            0%, 20%, 50%, 80%, 100% {{ transform: translateY(0); }}
            40% {{ transform: translateY(-10px); }}
            60% {{ transform: translateY(-5px); }}
        }}
        .bounce {{ animation: bounce 0.6s; }}
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .fade-in {{ animation: fadeIn 0.5s ease-out; }}
        @keyframes confetti {{
            0% {{ transform: rotateZ(15deg); }}
            25% {{ transform: rotateZ(-15deg); }}
            50% {{ transform: rotateZ(15deg); }}
            75% {{ transform: rotateZ(-15deg); }}
            100% {{ transform: rotateZ(0deg); }}
        }}
        .confetti {{ animation: confetti 1s ease-in-out; }}
        @keyframes pulse {{
            0% {{ transform: scale(1); }}
            50% {{ transform: scale(1.05); }}
            100% {{ transform: scale(1); }}
        }}
        .pulse {{ animation: pulse 0.3s ease-in-out; }}
        @keyframes shake {{
            0%, 100% {{ transform: translateX(0); }}
            25% {{ transform: translateX(-5px); }}
            75% {{ transform: translateX(5px); }}
        }}
        .shake {{ animation: shake 0.3s ease-in-out; }}
        @keyframes rainbow {{
            0% {{ background: linear-gradient(45deg, #ff0000, #ff7f00); }}
            25% {{ background: linear-gradient(45deg, #ff7f00, #ffff00); }}
            50% {{ background: linear-gradient(45deg, #ffff00, #00ff00); }}
            75% {{ background: linear-gradient(45deg, #00ff00, #0000ff); }}
            100% {{ background: linear-gradient(45deg, #0000ff, #ff0000); }}
        }}
        .rainbow {{ animation: rainbow 2s linear infinite; }}
        @keyframes sparkle {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
        }}
        .sparkle {{ animation: sparkle 1s ease-in-out infinite; }}
        .achievement-popup {{
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px 20px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.3);
            z-index: 1000;
            animation: slideInRight 0.5s ease-out;
        }}
        @keyframes slideInRight {{
            from {{ transform: translateX(100%); opacity: 0; }}
            to {{ transform: translateX(0); opacity: 1; }}
        }}
        .level-up {{
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
            padding: 30px;
            border-radius: 20px;
            text-align: center;
            z-index: 2000;
            animation: bounce 0.6s ease-out;
        }}
        .combo-indicator {{
            position: fixed;
            top: 100px;
            right: 20px;
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
            color: white;
            padding: 10px 15px;
            border-radius: 25px;
            font-weight: bold;
            z-index: 999;
        }}
    </style>
    {extra_head}
</head>
<body class="bg-gray-900 text-white min-h-screen">
    {content}
</body>
</html>
"""

class StockMarketGame:
    def __init__(self):
        self.news_events = [
            ("Market Boom!", 15),
            ("Economic Crash!", -15),
            ("Stable Day", 0),
            ("Tech Breakthrough!", 12),
            ("Oil Crisis!", -10),
            ("Strong Recovery", 8),
            ("Interest Rate Hike", -8),
            ("Trade War News", -12),
            ("Innovation Wave", 10),
            ("Market Correction", -5)
        ]
        self.stocks = {
            'Tech': {'price': 100, 'name': 'Technology Sector'},
            'Oil': {'price': 80, 'name': 'Energy Sector'},
            'Auto': {'price': 120, 'name': 'Automotive Sector'},
            'Finance': {'price': 95, 'name': 'Financial Sector'},
            'Healthcare': {'price': 110, 'name': 'Healthcare Sector'},
            'Retail': {'price': 75, 'name': 'Retail Sector'}
        }
        self.user_portfolios = {}
        self.game_state = {}  # Track game progress per user
        self.rooms = {}
        self.achievements = {
            'first_trade': {'name': 'First Trade!', 'description': 'Made your first trade', 'icon': 'handshake'},
            'profit_100': {'name': 'Profit Maker', 'description': 'Made $100+ profit', 'icon': 'dollar-sign'},
            'profit_500': {'name': 'Profit Master', 'description': 'Made $500+ profit', 'icon': 'chart-line'},
            'diversified': {'name': 'Diversified', 'description': 'Own 3+ different stocks', 'icon': 'briefcase'},
            'perfect_day': {'name': 'Perfect Day', 'description': 'Made profit on all trades in one day', 'icon': 'star'},
            'survivor': {'name': 'Market Survivor', 'description': 'Survived a market crash', 'icon': 'shield-alt'},
            'trader_10': {'name': 'Active Trader', 'description': 'Made 10+ trades', 'icon': 'exchange-alt'},
            'millionaire': {'name': 'Millionaire', 'description': 'Reached $2000+ portfolio value', 'icon': 'crown'}
        }
        self.user_achievements = {}  # Track achievements per user
        self.user_levels = {}  # Track user levels and experience
        
    def get_game_state(self, user_id):
        """Get or initialize game state for a user"""
        if user_id not in self.game_state:
            self.game_state[user_id] = {
                'current_day': 1,
                'total_days': 7,
                'start_cash': 1000.00,
                'game_status': 'active'  # active, won, lost
            }
            self.user_portfolios[user_id] = {
                'cash': 1000.00,
                'holdings': {'Tech': 0, 'Oil': 0, 'Auto': 0, 'Finance': 0, 'Healthcare': 0, 'Retail': 0}
            }
            self.user_achievements[user_id] = []
            self.user_levels[user_id] = {'level': 1, 'experience': 0, 'trades_count': 0, 'total_profit': 0}
        return self.game_state[user_id]
    
    def get_next_news_event(self):
        """Get a random news event that affects stock prices"""
        return random.choice(self.news_events)
    
    def update_prices_with_news(self, news_event, effect):
        """Update stock prices based on news event"""
        for symbol in self.stocks:
            change = random.randint(-5, 5) + effect
            self.stocks[symbol]['price'] += change
            if self.stocks[symbol]['price'] < 10:
                self.stocks[symbol]['price'] = 10
    
    def advance_day(self, user_id):
        """Advance to the next day"""
        game_state = self.get_game_state(user_id)
        
        if game_state['current_day'] < game_state['total_days']:
            game_state['current_day'] += 1
            # Get news and update prices
            news_event, effect = self.get_next_news_event()
            self.update_prices_with_news(news_event, effect)
            return news_event, effect
        
        # Check if game should end
        portfolio = self.user_portfolios[user_id]
        current_value = portfolio['cash']
        for symbol in portfolio['holdings']:
            current_value += portfolio['holdings'][symbol] * self.stocks[symbol]['price']
        
        if current_value > game_state['start_cash']:
            game_state['game_status'] = 'won'
        else:
            game_state['game_status'] = 'lost'
        
        return None, None
    
    def buy_stock(self, user_id, stock_symbol, quantity):
        """Buy stocks"""
        portfolio = self.user_portfolios.get(user_id)
        if not portfolio:
            return False, "Game not initialized"
        
        stock = self.stocks.get(stock_symbol)
        if not stock:
            return False, "Stock not found"
        
        cost = quantity * stock['price']
        if portfolio['cash'] < cost:
            return False, "Insufficient funds"
        
        portfolio['cash'] -= cost
        portfolio['holdings'][stock_symbol] += quantity
        self.check_achievements(user_id, 'buy')
        self.update_experience(user_id, 'buy', -cost)
        return True, f"Bought {quantity} {stock_symbol} shares"
    
    def sell_stock(self, user_id, stock_symbol, quantity):
        """Sell stocks"""
        portfolio = self.user_portfolios.get(user_id)
        if not portfolio:
            return False, "Game not initialized"
        
        stock = self.stocks.get(stock_symbol)
        if not stock:
            return False, "Stock not found"
        
        if portfolio['holdings'][stock_symbol] < quantity:
            return False, "Insufficient shares"
        
        proceeds = quantity * stock['price']
        portfolio['cash'] += proceeds
        portfolio['holdings'][stock_symbol] -= quantity
        self.check_achievements(user_id, 'sell')
        self.update_experience(user_id, 'sell', proceeds)
        return True, f"Sold {quantity} {stock_symbol} shares"
    
    def skip_turn(self, user_id):
        """Skip a turn"""
        return True, "Turn skipped"
    
    def check_achievements(self, user_id, action_type=None):
        """Check and award achievements"""
        if user_id not in self.user_achievements:
            return []
        
        new_achievements = []
        portfolio = self.user_portfolios.get(user_id, {})
        level_data = self.user_levels.get(user_id, {})
        
        # First Trade
        if 'first_trade' not in self.user_achievements[user_id] and level_data.get('trades_count', 0) >= 1:
            self.user_achievements[user_id].append('first_trade')
            new_achievements.append(self.achievements['first_trade'])
        
        # Profit achievements
        current_value = portfolio.get('cash', 0)
        for symbol, holdings in portfolio.get('holdings', {}).items():
            if symbol in self.stocks:
                current_value += holdings * self.stocks[symbol]['price']
        
        profit = current_value - 1000  # Starting cash
        
        if profit >= 100 and 'profit_100' not in self.user_achievements[user_id]:
            self.user_achievements[user_id].append('profit_100')
            new_achievements.append(self.achievements['profit_100'])
        
        if profit >= 500 and 'profit_500' not in self.user_achievements[user_id]:
            self.user_achievements[user_id].append('profit_500')
            new_achievements.append(self.achievements['profit_500'])
        
        # Diversified portfolio
        owned_stocks = sum(1 for h in portfolio.get('holdings', {}).values() if h > 0)
        if owned_stocks >= 3 and 'diversified' not in self.user_achievements[user_id]:
            self.user_achievements[user_id].append('diversified')
            new_achievements.append(self.achievements['diversified'])
        
        # Active trader
        if level_data.get('trades_count', 0) >= 10 and 'trader_10' not in self.user_achievements[user_id]:
            self.user_achievements[user_id].append('trader_10')
            new_achievements.append(self.achievements['trader_10'])
        
        # Millionaire
        if current_value >= 2000 and 'millionaire' not in self.user_achievements[user_id]:
            self.user_achievements[user_id].append('millionaire')
            new_achievements.append(self.achievements['millionaire'])
        
        return new_achievements
    
    def update_experience(self, user_id, action_type, profit=0):
        """Update user experience and check for level ups"""
        if user_id not in self.user_levels:
            self.user_levels[user_id] = {'level': 1, 'experience': 0, 'trades_count': 0, 'total_profit': 0}
        
        level_data = self.user_levels[user_id]
        
        # Award experience based on action
        if action_type == 'buy' or action_type == 'sell':
            level_data['trades_count'] += 1
            level_data['experience'] += 10
            if profit > 0:
                level_data['experience'] += int(profit / 10)
                level_data['total_profit'] += profit
        
        # Check for level up
        new_level = 1 + (level_data['experience'] // 100)
        if new_level > level_data['level']:
            level_data['level'] = new_level
            return True, new_level
        
        return False, level_data['level']
    
    def get_portfolio_value(self, user_id):
        """Calculate total portfolio value"""
        portfolio = self.user_portfolios.get(user_id, {'cash': 0, 'holdings': {}})
        total = portfolio['cash']
        for symbol in portfolio['holdings']:
            if symbol in self.stocks:
                total += portfolio['holdings'][symbol] * self.stocks[symbol]['price']
            total += portfolio['holdings'][symbol] * self.stocks[symbol]['price']
        return round(total, 2)
    
    def get_game_status(self, user_id):
        """Get current game status"""
        game_state = self.get_game_state(user_id)
        portfolio_value = self.get_portfolio_value(user_id)
        
        return {
            'current_day': game_state['current_day'],
            'total_days': game_state['total_days'],
            'portfolio_value': portfolio_value,
            'start_cash': game_state['start_cash'],
            'game_status': game_state['game_status'],
            'portfolio': self.user_portfolios[user_id],
            'stocks': {s: self.stocks[s]['price'] for s in self.stocks}
        }

class TutorialInstructor:
    def __init__(self):
        self.lessons = [
            {
                'id': 1,
                'title': 'Welcome to Stock Market Game!',
                'content': 'Learn the basics of stock trading in a risk-free environment.',
                'tips': ['Start with small investments', 'Diversify your portfolio', 'Watch market trends']
            },
            {
                'id': 2,
                'title': 'Understanding Stock Prices',
                'content': 'Stock prices fluctuate based on supply and demand, company performance, and market conditions.',
                'tips': ['Buy low, sell high', 'Research companies before investing', 'Don\'t panic sell']
            },
            {
                'id': 3,
                'title': 'Portfolio Management',
                'content': 'A good portfolio balances risk and reward across different stocks.',
                'tips': ['Don\'t put all eggs in one basket', 'Rebalance periodically', 'Set stop-loss limits']
            }
        ]
        
    def get_lesson(self, lesson_id):
        for lesson in self.lessons:
            if lesson['id'] == lesson_id:
                return lesson
        return None
        
    def get_all_lessons(self):
        return self.lessons

class AIAssistant:
    def __init__(self):
        self.advice_types = ['buy', 'sell', 'hold', 'watch']
        
    def get_market_analysis(self, game_instance):
        analysis = []
        
        for symbol, data in game_instance.stocks.items():
            if data['price'] > 2000:
                risk_level = 'high'
            elif data['price'] > 500:
                risk_level = 'medium'
            else:
                risk_level = 'low'
                
            advice = random.choice(self.advice_types)
            
            analysis.append({
                'symbol': symbol,
                'name': data['name'],
                'price': round(data['price'], 2),
                'risk_level': risk_level,
                'advice': advice,
                'reason': self.get_advice_reason(advice, risk_level)
            })
            
        return analysis
        
    def get_advice_reason(self, advice, risk_level):
        reasons = {
            'buy': [
                'Strong fundamentals and growth potential',
                'Undervalued compared to peers',
                'Positive market sentiment'
            ],
            'sell': [
                'Overvalued at current price',
                'Negative market trends',
                'Consider taking profits'
            ],
            'hold': [
                'Stable performance expected',
                'Wait for better entry point',
                'Long-term growth story intact'
            ],
            'watch': [
                'High volatility - be cautious',
                'Wait for clearer signals',
                'Monitor closely'
            ]
        }
        return random.choice(reasons.get(advice, []))

game = StockMarketGame()
instructor = TutorialInstructor()
ai_assistant = AIAssistant()

# HTML Generator Functions
def build_home_page():
    """Generate home page HTML"""
    content = """
    <div class="container mx-auto px-4 py-16">
        <header class="text-center mb-16">
            <h1 class="text-6xl font-bold mb-4 text-blue-400">
                <i class="fas fa-chart-line"></i> Stock Market Game
            </h1>
            <p class="text-xl text-gray-400 mb-8">Learn, Trade, and Compete in the World of Stocks</p>
            <p class="text-lg text-gray-300">Master the art of stock trading with AI guidance, interactive tutorials, and real-time multiplayer action.</p>
        </header>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-6xl mx-auto">
            <div class="bg-gray-800 rounded-xl p-8 hover:bg-gray-700 transition-all duration-300 transform hover:scale-105 cursor-pointer" onclick="window.location.href='/game'">
                <div class="text-center">
                    <div class="bg-blue-600 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <i class="fas fa-gamepad text-3xl"></i>
                    </div>
                    <h3 class="text-2xl font-bold mb-4 text-blue-400">Play Game</h3>
                    <p class="text-gray-300 mb-6">Start trading stocks in our interactive simulation. Buy low, sell high, and build your portfolio.</p>
                </div>
            </div>
            <div class="bg-gray-800 rounded-xl p-8 hover:bg-gray-700 transition-all duration-300 transform hover:scale-105 cursor-pointer" onclick="window.location.href='/tutorial'">
                <div class="text-center">
                    <div class="bg-purple-600 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <i class="fas fa-graduation-cap text-3xl"></i>
                    </div>
                    <h3 class="text-2xl font-bold mb-4 text-purple-400">Tutorial</h3>
                    <p class="text-gray-300 mb-6">Learn the fundamentals of stock trading with our comprehensive tutorials.</p>
                </div>
            </div>
            <div class="bg-gray-800 rounded-xl p-8 hover:bg-gray-700 transition-all duration-300 transform hover:scale-105 cursor-pointer" onclick="window.location.href='/online'">
                <div class="text-center">
                    <div class="bg-green-600 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <i class="fas fa-users text-3xl"></i>
                    </div>
                    <h3 class="text-2xl font-bold mb-4 text-green-400">Play Online</h3>
                    <p class="text-gray-300 mb-6">Compete against other players in real-time multiplayer battles.</p>
                </div>
            </div>
            <div class="bg-gray-800 rounded-xl p-8 hover:bg-gray-700 transition-all duration-300 transform hover:scale-105 cursor-pointer" onclick="window.location.href='/ai-bot'">
                <div class="text-center">
                    <div class="bg-cyan-600 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <i class="fas fa-robot text-3xl"></i>
                    </div>
                    <h3 class="text-2xl font-bold mb-4 text-cyan-400">AI Assistant</h3>
                    <p class="text-gray-300 mb-6">Get trading advice from our AI expert, available 24/7.</p>
                </div>
            </div>
        </div>
        <div class="mt-8 text-center">
            <a href="/download/app.py" class="inline-block bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-3 px-6 rounded-lg transition">Download app.py</a>
        </div>
    </div>
    """
    return HTML_HEAD.format(
        title="Stock Market Game - Home",
        content=content,
        extra_head=""
    )

def build_game_page():
    """Generate game page HTML with full trading functionality"""
    content = """
    <div class="container mx-auto px-4 py-8">
        <nav class="mb-8"><a href="/" class="text-blue-400 hover:text-blue-300 transition"><i class="fas fa-home"></i> Back to Home</a></nav>
        <header class="text-center mb-12">
            <h1 class="text-5xl font-bold mb-4 text-blue-400"><i class="fas fa-chart-line"></i> Stock Market Game</h1>
            <p class="text-xl text-gray-400">Compete against the market for 7 days!</p>
            <div class="mt-6 max-w-md mx-auto">
                <div class="bg-gray-700 rounded-full h-4 mb-2">
                    <div id="progress-bar" class="bg-gradient-to-r from-blue-500 to-green-500 h-4 rounded-full transition-all duration-500" style="width: 14.28%"></div>
                </div>
                <p class="text-sm text-gray-400">Day <span id="progress-day">1</span> of 7</p>
            </div>
        </header>

        <div class="bg-gradient-to-r from-blue-800 to-blue-600 rounded-lg p-8 mb-8">
            <div class="grid grid-cols-1 md:grid-cols-5 gap-6 text-center">
                <div><h3 class="text-gray-300 mb-2">?? Day</h3><p class="text-4xl font-bold" id="current-day">1</p><p class="text-gray-300 text-sm">of 7</p></div>
                <div><h3 class="text-gray-300 mb-2">?? Cash</h3><p class="text-4xl font-bold text-green-300" id="cash-balance">$1,000</p></div>
                <div><h3 class="text-gray-300 mb-2">?? Portfolio Value</h3><p class="text-4xl font-bold text-yellow-300" id="portfolio-value">$1,000</p></div>
                <div><h3 class="text-gray-300 mb-2">?? Level</h3><p class="text-4xl font-bold text-purple-300" id="player-level">1</p><p class="text-gray-300 text-sm">?? <span id="player-exp">0</span> XP</p></div>
                <div><h3 class="text-gray-300 mb-2">?? Status</h3><p class="text-3xl font-bold" id="game-status">Active</p></div>
            </div>
        </div>

        <!-- Achievements Section -->
        <div class="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 class="text-2xl font-bold text-yellow-400 mb-4"><i class="fas fa-trophy"></i> Achievements</h2>
            <div id="achievements-grid" class="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-handshake text-2xl mb-2"></i>
                    <p class="text-sm">First Trade!</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-dollar-sign text-2xl mb-2"></i>
                    <p class="text-sm">Profit Maker</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-chart-line text-2xl mb-2"></i>
                    <p class="text-sm">Profit Master</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-briefcase text-2xl mb-2"></i>
                    <p class="text-sm">Diversified</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-star text-2xl mb-2"></i>
                    <p class="text-sm">Perfect Day</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-shield-alt text-2xl mb-2"></i>
                    <p class="text-sm">Market Survivor</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-exchange-alt text-2xl mb-2"></i>
                    <p class="text-sm">Active Trader</p>
                </div>
                <div class="bg-gray-700 p-3 rounded text-center opacity-50">
                    <i class="fas fa-crown text-2xl mb-2"></i>
                    <p class="text-sm">Millionaire</p>
                </div>
            </div>
        </div>

        <div id="news-container" class="hidden mb-8"><div class="bg-yellow-900 border-l-4 border-yellow-500 p-6 rounded"><div class="flex items-start"><div class="text-3xl mr-4">📰</div><div><h3 class="font-bold text-xl text-yellow-300" id="news-title"></h3><p class="text-gray-200" id="news-effect"></p></div></div></div></div>

        <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div class="bg-gray-800 rounded-lg p-6">
                <h2 class="text-2xl font-bold text-green-400 mb-6"><i class="fas fa-briefcase"></i> Your Portfolio</h2>
                <div id="holdings" class="space-y-3"><p class="text-gray-400">Initializing...</p></div>
            </div>

            <div class="bg-gray-800 rounded-lg p-6">
                <h2 class="text-2xl font-bold text-blue-400 mb-6"><i class="fas fa-dollar-sign"></i> Stock Prices</h2>
                <div id="stocks-list" class="space-y-3"><p class="text-gray-400">Loading prices...</p></div>
            </div>

            <div class="bg-gray-800 rounded-lg p-6">
                <h2 class="text-2xl font-bold text-purple-400 mb-6"><i class="fas fa-exchange-alt"></i> Take Action</h2>
                <div class="space-y-4">
                    <div class="bg-gray-700 p-4 rounded">
                        <h3 class="font-bold text-green-400 mb-3">💚 Buy Stock</h3>
                        <select id="buy-stock" class="w-full bg-gray-600 text-white p-2 rounded mb-2"><option value="">Select stock...</option></select>
                        <input type="number" id="buy-qty" min="1" value="1" class="w-full bg-gray-600 text-white p-2 rounded mb-2">
                        <button onclick="performBuy()" class="w-full bg-green-600 hover:bg-green-700 px-4 py-2 rounded font-bold">Buy</button>
                    </div>
                    <div class="bg-gray-700 p-4 rounded">
                        <h3 class="font-bold text-red-400 mb-3">❤️ Sell Stock</h3>
                        <select id="sell-stock" class="w-full bg-gray-600 text-white p-2 rounded mb-2"><option value="">Select stock...</option></select>
                        <input type="number" id="sell-qty" min="1" value="1" class="w-full bg-gray-600 text-white p-2 rounded mb-2">
                        <button onclick="performSell()" class="w-full bg-red-600 hover:bg-red-700 px-4 py-2 rounded font-bold">Sell</button>
                    </div>
                    <button onclick="performSkip()" class="w-full bg-gray-600 hover:bg-gray-500 px-4 py-3 rounded font-bold">⏭️ Skip This Day</button>
                </div>
                <div id="message" class="mt-4 p-4 rounded hidden"></div>
                <div id="tip" class="mt-4 p-4 bg-blue-900 border-l-4 border-blue-500 rounded hidden">
                    <div class="flex items-start"><div class="text-2xl mr-3">💡</div><div><h4 class="font-bold text-blue-300">Trading Tip</h4><p id="tip-text" class="text-gray-200 text-sm"></p></div></div>
                </div>
            </div>
        </div>

        <div id="game-over-modal" class="fixed inset-0 bg-black bg-opacity-70 hidden flex items-center justify-center z-50">
            <div class="bg-gray-800 rounded-lg p-8 max-w-lg w-full mx-4 text-center">
                <div id="result-icon" class="text-6xl mb-6"></div>
                <h2 id="result-title" class="text-4xl font-bold mb-4"></h2>
                <p id="result-message" class="text-gray-300 text-lg mb-6"></p>
                <div class="bg-gray-700 p-4 rounded mb-6 text-left">
                    <p class="text-sm text-gray-400 mb-2">Final Results:</p>
                    <p>Starting Cash: <span id="result-start" class="font-bold text-yellow-300"></span></p>
                    <p>Final Value: <span id="result-final" class="font-bold text-green-300"></span></p>
                    <p>Profit/Loss: <span id="result-diff" class="font-bold"></span></p>
                </div>
                <button onclick="location.reload()" class="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded font-bold">Play Again</button>
            </div>
        </div>
    </div>

    <script>
        let currentUserId = 'player_' + Math.random().toString(36).substr(2, 9);
        let gameData = {};
        let playerLevel = 1;
        let playerExp = 0;
        let unlockedAchievements = [];
        let comboCount = 0;
        let lastTradeProfit = 0;
        
        const tradingTips = ["Diversify your portfolio!","Buy low, sell high!","Watch news events!","Don't invest more than you can lose","Patience is key","Research before investing","Market trends unpredictable","Set investment goals"];
        
        // Sound effects using Web Audio API
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        
        function playSound(frequency, duration, type = 'sine') {
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);
            
            oscillator.frequency.value = frequency;
            oscillator.type = type;
            
            gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + duration);
            
            oscillator.start(audioContext.currentTime);
            oscillator.stop(audioContext.currentTime + duration);
        }
        
        function playBuySound() {
            playSound(523, 0.1); // C5 note
            setTimeout(() => playSound(659, 0.1), 50); // E5 note
        }
        
        function playSellSound() {
            playSound(392, 0.1); // G4 note
            setTimeout(() => playSound(523, 0.1), 50); // C5 note
        }
        
        function playAchievementSound() {
            playSound(523, 0.1); // C5
            setTimeout(() => playSound(659, 0.1), 100); // E5
            setTimeout(() => playSound(784, 0.1), 200); // G5
            setTimeout(() => playSound(1047, 0.2), 300); // C6
        }
        
        function playLevelUpSound() {
            for (let i = 0; i < 5; i++) {
                setTimeout(() => playSound(523 + (i * 100), 0.15), i * 100);
            }
        }
        
        function showAchievementPopup(achievement) {
            const popup = document.createElement('div');
            popup.className = 'achievement-popup';
            popup.innerHTML = `
                <div class="flex items-center">
                    <i class="fas fa-${achievement.icon} text-2xl mr-3"></i>
                    <div>
                        <h4 class="font-bold">${achievement.name}</h4>
                        <p class="text-sm">${achievement.description}</p>
                    </div>
                </div>
            `;
            document.body.appendChild(popup);
            
            playAchievementSound();
            
            setTimeout(() => {
                popup.style.animation = 'slideInRight 0.5s ease-out reverse';
                setTimeout(() => popup.remove(), 500);
            }, 3000);
        }
        
        function showLevelUp(newLevel) {
            const levelUpDiv = document.createElement('div');
            levelUpDiv.className = 'level-up';
            levelUpDiv.innerHTML = `
                <i class="fas fa-level-up-alt text-5xl mb-4"></i>
                <h2 class="text-3xl font-bold mb-2">LEVEL UP!</h2>
                <p class="text-xl">You reached Level ${newLevel}!</p>
            `;
            document.body.appendChild(levelUpDiv);
            
            playLevelUpSound();
            
            setTimeout(() => levelUpDiv.remove(), 3000);
        }
        
        function updateCombo() {
            if (lastTradeProfit > 0) {
                comboCount++;
                if (comboCount > 1) {
                    const comboDiv = document.createElement('div');
                    comboDiv.className = 'combo-indicator';
                    comboDiv.innerHTML = `?? ${comboCount}x COMBO!`;
                    document.body.appendChild(comboDiv);
                    
                    setTimeout(() => comboDiv.remove(), 2000);
                }
            } else {
                comboCount = 0;
            }
        }
        
        function animateElement(elementId, animation) {
            const element = document.getElementById(elementId);
            if (element) {
                element.classList.add(animation);
                setTimeout(() => element.classList.remove(animation), 600);
            }
        }
        
        document.addEventListener('DOMContentLoaded', initializeGame);
        
        async function initializeGame() {
            try {
                const resp = await fetch('/api/game-state/' + currentUserId);
                gameData = await resp.json();
                updateDisplay();
            } catch (e) { console.error(e); }
        }
        
        async function updateDisplay() {
            try {
                const resp = await fetch('/api/game-state/' + currentUserId);
                gameData = await resp.json();
                document.getElementById('current-day').textContent = gameData.current_day;
                document.getElementById('cash-balance').textContent = '$' + gameData.portfolio.cash.toFixed(0);
                document.getElementById('portfolio-value').textContent = '$' + gameData.portfolio_value.toFixed(0);
                document.getElementById('game-status').textContent = gameData.game_status === 'active' ? 'Active' : gameData.game_status.toUpperCase();
                document.getElementById('progress-bar').style.width = (gameData.current_day / 7 * 100) + '%';
                document.getElementById('progress-day').textContent = gameData.current_day;
                
                if (gameData.game_status !== 'active') showGameOver(gameData.game_status === 'won', gameData);
                
                const h = document.getElementById('holdings');
                h.innerHTML = '';
                Object.entries(gameData.portfolio.holdings).forEach(([s, q]) => {
                    if (q > 0) h.innerHTML += `<div class="flex justify-between py-2 border-b border-gray-700"><span>${s}: ${q} shares</span><span class="text-green-400">$${(q * gameData.stocks[s]).toFixed(0)}</span></div>`;
                });
                if (h.innerHTML === '') h.innerHTML = '<p class="text-gray-500">No stocks owned</p>';
                
                const sl = document.getElementById('stocks-list');
                sl.innerHTML = '';
                Object.entries(gameData.stocks).forEach(([s, p]) => {
                    sl.innerHTML += `<div class="bg-gray-700 p-3 rounded flex justify-between"><span class="font-bold">${s}</span><span class="text-yellow-300 font-bold">$${p.toFixed(2)}</span></div>`;
                });
                populateSelects();
                
                // Load level and achievements
                await updateLevel();
                await checkAchievements();
            } catch (e) { console.error(e); }
        }
        
        function populateSelects() {
            const bs = document.getElementById('buy-stock');
            const ss = document.getElementById('sell-stock');
            bs.innerHTML = '<option value="">Select stock...</option>';
            ss.innerHTML = '<option value="">Select stock...</option>';
            Object.entries(gameData.stocks).forEach(([s, p]) => {
                bs.innerHTML += `<option value="${s}">${s} - $${p.toFixed(2)}</option>`;
                if (gameData.portfolio.holdings[s] > 0) ss.innerHTML += `<option value="${s}">${s} - ${gameData.portfolio.holdings[s]} shares</option>`;
            });
        }
        
        async function checkAchievements() {
            try {
                const resp = await fetch('/api/achievements/' + currentUserId);
                const data = await resp.json();
                
                // Check for new achievements
                data.achievements.forEach(achievementId => {
                    if (!unlockedAchievements.includes(achievementId)) {
                        unlockedAchievements.push(achievementId);
                        const achievement = data.all_achievements[achievementId];
                        if (achievement) {
                            showAchievementPopup(achievement);
                            updateAchievementDisplay(achievementId, true);
                        }
                    }
                });
            } catch (e) { console.error('Error checking achievements:', e); }
        }
        
        async function updateLevel() {
            try {
                const resp = await fetch('/api/level/' + currentUserId);
                const levelData = await resp.json();
                
                const oldLevel = playerLevel;
                playerLevel = levelData.level;
                playerExp = levelData.experience;
                
                document.getElementById('player-level').textContent = playerLevel;
                document.getElementById('player-exp').textContent = playerExp;
                
                if (playerLevel > oldLevel) {
                    showLevelUp(playerLevel);
                    animateElement('player-level', 'bounce');
                }
            } catch (e) { console.error('Error updating level:', e); }
        }
        
        function updateAchievementDisplay(achievementId, unlocked) {
            const achievementIcons = {
                'first_trade': 'fa-handshake',
                'profit_100': 'fa-dollar-sign',
                'profit_500': 'fa-chart-line',
                'diversified': 'fa-briefcase',
                'perfect_day': 'fa-star',
                'survivor': 'fa-shield-alt',
                'trader_10': 'fa-exchange-alt',
                'millionaire': 'fa-crown'
            };
            
            const achievementNames = {
                'first_trade': 'First Trade!',
                'profit_100': 'Profit Maker',
                'profit_500': 'Profit Master',
                'diversified': 'Diversified',
                'perfect_day': 'Perfect Day',
                'survivor': 'Market Survivor',
                'trader_10': 'Active Trader',
                'millionaire': 'Millionaire'
            };
            
            // Find and update the achievement in the grid
            const achievementElements = document.querySelectorAll('#achievements-grid > div');
            achievementElements.forEach(element => {
                const icon = element.querySelector('i');
                const name = element.querySelector('p');
                if (icon && name && achievementIcons[achievementId] && achievementNames[achievementId]) {
                    if (icon.className.includes(achievementIcons[achievementId]) && name.textContent === achievementNames[achievementId]) {
                        if (unlocked) {
                            element.classList.remove('opacity-50');
                            element.classList.add('bg-gradient-to-r', 'from-yellow-600', 'to-orange-600', 'sparkle');
                            animateElement(element.id || 'achievements-grid', 'bounce');
                        }
                    }
                }
            });
        }
        
        async function performBuy() {
            const s = document.getElementById('buy-stock').value;
            const q = parseInt(document.getElementById('buy-qty').value);
            if (!s || q < 1) { showMessage('Please select stock and quantity', 'error'); animateElement('buy-stock', 'shake'); return; }
            try {
                animateElement('cash-balance', 'pulse');
                const resp = await fetch('/api/buy', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_id: currentUserId, symbol: s, quantity: q }) });
                const r = await resp.json();
                showMessage(r.message, r.success ? 'success' : 'error');
                if (r.success) { 
                    playBuySound();
                    showTip(); 
                    progressDay(); 
                    checkAchievements();
                    updateLevel();
                } else {
                    animateElement('buy-stock', 'shake');
                }
            } catch (e) { showMessage('Error executing trade', 'error'); }
        }
        
        async function performSell() {
            const s = document.getElementById('sell-stock').value;
            const q = parseInt(document.getElementById('sell-qty').value);
            if (!s || q < 1) { showMessage('Please select stock and quantity', 'error'); animateElement('sell-stock', 'shake'); return; }
            try {
                animateElement('portfolio-value', 'pulse');
                const resp = await fetch('/api/sell', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_id: currentUserId, symbol: s, quantity: q }) });
                const r = await resp.json();
                showMessage(r.message, r.success ? 'success' : 'error');
                if (r.success) { 
                    playSellSound();
                    showTip(); 
                    progressDay(); 
                    checkAchievements();
                    updateLevel();
                    updateCombo();
                } else {
                    animateElement('sell-stock', 'shake');
                }
            } catch (e) { showMessage('Error executing trade', 'error'); }
        }
        
        async function performSkip() {
            try {
                const resp = await fetch('/api/skip/' + currentUserId, { method: 'POST', headers: { 'Content-Type': 'application/json' } });
                const r = await resp.json();
                if (r.status.game_status !== 'won' && r.status.game_status !== 'lost') showNews(r.news);
                showTip();
                updateDisplay();
            } catch (e) { showMessage('Error skipping turn', 'error'); }
        }
        
        async function progressDay() {
            try {
                const resp = await fetch('/api/next-day/' + currentUserId, { method: 'POST', headers: { 'Content-Type': 'application/json' } });
                const r = await resp.json();
                if (r.success) showNews(r.news);
                updateDisplay();
            } catch (e) { console.error(e); }
        }
        
        function showNews(n) {
            const c = document.getElementById('news-container');
            if (n) {
                document.getElementById('news-title').textContent = n;
                document.getElementById('news-effect').textContent = 'Stock prices have changed!';
                c.classList.remove('hidden');
                setTimeout(() => c.classList.add('hidden'), 4000);
            }
        }
        
        function showMessage(m, t) {
            const e = document.getElementById('message');
            e.textContent = m;
            e.className = `mt-4 p-4 rounded ${t === 'success' ? 'bg-green-700' : 'bg-red-700'}`;
            e.classList.remove('hidden');
            setTimeout(() => e.classList.add('hidden'), 3000);
        }
        
        function showTip() {
            const t = document.getElementById('tip');
            document.getElementById('tip-text').textContent = tradingTips[Math.floor(Math.random() * tradingTips.length)];
            t.classList.remove('hidden');
            setTimeout(() => t.classList.add('hidden'), 5000);
        }
        
        function showGameOver(won, d) {
            const m = document.getElementById('game-over-modal');
            const i = document.getElementById('result-icon');
            const t = document.getElementById('result-title');
            const msg = document.getElementById('result-message');
            const diff = d.portfolio_value - d.start_cash;
            if (won) { i.textContent = '🏆'; t.textContent = 'YOU WIN!'; t.className = 'text-4xl font-bold text-green-400 mb-4'; msg.textContent = 'Congratulations! Portfolio grew!'; }
            else { i.textContent = '📉'; t.textContent = 'YOU LOST'; t.className = 'text-4xl font-bold text-red-400 mb-4'; msg.textContent = 'Portfolio decreased. Try again!'; }
            document.getElementById('result-start').textContent = '$' + d.start_cash.toFixed(0);
            document.getElementById('result-final').textContent = '$' + d.portfolio_value.toFixed(0);
            document.getElementById('result-diff').textContent = (diff >= 0 ? '+' : '') + '$' + diff.toFixed(0);
            document.getElementById('result-diff').className = 'font-bold ' + (diff >= 0 ? 'text-green-300' : 'text-red-300');
            m.classList.remove('hidden');
        }
    </script>
    """
    return HTML_HEAD.format(
        title="Stock Market Game",
        content=content,
        extra_head=""
    )

def build_tutorial_page():
    """Generate tutorial page HTML"""
    content = """
    <div class="container mx-auto px-4 py-8">
        <nav class="mb-8">
            <a href="/" class="text-blue-400 hover:text-blue-300 transition">
                <i class="fas fa-home"></i> Back to Home
            </a>
        </nav>

        <header class="text-center mb-12">
            <h1 class="text-4xl font-bold mb-4 text-purple-400">
                <i class="fas fa-graduation-cap"></i> Stock Trading Tutorial
            </h1>
            <p class="text-xl text-gray-400">Master the fundamentals of stock market investing</p>
        </header>

        <div class="max-w-4xl mx-auto">
            <div class="bg-gray-800 rounded-lg p-6 mb-8">
                <h2 class="text-2xl font-semibold mb-4 text-purple-400">Select a Lesson</h2>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4" id="lesson-buttons"></div>
            </div>

            <div id="lesson-display" class="hidden bg-gray-800 rounded-lg p-8 mb-8">
                <h2 class="text-3xl font-bold text-purple-400 mb-6" id="lesson-title"></h2>
                <p class="text-gray-300 text-lg leading-relaxed mb-8" id="lesson-content"></p>
                <div class="bg-gray-700 rounded-lg p-6 mb-8">
                    <h3 class="text-xl font-semibold mb-4 text-yellow-400">
                        <i class="fas fa-lightbulb"></i> Key Tips & Strategies
                    </h3>
                    <ul id="lesson-tips" class="space-y-3"></ul>
                </div>
                <div class="flex justify-between items-center gap-4">
                    <button id="prev-lesson" class="bg-gray-600 hover:bg-gray-500 px-6 py-3 rounded-lg transition">Previous</button>
                    <button id="next-lesson" class="bg-purple-600 hover:bg-purple-700 px-6 py-3 rounded-lg transition">Next</button>
                </div>
            </div>
        </div>
    </div>

    <script>
        let lessons = [];
        let currentLessonIndex = -1;

        async function loadLessons() {
            try {
                const response = await fetch('/api/lessons');
                lessons = await response.json();
                displayLessonButtons();
            } catch (error) {
                console.error('Error:', error);
            }
        }

        function displayLessonButtons() {
            const container = document.getElementById('lesson-buttons');
            container.innerHTML = '';
            lessons.forEach((lesson, index) => {
                const button = document.createElement('button');
                button.className = 'bg-gray-700 hover:bg-gray-600 p-4 rounded-lg text-left transition';
                button.innerHTML = '<h3 class="font-semibold text-purple-400">' + lesson.title + '</h3><p class="text-sm text-gray-400">Lesson ' + lesson.id + '</p>';
                button.onclick = () => showLesson(index);
                container.appendChild(button);
            });
        }

        function showLesson(index) {
            currentLessonIndex = index;
            const lesson = lessons[index];
            document.getElementById('lesson-display').classList.remove('hidden');
            document.getElementById('lesson-title').textContent = lesson.title;
            document.getElementById('lesson-content').textContent = lesson.content;
            const tipsContainer = document.getElementById('lesson-tips');
            tipsContainer.innerHTML = '';
            lesson.tips.forEach(tip => {
                tipsContainer.innerHTML += '<li class="flex items-start"><i class="fas fa-check-circle text-green-400 mt-1 mr-3"></i><span class="text-gray-300">' + tip + '</span></li>';
            });
            updateNavigation();
        }

        function updateNavigation() {
            document.getElementById('prev-lesson').disabled = currentLessonIndex <= 0;
            document.getElementById('next-lesson').disabled = currentLessonIndex >= lessons.length - 1;
            document.getElementById('prev-lesson').onclick = () => currentLessonIndex > 0 && showLesson(currentLessonIndex - 1);
            document.getElementById('next-lesson').onclick = () => currentLessonIndex < lessons.length - 1 && showLesson(currentLessonIndex + 1);
        }

        document.addEventListener('DOMContentLoaded', loadLessons);
    </script>
    """
    return HTML_HEAD.format(
        title="Stock Market Game - Tutorial",
        content=content,
        extra_head=""
    )

def build_online_page():
    """Generate online play page HTML"""
    content = """
    <div class="container mx-auto px-4 py-8">
        <nav class="mb-8">
            <a href="/" class="text-blue-400 hover:text-blue-300 transition">
                <i class="fas fa-home"></i> Back to Home
            </a>
        </nav>

        <header class="text-center mb-12">
            <h1 class="text-4xl font-bold mb-4 text-green-400">
                <i class="fas fa-users"></i> Online Multiplayer
            </h1>
            <p class="text-xl text-gray-400">Compete against players from around the world</p>
        </header>

        <div class="max-w-2xl mx-auto mb-12">
            <div class="bg-gray-800 rounded-lg p-8">
                <h2 class="text-2xl font-semibold mb-6 text-green-400">Join a Trading Room</h2>
                <div class="mb-6">
                    <label class="block text-sm font-medium mb-2">Your Username</label>
                    <input type="text" id="username" placeholder="Enter your username" class="w-full bg-gray-700 text-white p-3 rounded-lg">
                </div>
                <div class="mb-6">
                    <label class="block text-sm font-medium mb-2">Room Name</label>
                    <select id="room-select" class="w-full bg-gray-700 text-white p-3 rounded-lg">
                        <option value="beginners">Beginners Room</option>
                        <option value="intermediate">Intermediate Room</option>
                        <option value="advanced">Advanced Room</option>
                    </select>
                </div>
                <button onclick="joinRoom()" class="w-full bg-green-600 hover:bg-green-700 px-6 py-4 rounded-lg text-lg font-semibold transition">
                    <i class="fas fa-sign-in-alt"></i> Join Room
                </button>
            </div>
        </div>
    </div>

    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script>
        const socket = io();

        function joinRoom() {
            const username = document.getElementById('username').value.trim();
            const room = document.getElementById('room-select').value;
            if (!username) {
                alert('Please enter a username');
                return;
            }
            const userId = 'user_' + Math.random().toString(36).substr(2, 9);
            socket.emit('join_game_room', { room: room, user_id: userId, username: username });
            alert('Joined room: ' + room);
        }
    </script>
    """
    return HTML_HEAD.format(
        title="Stock Market Game - Online Play",
        content=content,
        extra_head='<script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>'
    )

def build_ai_bot_page():
    """Generate AI bot page HTML"""
    content = """
    <div class="container mx-auto px-4 py-8">
        <nav class="mb-8">
            <a href="/" class="text-blue-400 hover:text-blue-300 transition">
                <i class="fas fa-home"></i> Back to Home
            </a>
        </nav>

        <header class="text-center mb-12">
            <h1 class="text-4xl font-bold mb-4 text-cyan-400">
                <i class="fas fa-robot"></i> AI Trading Assistant
            </h1>
            <p class="text-xl text-gray-400">Get expert advice and answers to your trading questions</p>
        </header>

        <div class="max-w-4xl mx-auto">
            <div class="bg-gray-800 rounded-lg p-8">
                <div class="text-center mb-8">
                    <div class="w-24 h-24 bg-cyan-600 rounded-full flex items-center justify-center mx-auto mb-4">
                        <i class="fas fa-brain text-4xl"></i>
                    </div>
                    <h2 class="text-2xl font-bold text-cyan-400 mb-2">MarketBot AI</h2>
                    <p class="text-gray-400">Your intelligent trading companion with 24/7 availability</p>
                </div>

                <div id="chat-window" class="bg-gray-900 rounded-lg p-6 h-96 overflow-y-auto mb-6">
                    <div class="text-center text-gray-500 py-8">
                        <i class="fas fa-comments text-3xl mb-4"></i>
                        <p>Start a conversation with MarketBot AI</p>
                    </div>
                </div>

                <div class="flex gap-4 mb-6">
                    <input type="text" id="user-input" placeholder="Ask me anything about stock trading..." class="flex-1 bg-gray-700 text-white p-4 rounded-lg">
                    <button onclick="sendMessage()" class="bg-cyan-600 hover:bg-cyan-700 px-8 py-4 rounded-lg transition">
                        <i class="fas fa-paper-plane text-xl"></i>
                    </button>
                </div>

                <div class="flex flex-wrap gap-2">
                    <button onclick="quickQuestion('What is diversification?')" class="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg text-sm">What is diversification?</button>
                    <button onclick="quickQuestion('When should I sell stocks?')" class="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg text-sm">When should I sell?</button>
                    <button onclick="quickQuestion('What is market volatility?')" class="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg text-sm">What is volatility?</button>
                </div>
            </div>
        </div>
    </div>

    <script>
        let isTyping = false;

        async function sendMessage() {
            const input = document.getElementById('user-input');
            const message = input.value.trim();
            if (!message || isTyping) return;

            addMessage('user', message);
            input.value = '';
            isTyping = true;

            try {
                const response = await fetch('/api/ai-chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ question: message })
                });
                const result = await response.json();
                addMessage('bot', result.response);
            } catch (error) {
                addMessage('bot', 'Sorry, I encountered an error. Please try again.');
            }
            isTyping = false;
        }

        function addMessage(sender, message) {
            const chatWindow = document.getElementById('chat-window');
            if (chatWindow.querySelector('.text-center')) {
                chatWindow.innerHTML = '';
            }
            const msgEl = document.createElement('div');
            msgEl.className = 'mb-4 flex ' + (sender === 'user' ? 'justify-end' : 'justify-start');
            const content = document.createElement('div');
            content.className = 'max-w-xs px-4 py-2 rounded-lg ' + (sender === 'user' ? 'bg-cyan-600 text-white' : 'bg-gray-700 text-gray-200');
            content.textContent = message;
            msgEl.appendChild(content);
            chatWindow.appendChild(msgEl);
            chatWindow.scrollTop = chatWindow.scrollHeight;
        }

        function quickQuestion(q) {
            document.getElementById('user-input').value = q;
            sendMessage();
        }

        document.addEventListener('DOMContentLoaded', function() {
            addMessage('bot', 'Hello! I\\'m MarketBot. How can I help you with stock trading today?');
        });
    </script>
    """
    return HTML_HEAD.format(
        title="Stock Market Game - AI Assistant",
        content=content,
        extra_head=""
    )

@app.route('/api/achievements/<user_id>')
def get_achievements(user_id):
    """Get user achievements"""
    game.get_game_state(user_id)  # Initialize if needed
    return jsonify({
        'achievements': game.user_achievements.get(user_id, []),
        'all_achievements': game.achievements
    })

@app.route('/download/app.py')
def download_app_py():
    """Download the current app.py source file"""
    return send_file(
        os.path.abspath(__file__),
        as_attachment=True,
        download_name='app.py',
        mimetype='text/x-python'
    )

@app.route('/api/level/<user_id>')
def get_level(user_id):
    """Get user level and experience"""
    game.get_game_state(user_id)  # Initialize if needed
    return jsonify(game.user_levels.get(user_id, {'level': 1, 'experience': 0, 'trades_count': 0, 'total_profit': 0}))

@app.route('/')
def index():
    return build_home_page()

@app.route('/game')
def play_game():
    return build_game_page()

@app.route('/tutorial')
def tutorial():
    return build_tutorial_page()

@app.route('/online')
def online():
    return build_online_page()

@app.route('/ai-bot')
def ai_bot():
    return build_ai_bot_page()

@app.route('/api/stocks')
def get_stocks():
    return jsonify(game.stocks)

@app.route('/api/portfolio/<user_id>')
def get_portfolio(user_id):
    game.get_game_state(user_id)  # Initialize if needed
    return jsonify(game.user_portfolios[user_id])

@app.route('/api/buy', methods=['POST'])
def buy_stock():
    data = request.json
    user_id = data.get('user_id', 'default')
    symbol = data.get('symbol')
    quantity = data.get('quantity')
    
    success, message = game.buy_stock(user_id, symbol, quantity)
    return jsonify({'success': success, 'message': message})

@app.route('/api/sell', methods=['POST'])
def sell_stock():
    data = request.json
    user_id = data.get('user_id', 'default')
    symbol = data.get('symbol')
    quantity = data.get('quantity')
    
    success, message = game.sell_stock(user_id, symbol, quantity)
    return jsonify({'success': success, 'message': message})

@app.route('/api/lessons')
def get_lessons():
    return jsonify(instructor.get_all_lessons())

@app.route('/api/ai-advice')
def get_ai_advice():
    advice = []
    advice_types = ['buy', 'sell', 'hold', 'watch']
    for symbol in game.stocks:
        advice.append({
            'symbol': symbol,
            'name': game.stocks[symbol]['name'],
            'price': game.stocks[symbol]['price'],
            'advice': random.choice(advice_types),
            'reason': random.choice([
                'Strong growth potential',
                'Undervalued',
                'Stable performance',
                'Wait for better signal',
                'Watch market trends',
                'Good entry point'
            ])
        })
    return jsonify(advice)

@app.route('/api/ai-chat', methods=['POST'])
def ai_chat():
    data = request.json
    question = data.get('question', '').lower()
    
    # Simple AI responses based on keywords
    if 'buy' in question or 'purchase' in question:
        response = "When buying stocks, consider the company's fundamentals, current market conditions, and your risk tolerance. Always do thorough research before investing."
    elif 'sell' in question or 'selling' in question:
        response = "Selling stocks can be strategic - consider taking profits when targets are met, or cutting losses if the investment isn't performing as expected."
    elif 'portfolio' in question:
        response = "A good portfolio is diversified across different sectors and risk levels. Rebalance periodically and avoid putting all your eggs in one basket."
    elif 'market' in question or 'trend' in question:
        response = f"The current market trend is {game.market_trend}. Stock prices fluctuate based on various factors including company performance and economic conditions."
    elif 'volatility' in question:
        response = "Volatility measures how much a stock's price fluctuates. Higher volatility means higher risk but potentially higher returns."
    elif 'diversify' in question or 'diversification' in question:
        response = "Diversification means spreading your investments across different stocks and sectors to reduce risk. Don't invest everything in one company."
    elif 'risk' in question:
        response = "Risk in stock trading includes market risk, company-specific risk, and liquidity risk. Higher potential returns usually come with higher risk."
    else:
        responses = [
            "I'm here to help with your stock trading questions. What would you like to know?",
            "Feel free to ask me about stock market basics, trading strategies, or portfolio management.",
            "I can provide guidance on buying, selling, market analysis, and risk management. What's on your mind?",
            "Stock trading involves both art and science. What specific aspect would you like to explore?"
        ]
        response = random.choice(responses)
    
    return jsonify({'response': response})

@app.route('/api/game-state/<user_id>')
def get_game_state_info(user_id):
    print(f"API call: get_game_state for user {user_id}")
    return jsonify(game.get_game_status(user_id))

@app.route('/api/reset-game/<user_id>', methods=['POST'])
def reset_game(user_id):
    if user_id in game.user_portfolios:
        del game.user_portfolios[user_id]
    if user_id in game.game_state:
        del game.game_state[user_id]
    return jsonify({'success': True, 'message': 'Game reset successfully'})

@app.route('/api/next-day/<user_id>', methods=['POST'])
def next_day(user_id):
    news_event, effect = game.advance_day(user_id)
    if news_event:
        return jsonify({
            'success': True,
            'news': news_event,
            'effect': effect,
            'status': game.get_game_status(user_id)
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Game has ended',
            'status': game.get_game_status(user_id)
        })

@app.route('/api/skip/<user_id>', methods=['POST'])
def skip_turn(user_id):
    success, message = game.skip_turn(user_id)
    news_event, effect = game.advance_day(user_id)
    return jsonify({
        'success': success,
        'message': message,
        'news': news_event,
        'status': game.get_game_status(user_id)
    })

@socketio.on('connect')
def handle_connect():
    emit('connected', {'data': 'Connected to stock market game'})

@socketio.on('join_game_room')
def handle_join_game_room(data):
    room = data.get('room', 'main')
    user_id = data.get('user_id', 'default')
    username = data.get('username', 'Player')
    join_room(room)

    if room not in game.rooms:
        game.rooms[room] = {}

    if user_id not in game.user_portfolios:
        game.user_portfolios[user_id] = {'cash': 10000.00, 'holdings': {}}

    game.rooms[room][user_id] = {
        'username': username,
        'portfolio': game.user_portfolios[user_id]
    }
    emit('room_state', {'room': room, 'players': game.rooms[room]}, room=room)

@socketio.on('share_portfolio')
def handle_share_portfolio(data):
    room = data.get('room', 'main')
    user_id = data.get('user_id', 'default')
    username = data.get('username', 'Player')
    portfolio = data.get('portfolio', {})

    if room not in game.rooms:
        game.rooms[room] = {}

    game.rooms[room][user_id] = {
        'username': username,
        'portfolio': portfolio
    }
    emit('room_state', {'room': room, 'players': game.rooms[room]}, room=room)

@socketio.on('leave_game_room')
def handle_leave_game_room(data):
    room = data.get('room', 'main')
    user_id = data.get('user_id', 'default')
    leave_room(room)

    if room in game.rooms and user_id in game.rooms[room]:
        del game.rooms[room][user_id]

    emit('room_state', {'room': room, 'players': game.rooms.get(room, {})}, room=room)

@socketio.on('chat_message')
def handle_chat_message(data):
    room = data.get('room', 'main')
    username = data.get('username', 'Anonymous')
    message = data.get('message', '')
    
    emit('chat_message', {
        'username': username,
        'message': message
    }, room=room)

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    socketio.run(app, debug=True, host='0.0.0.0', port=port)
