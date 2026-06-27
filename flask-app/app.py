import os
import datetime
from flask import Flask, request, jsonify
from pymongo import MongoClient

app = Flask(__name__)

# MongoDB connection string
MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:password123@mongodb-service:27017/flask_db?authSource=admin")

try:
    client = MongoClient(MONGO_URI)
    db = client.flask_db
    collection = db.data
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")

@app.route("/")
def index():
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"Welcome to the Flask app! The current time is: {current_time}"

@app.route("/data", methods=["GET", "POST"])
def handle_data():
    if request.method == "POST":
        data = request.json
        if data:
            collection.insert_one(data)
            return jsonify({"status": "Data inserted"}), 201
        return jsonify({"error": "No data provided"}), 400
    else:
        results = list(collection.find({}, {"_id": 0}))
        return jsonify(results), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
