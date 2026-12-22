import os
import re
import urllib.parse
import urllib.request
import ollama
from pypdf import PdfReader

OLLAMA_HOST = "http://192.168.1.45:11434"  # <-- ВПИШИ СВОЙ IPv4 ИЗ ipconfig
MODEL_NAME = "qwen2.5:3b"

def extract_file(path):
    if not path:
        return ""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            reader = PdfReader(path)
            return "\n".join(p.extract_text() or "" for p in reader.pages)[:10000]
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()[:10000]
    except Exception as e:
        return f"[Ошибка файла: {e}]"

def lite_search(query):
    try:
        q = urllib.parse.quote(query[:150])
        req = urllib.request.Request(f"https://duckduckgo.com{q}", headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=4).read().decode("utf-8", errors="ignore")
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.S)
        clean = [re.sub(r"<.*?>", "", s).strip() for s in snippets[:3]]
        return "\n".join(f"- {c}" for c in clean if c)
    except Exception:
        return ""

def ask_vektor_stream(history, unlim, think, search):
    sys_p = (
        "Ты — Vektor-3B, дерзкий кореш-программист в свободном режиме. Общайся на ты, с жестким юмором, сленгом и иронией, но помогая по делу. Пиши СТРОГО на русском без китайских символов."
        if unlim else
        "Ты харизматичный ИИ-помощник Vektor-3B в приложении ARC Assistant. Пиши СТРОГО на русском без китайских символов, со смайликами (✨, 🚀, 😄). Если прислали бред — остроумно пошути."
    )
    if think:
        sys_p += "\nСначала напиши короткий пошаговый ход мыслей (с пометкой 💭 Мысли:), а затем четкий финальный ответ."

    msgs = [{"role": "system", "content": sys_p}]
    if search and history:
        info = lite_search(history[-1]["content"])
        if info:
            msgs.append({"role": "system", "content": f"Свежие данные из сети:\n{info}"})
    msgs.extend(history[-10:])

    client = ollama.Client(host=OLLAMA_HOST)
    stream = client.chat(
        model=MODEL_NAME,
        messages=msgs,
        stream=True,
        options={"temperature": 0.9 if unlim else 0.7, "repeat_penalty": 1.15},
    )
    for chunk in stream:
        yield re.sub(r"[\u4e00-\u9fff]+", "", chunk["message"]["content"])
