import os
import re
import ollama
from ddgs import DDGS
from pypdf import PdfReader

OLLAMA_HOST = "http://192.168.1.152"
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
        try:
            res = DDGS().text(history[-1]["content"][:200], region="ru-ru", max_results=3)
            if res:
                info = "\n".join(f"- {r['title']}: {r['body']}" for r in res)
                msgs.append({"role": "system", "content": f"Свежие данные из сети:\n{info}"})
        except Exception:
            pass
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
