"""通过 OpenRouter 回答网球相关问题。"""

from __future__ import annotations

import os

import requests

from fetch_rankings import load_rankings_from_csv

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "google/gemini-2.5-flash"

SYSTEM_PROMPT = """你是一位专业、友好的网球资讯助手，专门为 YY 服务。
请用简洁清晰的中文回答问题，重点回答网球比赛、球员、排名、赛事等相关内容。
如果问题与网球无关，请礼貌说明自己主要回答网球相关问题。
如果不确定最新赛果，请诚实说明，并尽量结合已有排名信息给出参考。"""


def _build_ranking_context() -> str:
    """把本地缓存的排名作为参考上下文。"""
    lines = ["以下是本站缓存的最新排名，可作为参考："]

    for ranking_type, label in (("men", "ATP男子"), ("women", "WTA女子")):
        rankings = load_rankings_from_csv(ranking_type)[:10]
        if not rankings:
            continue
        lines.append(f"\n{label}前10名：")
        for player in rankings:
            lines.append(
                f"{player['排名']}. {player['球员姓名']} - {player['积分']}分"
            )

    if len(lines) == 1:
        return "当前没有可用的排名缓存。"

    return "\n".join(lines)


def ask_tennis_question(question: str) -> str:
    """调用 OpenRouter 获取回答。"""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "未配置 OpenRouter API Key。请在项目根目录创建 .env 文件，"
            "并填入 OPENROUTER_API_KEY=你的密钥"
        )

    question = question.strip()
    if not question:
        raise ValueError("请输入问题")

    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    ranking_context = _build_ranking_context()

    response = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://127.0.0.1:5000",
            "X-OpenRouter-Title": "Tennis Info for YY",
        },
        json={
            "model": model,
            "max_tokens": 1024,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"{ranking_context}\n\n用户问题：{question}",
                },
            ],
        },
        timeout=60,
    )

    if response.status_code != 200:
        try:
            error_detail = response.json()
            message = error_detail.get("error", {}).get("message", response.text)
        except ValueError:
            message = response.text
        raise RuntimeError(f"OpenRouter 请求失败：{message}")

    payload = response.json()
    try:
        return payload["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError) as error:
        raise RuntimeError("OpenRouter 返回了无法解析的响应") from error
