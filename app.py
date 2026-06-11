#!/usr/bin/env python3
"""网球排名 Web 服务：提供 API 和前端页面。"""

from __future__ import annotations

import os
import socket
import traceback
import threading
import webbrowser
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from chat_service import ask_tennis_question
from fetch_rankings import (
    RANKING_LABELS,
    fetch_all_rankings,
    load_rankings_from_csv,
    save_to_csv,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error

    traceback.print_exc()
    return jsonify({"error": "服务器内部错误，请查看 Vercel 日志定位原因"}), 500


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/rankings")
def rankings_api():
    ranking_type = request.args.get("type", "men")
    if ranking_type not in ("men", "women"):
        return jsonify({"error": "type 参数只能是 men 或 women"}), 400

    try:
        limit = int(request.args.get("limit", 50))
    except ValueError:
        return jsonify({"error": "limit 必须是数字"}), 400

    limit = max(1, min(limit, 100))
    refresh = request.args.get("refresh", "false").lower() == "true"
    source = "cache"
    data: list[dict[str, str | int]] = []

    if refresh:
        try:
            data = fetch_all_rankings(ranking_type, max_players=limit)
            if data:
                _try_save_cache(data, ranking_type)
                source = "live"
        except Exception:
            data = []

    if not data:
        data = load_rankings_from_csv(ranking_type)[:limit]
        if data and not refresh:
            source = "cache"

    if not data and not refresh:
        try:
            data = fetch_all_rankings(ranking_type, max_players=limit)
            if data:
                _try_save_cache(data, ranking_type)
                source = "live"
        except Exception:
            data = []

    if not data:
        return jsonify({"error": "未能获取排名数据，请稍后重试"}), 502

    return jsonify(
        {
            "type": ranking_type,
            "label": RANKING_LABELS[ranking_type],
            "updated_at": date.today().isoformat(),
            "source": source,
            "rankings": data,
        }
    )


@app.post("/api/chat")
def chat_api():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()

    if not question:
        return jsonify({"error": "请输入问题"}), 400

    try:
        answer = ask_tennis_question(question)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 502
    except Exception:
        return jsonify({"error": "问答服务暂时不可用，请稍后重试"}), 500

    return jsonify({"answer": answer})


def _cache_path(ranking_type: str):
    from fetch_rankings import default_output_path

    return default_output_path(ranking_type)


def _try_save_cache(data: list[dict[str, str | int]], ranking_type: str) -> None:
    try:
        save_to_csv(data, _cache_path(ranking_type))
    except OSError:
        pass


def _first_available_port(start_port: int, attempts: int = 20) -> int:
    for port in range(start_port, start_port + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port

    raise RuntimeError(f"未找到可用端口，请设置 PORT 环境变量后重试，例如 PORT={start_port + attempts}")


if __name__ == "__main__":
    requested_port = int(os.getenv("PORT", "5050"))
    port = _first_available_port(requested_port)
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    url = f"http://127.0.0.1:{port}"

    print(f"本地网站已启动：{url}", flush=True)
    if os.getenv("OPEN_BROWSER", "true").lower() != "false":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    app.run(debug=debug, use_reloader=False, host="127.0.0.1", port=port)
