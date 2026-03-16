from flask import Flask, Blueprint, jsonify, request

app = Flask(__name__)

# Simple route
@app.route('/api/users', methods=['GET'])
def get_users():
    return jsonify({'users': []})

# Route with parameters
@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    return jsonify({'user_id': user_id})

# POST route
@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.json
    return jsonify({'created': data}), 201

# Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

@api_bp.route('/products', methods=['GET'])
def get_products():
    return jsonify({'products': []})

