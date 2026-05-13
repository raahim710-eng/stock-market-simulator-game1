from flask import Blueprint, request, jsonify
from models.game import StockMarketGame, TutorialInstructor, AIAssistant

api = Blueprint('api', __name__)

game = StockMarketGame()
instructor = TutorialInstructor()
ai_assistant = AIAssistant()

@api.route('/stocks')
def get_stocks():
    return jsonify(game.stocks)

@api.route('/portfolio/<user_id>')
def get_portfolio(user_id):
    data = game.get_user_data(user_id)
    return jsonify({
        'cash': data['user']['cash'],
        'holdings': data['portfolio']
    })

@api.route('/buy', methods=['POST'])
def buy_stock():
    data = request.json
    user_id = data.get('user_id', 'default')
    symbol = data.get('symbol')
    quantity = data.get('quantity')

    success, message = game.buy_stock(user_id, symbol, quantity)
    return jsonify({'success': success, 'message': message})

@api.route('/sell', methods=['POST'])
def sell_stock():
    data = request.json
    user_id = data.get('user_id', 'default')
    symbol = data.get('symbol')
    quantity = data.get('quantity')

    success, message = game.sell_stock(user_id, symbol, quantity)
    return jsonify({'success': success, 'message': message})

@api.route('/achievements/<user_id>')
def get_achievements(user_id):
    data = game.get_user_data(user_id)
    return jsonify({
        'achievements': data['achievements'],
        'all_achievements': game.achievements
    })

@api.route('/level/<user_id>')
def get_level(user_id):
    data = game.get_user_data(user_id)
    return jsonify({
        'level': data['user']['level'],
        'experience': data['user']['experience'],
        'trades_count': data['user']['trades_count'],
        'total_profit': data['user']['total_profit']
    })

@api.route('/lessons')
def get_lessons():
    return jsonify(instructor.get_all_lessons())

@api.route('/ai-advice')
def get_ai_advice():
    advice = ai_assistant.get_market_analysis(game)
    return jsonify(advice)

@api.route('/ai-chat', methods=['POST'])
def ai_chat():
    data = request.json
    question = data.get('question', '')
    response = ai_assistant.chat_response(question)
    return jsonify({'response': response})

@api.route('/game-state/<user_id>')
def get_game_state_info(user_id):
    data = game.get_user_data(user_id)
    portfolio_value = game.get_portfolio_value(user_id)
    return jsonify({
        'current_day': data['user']['current_day'],
        'total_days': 7,
        'portfolio_value': portfolio_value,
        'start_cash': 1000.0,
        'game_status': data['user']['game_status'],
        'portfolio': {
            'cash': data['user']['cash'],
            'holdings': data['portfolio']
        },
        'stocks': {s: game.stocks[s]['price'] for s in game.stocks}
    })

@api.route('/next-day/<user_id>', methods=['POST'])
def next_day(user_id):
    news_event, effect = game.advance_day(user_id)
    if news_event:
        return jsonify({
            'success': True,
            'news': news_event,
            'effect': effect,
            'status': get_game_state_info(user_id).get_json()
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Game has ended',
            'status': get_game_state_info(user_id).get_json()
        })

@api.route('/skip/<user_id>', methods=['POST'])
def skip_turn(user_id):
    news_event, effect = game.advance_day(user_id)
    return jsonify({
        'success': True,
        'message': 'Turn skipped',
        'news': news_event,
        'status': get_game_state_info(user_id).get_json()
    })