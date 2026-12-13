"""Local entry point:  python run.py  (http://127.0.0.1:8000)

Port 8000 is used because on macOS port 5000 is taken by the AirPlay service.
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="127.0.0.1", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
