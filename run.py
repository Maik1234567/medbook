"""Точка входу для локального запуску:  python run.py  (http://127.0.0.1:8000)

Порт 8000 обрано тому, що на macOS порт 5000 зайнятий службою AirPlay.
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="127.0.0.1", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
