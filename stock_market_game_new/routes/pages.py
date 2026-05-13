from flask import Blueprint, render_template

pages = Blueprint('pages', __name__)

@pages.route('/')
def index():
    return render_template('home.html')

@pages.route('/game')
def play_game():
    return render_template('game.html')

@pages.route('/tutorial')
def tutorial():
    return render_template('tutorial.html')

@pages.route('/online')
def online():
    return render_template('online.html')

@pages.route('/ai-bot')
def ai_bot():
    return render_template('ai_bot.html')