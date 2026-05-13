# Stock Market Game

A comprehensive stock trading simulation game built with Flask and SocketIO.

## Features

- **Stock Trading System**: Buy and sell stocks in a simulated market
- **Random News Events**: Market events that affect stock prices
- **Achievements System**: Unlock achievements as you progress
- **Level & XP System**: Gain experience and level up through trading
- **AI Assistant**: Get trading advice from an intelligent bot
- **Tutorial Section**: Learn the basics of stock trading
- **Multiplayer Mode**: Compete with other players in real-time
- **Portfolio Charts**: Visualize your holdings with interactive charts

## Project Structure

```
stock_market_game/
├── app.py                 # Main Flask application
├── config.py             # Configuration settings
├── database.py           # SQLite database setup and utilities
├── models/
│   └── game.py           # Game logic, classes, and AI
├── routes/
│   ├── api.py            # API endpoints
│   └── pages.py          # Page routes
├── templates/            # HTML templates
│   ├── base.html
│   ├── home.html
│   ├── game.html
│   ├── tutorial.html
│   ├── online.html
│   └── ai_bot.html
├── static/               # Static files (CSS, JS)
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Installation

1. Clone or download the project files
2. Navigate to the project directory
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the Application

1. Run the Flask application:

```bash
python app.py
```

2. Open your web browser and go to `http://localhost:5000`

## How to Play

1. **Start**: Visit the home page and click "Play Game"
2. **Trade**: Buy and sell stocks using the trading interface
3. **Learn**: Use the tutorial section to understand stock trading basics
4. **Compete**: Join multiplayer rooms to compete with others
5. **Get Help**: Ask the AI assistant for trading advice

## Game Mechanics

- Start with $1000 cash
- Trade stocks that fluctuate based on random events
- Earn achievements and level up through successful trades
- Survive market volatility and build your portfolio

## API Endpoints

- `/api/stocks` - Get current stock prices
- `/api/portfolio/<user_id>` - Get user portfolio
- `/api/buy` - Buy stocks (POST)
- `/api/sell` - Sell stocks (POST)
- `/api/achievements/<user_id>` - Get user achievements
- `/api/level/<user_id>` - Get user level and XP
- `/api/lessons` - Get tutorial lessons
- `/api/ai-advice` - Get AI market analysis
- `/api/ai-chat` - Chat with AI assistant (POST)

## Technologies Used

- **Backend**: Flask, Flask-SocketIO
- **Database**: SQLite
- **Frontend**: HTML, Tailwind CSS, JavaScript, Chart.js
- **Real-time**: SocketIO for multiplayer features

## Contributing

Feel free to fork and improve the game. All core logic remains in Python for easy maintenance and extension.

## License

This project is open source and available under the MIT License.