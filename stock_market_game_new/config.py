import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'stock_market_game_secret')
    DATABASE_URI = 'sqlite:///stock_market_game.db'
    CORS_ALLOWED_ORIGINS = "*"