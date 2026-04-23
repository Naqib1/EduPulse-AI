from flask import Flask, render_template, request, jsonify
from EduPulse import EduPulse_agent
from langchain_core.messages import HumanMessage
import json, os, time

app = Flask(__name__)

@app.route('/')
def index(): return render_template('index.html')

@app.route('/generate_roadmap', methods=['POST'])
def roadmap():
    topic = request.json.get('topic')
    # مسح الملف القديم لضمان عدم قراءة داتا قديمة
    if os.path.exists("quiz.json"): os.remove("quiz.json")
    
    initial_input = {"messages": [HumanMessage(content=topic)], "roadmap_data": "", "resources_data": ""}
    try:
        EduPulse_agent.invoke(initial_input)
        with open("roadmap.json", "r", encoding="utf-8") as f:
            return jsonify({"status": "success", "roadmap": f.read()})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/generate_quiz', methods=['POST'])
def quiz():
    quiz_path = "quiz.json"
    # استنى لحد ما الملف يجهز ويكون فيه داتا حقيقية (مش مجرد القوس الأول)
    for _ in range(15): # مهلة 15 ثانية
        if os.path.exists(quiz_path) and os.path.getsize(quiz_path) > 100: # حجم منطقي لـ 10 أسئلة
            try:
                with open(quiz_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "questions" in data and len(data["questions"]) > 0:
                        return jsonify({"status": "success", "quiz": data})
            except:
                time.sleep(1)
        time.sleep(1)
    return jsonify({"status": "error", "message": "Quiz is taking too long to generate. Please try again in a moment."}), 500

if __name__ == '__main__': app.run(host='0.0.0.0', port=7860, debug=True)