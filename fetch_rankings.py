#!/usr/bin/env python3
"""获取 ATP / WTA 单打最新排名，并保存为 CSV 文件。"""

from __future__ import annotations

import argparse
import csv
import re
import time
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup

RANKING_URLS = {
    "men": "https://www.tennisexplorer.com/ranking/atp-men/",
    "women": "https://www.tennisexplorer.com/ranking/wta-women/",
}
RANKING_LABELS = {
    "men": "ATP 男子",
    "women": "WTA 女子",
}
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def fetch_page(session: requests.Session, url: str, page: int) -> str:
    """下载某一页排名 HTML，失败时自动重试。"""
    params = {"page": page} if page > 1 else None
    last_error: Exception | None = None

    for attempt in range(3):
        try:
            response = session.get(
                url,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=30,
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as error:
            last_error = error
            if attempt < 2:
                time.sleep(1 + attempt)

    raise last_error  # type: ignore[misc]


def parse_rankings(html: str) -> list[dict[str, str | int]]:
    """从 HTML 中解析排名、球员姓名、积分。"""
    soup = BeautifulSoup(html, "html.parser")
    rankings: list[dict[str, str | int]] = []

    for row in soup.select("tbody.flags tr"):
        rank_cell = row.select_one("td.rank")
        name_cell = row.select_one("td.t-name a")
        points_cell = row.select_one("td.long-point")

        if not rank_cell or not name_cell or not points_cell:
            continue

        rank_match = re.search(r"\d+", rank_cell.get_text(strip=True))
        points_match = re.search(r"\d+", points_cell.get_text(strip=True))
        if not rank_match or not points_match:
            continue

        rankings.append(
            {
                "排名": int(rank_match.group()),
                "球员姓名": name_cell.get_text(strip=True),
                "积分": int(points_match.group()),
            }
        )

    return rankings


def fetch_all_rankings(
    ranking_type: str,
    max_players: int = 100,
) -> list[dict[str, str | int]]:
    """分页抓取排名，直到达到目标人数或没有更多数据。"""
    session = requests.Session()
    all_rankings: list[dict[str, str | int]] = []
    page = 1
    url = RANKING_URLS[ranking_type]

    while len(all_rankings) < max_players:
        html = fetch_page(session, url, page)
        page_rankings = parse_rankings(html)
        if not page_rankings:
            break

        all_rankings.extend(page_rankings)
        page += 1
        if len(all_rankings) < max_players and page_rankings:
            time.sleep(0.8)

    return all_rankings[:max_players]


def load_rankings_from_csv(ranking_type: str) -> list[dict[str, str | int]]:
    """从 output 目录读取最新的排名 CSV。"""
    prefix = "atp_rankings" if ranking_type == "men" else "wta_rankings"
    csv_files = sorted(Path("output").glob(f"{prefix}_*.csv"), reverse=True)
    if not csv_files:
        return []

    with csv_files[0].open(encoding="utf-8-sig", newline="") as csv_file:
        return [
            {
                "排名": int(row["排名"]),
                "球员姓名": row["球员姓名"],
                "积分": int(row["积分"]),
            }
            for row in csv.DictReader(csv_file)
        ]


def save_to_csv(rankings: list[dict[str, str | int]], output_path: Path) -> None:
    """把排名数据写入 CSV 文件。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["排名", "球员姓名", "积分"])
        writer.writeheader()
        writer.writerows(rankings)


def default_output_path(ranking_type: str) -> Path:
    """根据排名类型生成默认输出文件名。"""
    prefix = "atp_rankings" if ranking_type == "men" else "wta_rankings"
    return Path("output") / f"{prefix}_{date.today().isoformat()}.csv"


def print_preview(label: str, rankings: list[dict[str, str | int]]) -> None:
    """打印前 5 名预览。"""
    print(f"\n{label} 前 5 名预览:")
    for player in rankings[:5]:
        print(f"  {player['排名']:>3}. {player['球员姓名']:<22} {player['积分']} 分")


def fetch_and_save(
    ranking_type: str,
    max_players: int,
    output_path: Path | None,
) -> Path:
    """获取一种排名并保存为 CSV，返回实际输出路径。"""
    label = RANKING_LABELS[ranking_type]
    path = output_path or default_output_path(ranking_type)

    print(f"正在获取 {label} 排名前 {max_players} 名...")
    rankings = fetch_all_rankings(ranking_type, max_players=max_players)

    if not rankings:
        raise SystemExit(f"未能获取{label}排名数据，请检查网络连接后重试。")

    save_to_csv(rankings, path)
    print(f"成功获取 {len(rankings)} 名球员排名")
    print(f"已保存到: {path.resolve()}")
    print_preview(label, rankings)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="获取 ATP / WTA 最新排名并保存为 CSV")
    parser.add_argument(
        "--type",
        choices=["men", "women", "both"],
        default="both",
        help="排名类型：men=男子(ATP)，women=女子(WTA)，both=两者都获取（默认）",
    )
    parser.add_argument(
        "--players",
        type=int,
        default=100,
        help="要获取的前 N 名球员（默认 100）",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="输出 CSV 文件路径（仅当 --type 为 men 或 women 时生效）",
    )
    args = parser.parse_args()

    if args.type == "both":
        if args.output:
            raise SystemExit("--output 仅在 --type 为 men 或 women 时可用。")
        fetch_and_save("men", args.players, None)
        fetch_and_save("women", args.players, None)
    else:
        fetch_and_save(args.type, args.players, args.output)


if __name__ == "__main__":
    main()
