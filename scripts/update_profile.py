"""Atualiza assets/stats.svg e a lista de repositórios no README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USERNAME = os.getenv("GITHUB_USERNAME", "Muril0-Ferr3ira")
TOKEN = os.getenv("GITHUB_TOKEN", "")

PALETTE = ["#06b6d4", "#10b981", "#38bdf8", "#34d399", "#94a3b8"]


def gh_get(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-updater-action",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_stats_svg(
    public_repos: int,
    total_stars: int,
    followers: int,
    top_langs: list[tuple[str, float]],
    updated_str: str,
) -> str:
    bar_width = 360
    lang_rows = []
    y = 74
    for idx, (lang, pct) in enumerate(top_langs[:5]):
        color = PALETTE[idx % len(PALETTE)]
        fill_w = max(8, round((pct / 100.0) * bar_width))
        lang_rows.append(
            f"""  <text x="480" y="{y}" class="lang">{escape(lang)}</text>
  <text x="840" y="{y}" text-anchor="end" class="pct">{pct:.1f}%</text>
  <rect x="480" y="{y + 6}" width="{bar_width}" height="7" rx="3.5" fill="#1e293b"/>
  <rect x="480" y="{y + 6}" width="{fill_w}" height="7" rx="3.5" fill="{color}"/>"""
        )
        y += 28

    if not lang_rows:
        lang_rows.append(
            '  <text x="480" y="95" class="muted">Sem dados de linguagem ainda</text>'
        )

    main_lang = escape(top_langs[0][0]) if top_langs else "—"

    return f"""<svg width="900" height="230" viewBox="0 0 900 230" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="statsBg" x1="0" y1="0" x2="900" y2="230" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#080d14"/>
      <stop offset="100%" stop-color="#0b151e"/>
    </linearGradient>
    <linearGradient id="statsAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#06b6d4"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
  </defs>
  <style>
    .heading {{ font-family: 'Segoe UI', Roboto, Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #f8fafc; }}
    .label {{ font-family: 'Cascadia Code', Consolas, monospace; font-size: 12.5px; fill: #94a3b8; }}
    .value {{ font-family: 'Cascadia Code', Consolas, monospace; font-size: 14px; font-weight: 700; fill: #06b6d4; }}
    .lang {{ font-family: 'Cascadia Code', Consolas, monospace; font-size: 12px; fill: #e2e8f0; }}
    .pct {{ font-family: 'Cascadia Code', Consolas, monospace; font-size: 12px; fill: #10b981; }}
    .muted {{ font-family: 'Cascadia Code', Consolas, monospace; font-size: 11px; fill: #64748b; }}
  </style>

  <rect x="0.75" y="0.75" width="898.5" height="228.5" rx="12" fill="url(#statsBg)" stroke="#1e293b" stroke-width="1.5"/>
  <rect x="28" y="24" width="4" height="18" rx="2" fill="url(#statsAccent)"/>
  <text x="42" y="38" class="heading">GITHUB TELEMETRY · @{escape(USERNAME)}</text>

  <rect x="478" y="24" width="4" height="18" rx="2" fill="url(#statsAccent)"/>
  <text x="492" y="38" class="heading">TOP LINGUAGENS</text>

  <line x1="445" y1="28" x2="445" y2="200" stroke="#1e293b" stroke-width="1"/>

  <text x="32" y="82" class="label">Repositórios Públicos</text>
  <text x="415" y="82" text-anchor="end" class="value">{public_repos}</text>

  <text x="32" y="114" class="label">Stars Recebidas</text>
  <text x="415" y="114" text-anchor="end" class="value">{total_stars}</text>

  <text x="32" y="146" class="label">Seguidores</text>
  <text x="415" y="146" text-anchor="end" class="value">{followers}</text>

  <text x="32" y="178" class="label">Linguagem Principal</text>
  <text x="415" y="178" text-anchor="end" class="pct">{main_lang}</text>

{chr(10).join(lang_rows)}

  <text x="32" y="212" class="muted">Atualizado em {escape(updated_str)} UTC via GitHub Actions</text>
</svg>
"""


def build_repos_table(repos: list[dict]) -> str:
    featured = [
        r for r in repos if not r.get("fork") and r.get("name", "").lower() != USERNAME.lower()
    ][:4]
    if not featured:
        return "_Nenhum repositório público em destaque no momento._"

    lines = [
        "| Projeto | Descrição | Linguagem Principal | Stars |",
        "| :--- | :--- | :---: | :---: |",
    ]
    for repo in featured:
        name = repo["name"]
        url = repo["html_url"]
        desc = (repo.get("description") or "Sem descrição.").replace("|", "\\|").strip()
        lang = repo.get("language") or "—"
        stars = repo.get("stargazers_count", 0)
        lines.append(f"| [{name}]({url}) | {desc} | `{lang}` | ⭐ {stars} |")
    return "\n".join(lines)


def main() -> None:
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")

    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    lang_bytes: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        langs = gh_get(repo["languages_url"])
        for lang, count in langs.items():
            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(
        ((lang, (count / total_bytes) * 100.0) for lang, count in lang_bytes.items()),
        key=lambda item: item[1],
        reverse=True,
    )

    now_str = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M")
    stats_svg = build_stats_svg(
        public_repos=int(user.get("public_repos", 0)),
        total_stars=total_stars,
        followers=int(user.get("followers", 0)),
        top_langs=top_langs,
        updated_str=now_str,
    )

    stats_path = ROOT / "assets" / "stats.svg"
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.write_text(stats_svg, encoding="utf-8")

    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    table = build_repos_table(repos)
    updated_readme = re.sub(
        r"(<!-- RECENT_REPOS:START -->).*?(<!-- RECENT_REPOS:END -->)",
        f"\\1\n{table}\n\\2",
        readme,
        flags=re.DOTALL,
    )
    readme_path.write_text(updated_readme, encoding="utf-8")
    print("Profile stats.svg and README.md updated successfully.")


if __name__ == "__main__":
    main()
