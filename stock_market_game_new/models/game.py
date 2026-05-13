import random
import json
from database import get_db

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

    def get_user_data(self, user_id):
        with get_db() as conn:
            user = conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)).fetchone()
            if not user:
                conn.execute('INSERT INTO users (user_id) VALUES (?)', (user_id,))
                conn.commit()
                user = conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)).fetchone()
            portfolio = conn.execute('SELECT symbol, quantity FROM portfolios WHERE user_id = ?', (user_id,)).fetchall()
            achievements = conn.execute('SELECT achievement_id FROM achievements WHERE user_id = ?', (user_id,)).fetchall()
            return {
                'user': dict(user),
                'portfolio': {row['symbol']: row['quantity'] for row in portfolio},
                'achievements': [row['achievement_id'] for row in achievements]
            }

    def save_user_data(self, user_id, data):
        with get_db() as conn:
            conn.execute('UPDATE users SET cash = ?, level = ?, experience = ?, trades_count = ?, total_profit = ?, current_day = ?, game_status = ? WHERE user_id = ?',
                         (data['cash'], data['level'], data['experience'], data['trades_count'], data['total_profit'], data['current_day'], data['game_status'], user_id))
            conn.execute('DELETE FROM portfolios WHERE user_id = ?', (user_id,))
            for symbol, qty in data['holdings'].items():
                if qty > 0:
                    conn.execute('INSERT INTO portfolios (user_id, symbol, quantity) VALUES (?, ?, ?)', (user_id, symbol, qty))
            conn.execute('DELETE FROM achievements WHERE user_id = ?', (user_id,))
            for ach in data['achievements']:
                conn.execute('INSERT INTO achievements (user_id, achievement_id) VALUES (?, ?)', (user_id, ach))
            conn.commit()

    def get_next_news_event(self):
        return random.choice(self.news_events)

    def update_prices_with_news(self, news_event, effect):
        for symbol in self.stocks:
            change = random.randint(-5, 5) + effect
            self.stocks[symbol]['price'] += change
            if self.stocks[symbol]['price'] < 10:
                self.stocks[symbol]['price'] = 10

    def buy_stock(self, user_id, stock_symbol, quantity):
        data = self.get_user_data(user_id)
        stock = self.stocks.get(stock_symbol)
        if not stock:
            return False, "Stock not found"

        cost = quantity * stock['price']
        if data['user']['cash'] < cost:
            return False, "Insufficient funds"

        data['user']['cash'] -= cost
        data['portfolio'][stock_symbol] = data['portfolio'].get(stock_symbol, 0) + quantity
        self.check_achievements(data, 'buy')
        self.update_experience(data, 'buy', -cost)
        self.advance_day(user_id)  # Advance day after successful trade
        self.save_user_data(user_id, {
            'cash': data['user']['cash'],
            'level': data['user']['level'],
            'experience': data['user']['experience'],
            'trades_count': data['user']['trades_count'],
            'total_profit': data['user']['total_profit'],
            'current_day': data['user']['current_day'],
            'game_status': data['user']['game_status'],
            'holdings': data['portfolio'],
            'achievements': data['achievements']
        })
        return True, f"Bought {quantity} {stock_symbol} shares"

    def sell_stock(self, user_id, stock_symbol, quantity):
        data = self.get_user_data(user_id)
        stock = self.stocks.get(stock_symbol)
        if not stock:
            return False, "Stock not found"

        if data['portfolio'].get(stock_symbol, 0) < quantity:
            return False, "Insufficient shares"

        proceeds = quantity * stock['price']
        data['user']['cash'] += proceeds
        data['portfolio'][stock_symbol] -= quantity
        self.check_achievements(data, 'sell')
        self.update_experience(data, 'sell', proceeds)
        self.advance_day(user_id)  # Advance day after successful trade
        self.save_user_data(user_id, {
            'cash': data['user']['cash'],
            'level': data['user']['level'],
            'experience': data['user']['experience'],
            'trades_count': data['user']['trades_count'],
            'total_profit': data['user']['total_profit'],
            'current_day': data['user']['current_day'],
            'game_status': data['user']['game_status'],
            'holdings': data['portfolio'],
            'achievements': data['achievements']
        })
        return True, f"Sold {quantity} {stock_symbol} shares"

    def check_achievements(self, data, action_type=None):
        new_achievements = []
        portfolio = data['portfolio']
        level_data = data['user']

        # First Trade
        if 'first_trade' not in data['achievements'] and level_data['trades_count'] >= 1:
            data['achievements'].append('first_trade')
            new_achievements.append(self.achievements['first_trade'])

        # Profit achievements
        current_value = level_data['cash']
        for symbol in portfolio:
            if symbol in self.stocks:
                current_value += portfolio[symbol] * self.stocks[symbol]['price']

        profit = current_value - 1000  # Starting cash

        if profit >= 100 and 'profit_100' not in data['achievements']:
            data['achievements'].append('profit_100')
            new_achievements.append(self.achievements['profit_100'])

        if profit >= 500 and 'profit_500' not in data['achievements']:
            data['achievements'].append('profit_500')
            new_achievements.append(self.achievements['profit_500'])

        # Diversified portfolio
        owned_stocks = sum(1 for h in portfolio.values() if h > 0)
        if owned_stocks >= 3 and 'diversified' not in data['achievements']:
            data['achievements'].append('diversified')
            new_achievements.append(self.achievements['diversified'])

        # Active trader
        if level_data['trades_count'] >= 10 and 'trader_10' not in data['achievements']:
            data['achievements'].append('trader_10')
            new_achievements.append(self.achievements['trader_10'])

        # Millionaire
        if current_value >= 2000 and 'millionaire' not in data['achievements']:
            data['achievements'].append('millionaire')
            new_achievements.append(self.achievements['millionaire'])

        return new_achievements

    def update_experience(self, data, action_type, profit=0):
        level_data = data['user']

        if action_type in ['buy', 'sell']:
            level_data['trades_count'] += 1
            level_data['experience'] += 10
            if profit > 0:
                level_data['experience'] += int(profit / 10)
                level_data['total_profit'] += profit

        new_level = 1 + (level_data['experience'] // 100)
        if new_level > level_data['level']:
            level_data['level'] = new_level
            return True, new_level

        return False, level_data['level']

    def get_portfolio_value(self, user_id):
        data = self.get_user_data(user_id)
        total = data['user']['cash']
        for symbol in data['portfolio']:
            if symbol in self.stocks:
                total += data['portfolio'][symbol] * self.stocks[symbol]['price']
        return round(total, 2)

    def advance_day(self, user_id):
        data = self.get_user_data(user_id)
        total_days = 7

        if data['user']['current_day'] < total_days:
            data['user']['current_day'] += 1
            # Get news and update prices
            news_event, effect = self.get_next_news_event()
            self.update_prices_with_news(news_event, effect)
            self.save_user_data(user_id, {
                'cash': data['user']['cash'],
                'level': data['user']['level'],
                'experience': data['user']['experience'],
                'trades_count': data['user']['trades_count'],
                'total_profit': data['user']['total_profit'],
                'current_day': data['user']['current_day'],
                'game_status': data['user']['game_status'],
                'holdings': data['portfolio'],
                'achievements': data['achievements']
            })
            return news_event, effect

        # Check if game should end
        portfolio_value = self.get_portfolio_value(user_id)
        if portfolio_value > 1000:  # Starting cash
            data['user']['game_status'] = 'won'
        else:
            data['user']['game_status'] = 'lost'

        self.save_user_data(user_id, {
            'cash': data['user']['cash'],
            'level': data['user']['level'],
            'experience': data['user']['experience'],
            'trades_count': data['user']['trades_count'],
            'total_profit': data['user']['total_profit'],
            'current_day': data['user']['current_day'],
            'game_status': data['user']['game_status'],
            'holdings': data['portfolio'],
            'achievements': data['achievements']
        })

        return None, None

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
        self.responses = {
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

    def get_market_analysis(self, game_instance):
        analysis = []
        for symbol, data in game_instance.stocks.items():
            if data['price'] > 150:
                risk_level = 'high'
                advice = 'sell'
            elif data['price'] < 50:
                risk_level = 'low'
                advice = 'buy'
            else:
                risk_level = 'medium'
                advice = 'hold'

            analysis.append({
                'symbol': symbol,
                'name': data['name'],
                'price': round(data['price'], 2),
                'risk_level': risk_level,
                'advice': advice,
                'reason': random.choice(self.responses.get(advice, []))
            })
        return analysis

    def chat_response(self, question):
        question = question.lower()
        if 'buy' in question or 'purchase' in question:
            return "When buying stocks, consider the company's fundamentals, current market conditions, and your risk tolerance. Always do thorough research before investing."
        elif 'sell' in question or 'selling' in question:
            return "Selling stocks can be strategic - consider taking profits when targets are met, or cutting losses if the investment isn't performing as expected."
        elif 'portfolio' in question:
            return "A good portfolio is diversified across different sectors and risk levels. Rebalance periodically and avoid putting all your eggs in one basket."
        elif 'market' in question or 'trend' in question:
            return "Market trends can be influenced by economic indicators, news events, and investor sentiment. Stay informed and adapt your strategy accordingly."
        elif 'volatility' in question:
            return "Volatility measures how much a stock's price fluctuates. Higher volatility means higher risk but potentially higher returns."
        elif 'diversify' in question or 'diversification' in question:
            return "Diversification means spreading your investments across different stocks and sectors to reduce risk. Don't invest everything in one company."
        elif 'risk' in question:
            return "Risk in stock trading includes market risk, company-specific risk, and liquidity risk. Higher potential returns usually come with higher risk."
        else:
            return "I'm here to help with your stock trading questions. What would you like to know?"