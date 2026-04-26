const typeEffect = (text, elId) => {
    let i = 0;
    const el = document.getElementById(elId);
    el.innerHTML = "";
    let buffer = "";
    
    const timer = setInterval(() => {
        if (i < text.length) {
            buffer += text.charAt(i);
            // Convert markdown to HTML on the fly
            el.innerHTML = buffer
                .replace(/### (.*?)(\n|$)/g, '<h3 class="text-xl font-bold text-amber-400 mt-4 mb-2">$1</h3>')
                .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
                .replace(/- (.*?)(\n|$)/g, '<li class="ml-4 text-slate-300 list-disc">$1</li>')
                .replace(/\d\. (.*?)(\n|$)/g, '<li class="ml-4 text-slate-300 list-decimal">$1</li>')
                .replace(/<SCOUT_INSTRUCTIONS>[\s\S]*?<\/SCOUT_INSTRUCTIONS>/g, '') // إخفاء الـ tags
                .replace(/\n/g, '<br>');
            i++;
        } else {
            clearInterval(timer);
        }
    }, 5);
};

async function start() {
    const topic = document.getElementById('topic').value;
    if (!topic) return;

    toggleLoader(true, "Agents are architecting your roadmap...");

    try {
        const res = await fetch('/generate_roadmap', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic: topic })
        });
        const data = await res.json();

        toggleLoader(false);
        if (data.status === "success") {
            document.getElementById('roadmap-section').style.display = 'block';
            typeEffect(data.roadmap, 'roadmapContent');
            document.getElementById('quiz-btn').style.display = 'block';
        } else {
            alert("Error: " + data.message);
        }
    } catch (err) {
        alert("Server connection failed: " + err.message);
        toggleLoader(false);
    }
}

async function getQuiz() {
    const quizBtn = document.getElementById('quiz-btn');
    toggleLoader(true, "Loading your knowledge assessment...");
    quizBtn.disabled = true;

    try {
        const res = await fetch('/generate_quiz', { method: 'POST' });
        const d = await res.json();

        toggleLoader(false);
        quizBtn.disabled = false;

        if (d.status === "success") {
            renderQuiz(d.quiz);
        } else {
            alert("Quiz Error: " + d.message);
        }
    } catch (err) {
        toggleLoader(false);
        quizBtn.disabled = false;
        alert("Failed to load quiz: " + err.message);
    }
}

function renderQuiz(quizData) {
    const cont = document.getElementById('quizContent');
    cont.innerHTML = "";
    document.getElementById('quiz-section').style.display = 'block';

    if (!quizData.questions || quizData.questions.length === 0) {
        cont.innerHTML = '<p class="text-red-400 text-center">No questions were generated. Please try again.</p>';
        return;
    }

    quizData.questions.forEach((q, i) => {
        const correctAns = q.answer || q.correct_answer;
        const options = Array.isArray(q.options) ? q.options : Object.values(q.options);

        const questionHTML = `
            <div class="bg-[#0f172a] p-6 rounded-xl border-l-4 border-amber-500 shadow-inner">
                <p class="text-lg font-semibold mb-4 text-white">${i + 1}. ${q.question}</p>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-3" id="grid-${i}">
                    ${options.map((opt, idx) => {
                        const letter = String.fromCharCode(65 + idx);
                        const safeOpt = opt.replace(/'/g, "&#39;");
                        const safeAns = String(correctAns).replace(/'/g, "&#39;");
                        return `
                            <div class="opt bg-[#1e293b] p-4 rounded-lg border border-slate-700 cursor-pointer hover:border-blue-500 transition-all group"
                                 onclick="checkAnswer(this, '${letter}', '${safeAns}', ${i})">
                                <span class="text-blue-400 font-bold mr-2 group-hover:text-blue-300">${letter}.</span>
                                <span class="text-slate-300">${opt}</span>
                            </div>`;
                    }).join('')}
                </div>
                <div id="expl-${i}" class="hidden mt-4 p-4 bg-emerald-900/20 border border-emerald-500/30 rounded-lg">
                    <p class="text-emerald-400 font-bold mb-1">✓ Correct Answer: ${correctAns}</p>
                    <p class="text-sm text-slate-400">${q.explanation || ''}</p>
                </div>
            </div>`;
        cont.insertAdjacentHTML('beforeend', questionHTML);
    });
    window.scrollTo({ top: cont.offsetTop - 50, behavior: 'smooth' });
}

function checkAnswer(el, choice, correct, idx) {
    const grid = document.getElementById(`grid-${idx}`);
    if (grid.classList.contains('answered')) return;
    grid.classList.add('answered');

    const choiceLetter = choice.trim().charAt(0).toUpperCase();
    const correctLetter = String(correct).trim().charAt(0).toUpperCase();
    const isCorrect = choiceLetter === correctLetter;

    el.classList.add(isCorrect ? 'bg-emerald-600' : 'bg-rose-600');
    el.classList.add('text-white', 'border-transparent');

    document.getElementById(`expl-${idx}`).classList.remove('hidden');
}

function toggleLoader(show, msg = "") {
    document.getElementById('loader-container').style.display = show ? 'block' : 'none';
    document.getElementById('status-msg').innerText = msg;
}