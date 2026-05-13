from flask import Flask, send_file
from flask_socketio import SocketIO
from config import Config
from database import init_db
from routes.api import api
from routes.pages import pages
import os

app = Flask(__name__)
app.config.from_object(Config)
socketio = SocketIO(app, cors_allowed_origins=Config.CORS_ALLOWED_ORIGINS)

app.register_blueprint(api, url_prefix='/api')
app.register_blueprint(pages)

@app.route('/download/app.py')
def download_app_py():
    """Download the current app.py source file"""
    return send_file(
        os.path.abspath(__file__),
        as_attachment=True,
        download_name='app.py',
        mimetype='text/x-python'
    )

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('join_game_room')
def handle_join_game_room(data):
    room = data.get('room', 'main')
    user_id = data.get('user_id', 'default')
    username = data.get('username', 'Player')
    from flask_socketio import join_room
    join_room(room)
    socketio.emit('room_state', {'room': room, 'message': f'{username} joined {room}'}, room=room)

@socketio.on('chat_message')
def handle_chat_message(data):
    room = data.get('room', 'main')
    username = data.get('username', 'Anonymous')
    message = data.get('message', '')
    socketio.emit('chat_message', {
        'username': username,
        'message': message
    }, room=room)

if __name__ == '__main__':
    init_db()
    port = int(os.getenv('PORT', 5000))
    socketio.run(app, debug=True, host='0.0.0.0', port=port)