from flask import Flask, render_template, request, jsonify
from EduPulse import EduPulse_agent
from langchain_core.messages import HumanMessage
import json, os

app = Flask(__name__)

@app.route('/')
def index(): return render_template('index.html')

@app.route('/generate_roadmap', methods=['POST'])
def roadmap():
    data = request.json
    topic = data.get('topic', '').strip()
    if not topic:
        return jsonify({"status": "error", "message": "Topic is required"}), 400

    if os.path.exists("/tmp/quiz.json"): os.remove("quiz.json")
    if os.path.exists("/tmp/roadmap.json"): os.remove("roadmap.json")

    initial_input = {
        "messages": [HumanMessage(content=topic)],
        "roadmap_data": "",
        "resources_data": ""
    }
    try:
        EduPulse_agent.invoke(initial_input)
        if not os.path.exists("/tmp/roadmap.json"):
            return jsonify({"status": "error", "message": "Roadmap file was not generated"}), 500
        with open("roadmap.json", "r", encoding="utf-8") as f:
            return jsonify({"status": "success", "roadmap": f.read()})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/generate_quiz', methods=['POST'])
def quiz():
    quiz_path = "/tmp/quiz.json"
    if not os.path.exists(quiz_path):
        return jsonify({"status": "error", "message": "Quiz not generated yet."}), 404
    try:
        with open(quiz_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "questions" in data and len(data["questions"]) > 0:
            return jsonify({"status": "success", "quiz": data})
        else:
            return jsonify({"status": "error", "message": "Quiz generation failed."}), 500
    except json.JSONDecodeError:
        return jsonify({"status": "error", "message": "Quiz file corrupted."}), 500


if __name__ == '__main__': app.run(host='0.0.0.0', port=7860, debug=True)