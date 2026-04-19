import os
from flask import Flask, request, jsonify, render_template_string
import re
from collections import Counter

app = Flask(__name__)

HTML_PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8" />
    <title>Анализ диалога</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 700px; margin: 40px auto; padding: 0 20px; }
        h1 { color: #333; }
        form { margin-bottom: 20px; }
        input[type="file"] { display: block; margin-top: 10px; }
        button { margin-top: 10px; padding: 8px 16px; font-size: 16px; }
        #results { margin-top: 30px; background: #f9f9f9; padding: 15px; border-radius: 6px; }
        .section { margin-bottom: 20px; }
        .section h2 { margin-bottom: 8px; color: #555; }
        ul { padding-left: 20px; }
    </style>
</head>
<body>
    <h1>Анализ диалога</h1>
    <form id="uploadForm">
        <label for="dialogFile">Загрузите ваш диалог для анализа (txt-файл):</label>
        <input type="file" id="dialogFile" name="dialogFile" accept=".txt" required />
        <button type="submit">Анализировать</button>
    </form>
    <div id="results" style="display:none;">
        <div class="section">
            <h2>Участники разговора:</h2>
            <ul id="participantsList"></ul>
        </div>
        <div class="section">
            <h2>Основные инсайты:</h2>
            <ul id="insightsList"></ul>
        </div>
        <div class="section">
            <h2>Итог обсуждения:</h2>
            <p id="summaryText"></p>
        </div>
    </div>
<script>
document.getElementById('uploadForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    const fileInput = document.getElementById('dialogFile');
    if (!fileInput.files.length) return alert('Пожалуйста, выберите файл.');

    const formData = new FormData();
    formData.append('dialogFile', fileInput.files[0]);

    const res = await fetch('/', {
        method: 'POST',
        body: formData
    });

    if (!res.ok) {
        alert('Ошибка при загрузке файла.');
        return;
    }

    const data = await res.json();

    const participantsList = document.getElementById('participantsList');
    participantsList.innerHTML = '';
    data.participants.forEach(p => {
        const li = document.createElement('li');
        li.textContent = p;
        participantsList.appendChild(li);
    });

    const insightsList = document.getElementById('insightsList');
    insightsList.innerHTML = '';
    data.insights.forEach(i => {
        const li = document.createElement('li');
        li.textContent = i;
        insightsList.appendChild(li);
    });

    document.getElementById('summaryText').textContent = data.summary;

    document.getElementById('results').style.display = 'block';
});
</script>
</body>
</html>
"""

def parse_dialog(text):
    # Примерный формат: "Имя: сообщение"
    # Определяем участников по именам перед двоеточием в начале строки
    participants = set()
    lines = text.splitlines()
    dialog_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        m = re.match(r'^([А-ЯЁA-Z][а-яёa-zA-Z0-9_-]{1,20}):\s*(.*)', line)
        if m:
            participants.add(m.group(1))
            dialog_lines.append(m.group(2))
        else:
            dialog_lines.append(line)  # если не по формату, просто добавим

    return list(participants), dialog_lines

def extract_insights(dialog_lines):
    # Объединяем все сообщения в один текст
    full_text = ' '.join(dialog_lines).lower()

    # Частотный анализ слов (без стоп-слов)
    stop_words = {
        'и', 'в', 'во', 'не', 'что', 'он', 'на', 'я', 'с', 'со', 'как', 'а', 'то',
        'все', 'она', 'так', 'его', 'но', 'да', 'ты', 'к', 'у', 'же', 'вы', 'за',
        'бы', 'по', 'только', 'ее', 'мне', 'было', 'вот', 'от', 'меня', 'еще',
        'нет', 'о', 'из', 'ему', 'теперь', 'когда', 'даже', 'ну', 'вдруг', 'ли',
        'если', 'уже', 'или', 'ни', 'быть', 'был', 'него', 'до', 'вас', 'нибудь',
        'опять', 'уж', 'вам', 'ведь', 'там', 'потом', 'себя', 'ничего', 'ей',
        'может', 'они', 'тут', 'где', 'есть', 'надо', 'ней', 'для', 'мы', 'тебя',
        'их', 'чем', 'была', 'сам', 'чтоб', 'без', 'будто', 'чего', 'раз', 'тоже',
        'себе', 'под', 'будет', 'ж', 'тогда', 'кто', 'этот', 'того', 'потому',
        'этого', 'какой', 'совсем', 'ним', 'здесь', 'этом', 'один', 'почти',
        'мой', 'тем', 'чтобы', 'нее', 'сейчас', 'были', 'куда', 'зачем', 'всех',
        'никогда', 'можно', 'при', 'наконец', 'два', 'об', 'другой', 'хоть',
        'после', 'над', 'больше', 'тот', 'через', 'эти', 'нас', 'про', 'всего',
        'них', 'какая', 'много', 'разве', 'три', 'эту', 'моя', 'впрочем', 'хорошо',
        'свою', 'этой', 'перед', 'иногда', 'лучше', 'чуть', 'том', 'нельзя',
        'такой', 'им', 'более', 'всегда', 'конечно', 'всю', 'между'
    }

    words = re.findall(r'\b[а-яёa-z]{3,}\b', full_text)
    filtered_words = [w for w in words if w not in stop_words]
    counter = Counter(filtered_words)
    most_common = counter.most_common(5)

    insights = []
    if most_common:
        insights.append("Часто обсуждаемые темы/слова:")
        for word, count in most_common:
            insights.append(f"  - '{word}' встречается {count} раз")

    # Поиск повторяющихся фраз (2-3 слова)
    phrases = []
    for line in dialog_lines:
        phrases.extend(re.findall(r'\b\w+\b(?: \b\w+\b){1,2}', line.lower()))
    phrase_counter = Counter(phrases)
    common_phrases = [p for p, c in phrase_counter.items() if c > 1]
    if common_phrases:
        insights.append("Повторяющиеся фразы:")
        for phrase in common_phrases[:5]:
            insights.append(f"  - '{phrase}'")

    if not insights:
        insights.append("Ключевые темы не выявлены.")

    return insights

def summarize(dialog_lines):
    # Простейший итог: сколько сообщений, сколько участников, упомянуты ли важные слова
    total_messages = len(dialog_lines)
    text = ' '.join(dialog_lines).lower()

    summary = f"Диалог содержит {total_messages} сообщений."

    # Проверим наличие слов "проблема", "решение", "согласен", "спасибо"
    keywords = {
        "проблема": "Обсуждалась проблема.",
        "решение": "Были предложены решения.",
        "согласен": "Участники приходили к согласию.",
        "спасибо": "В диалоге присутствуют благодарности."
    }
    found = [v for k, v in keywords.items() if k in text]
    if found:
        summary += " " + " ".join(found)

    return summary

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template_string(HTML_PAGE)

    # POST - обработка загруженного файла
    if "dialogFile" not in request.files:
        return jsonify({"error": "Файл не загружен"}), 400

    file = request.files["dialogFile"]
    if file.filename == "":
        return jsonify({"error": "Имя файла пустое"}), 400

    try:
        content = file.read().decode("utf-8")
    except Exception:
        return jsonify({"error": "Не удалось прочитать файл как UTF-8"}), 400

    participants, dialog_lines = parse_dialog(content)
    insights = extract_insights(dialog_lines)
    summary = summarize(dialog_lines)

    return jsonify({
        "participants": participants,
        "insights": insights,
        "summary": summary
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)