"""Atualiza assets/stats.svg e a lista de repositorios no README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USERNAME = os.getenv("GITHUB_USERNAME", "Muril0-Ferr3ira")
TOKEN = os.getenv("GITHUB_TOKEN", "")

PALETTE = ["#E11D48", "#F2EFE9", "#A8A59E", "#6E6C67", "#3D3C3A"]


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
) -> str:
    bar_width = 388
    lang_rows = []
    y = 64
    for idx, (lang, pct) in enumerate(top_langs[:5]):
        color = PALETTE[idx % len(PALETTE)]
        fill_w = max(8, round((pct / 100.0) * bar_width))
        lang_rows.append(
            f"""    <text x="474" y="{y}" class="lang">{escape(lang)}</text>
    <text x="862" y="{y}" text-anchor="end" class="pct">{pct:.1f}%</text>
    <rect x="474" y="{y + 5}" width="{bar_width}" height="5" fill="#000000" stroke="#262626" stroke-width="0.6"/>
    <rect x="474" y="{y + 5}" width="{fill_w}" height="5" fill="{color}"/>"""
        )
        y += 26

    if not lang_rows:
        lang_rows.append(
            '    <text x="474" y="84" class="pct">SEM DADOS</text>'
        )

    return f"""<svg width="900" height="190" viewBox="0 0 900 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="halftoneSpine" width="6" height="6" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.1" fill="#F2EFE9" fill-opacity="0.32"/>
      <circle cx="4.5" cy="4.5" r="0.9" fill="#F2EFE9" fill-opacity="0.16"/>
    </pattern>
    <clipPath id="stClip">
      <rect width="900" height="190"/>
    </clipPath>
  </defs>

  <style>
    .heading {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; font-weight: 700; letter-spacing: 2px; fill: #E11D48; }}
    .subhead {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 10.5px; letter-spacing: 1.6px; fill: #8F8C86; }}
    .label {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11.5px; letter-spacing: 1.2px; fill: #8F8C86; }}
    .value {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 17px; font-weight: 800; fill: #F2EFE9; }}
    .lang {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; fill: #F2EFE9; }}
    .pct {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; fill: #8F8C86; }}
  </style>

  <g clip-path="url(#stClip)">
    <rect width="900" height="190" fill="#000000"/>
    <rect x="14" y="8" width="872" height="174" fill="#0A0A0B" stroke="#262626" stroke-width="1"/>
    <rect x="14" y="8" width="12" height="174" fill="url(#halftoneSpine)"/>
    <line x1="26" y1="8" x2="26" y2="182" stroke="#262626" stroke-width="1"/>

    <text x="44" y="34" class="heading">GITHUB</text>
    <text x="424" y="34" text-anchor="end" class="subhead">@{escape(USERNAME.upper())}</text>

    <text x="474" y="34" class="heading">LINGUAGENS</text>
    <text x="862" y="34" text-anchor="end" class="subhead">%</text>

    <line x1="44" y1="46" x2="862" y2="46" stroke="#262626" stroke-width="1"/>
    <line x1="448" y1="8" x2="448" y2="182" stroke="#262626" stroke-width="1"/>

    <text x="44" y="80" class="label">REPOSITÓRIOS</text>
    <text x="424" y="80" text-anchor="end" class="value">{public_repos}</text>
    <line x1="44" y1="96" x2="424" y2="96" stroke="#262626" stroke-width="1"/>

    <text x="44" y="122" class="label">STARS</text>
    <text x="424" y="122" text-anchor="end" class="value">{total_stars}</text>
    <line x1="44" y1="138" x2="424" y2="138" stroke="#262626" stroke-width="1"/>

    <text x="44" y="164" class="label">SEGUIDORES</text>
    <text x="424" y="164" text-anchor="end" class="value">{followers}</text>

{chr(10).join(lang_rows)}
  </g>
</svg>
"""


def build_repos_table(repos: list[dict]) -> str:
    featured = [
        r for r in repos if not r.get("fork") and r.get("name", "").lower() != USERNAME.lower()
    ][:4]
    if not featured:
        return "_Nenhum repositorio publico em destaque no momento._"

    lines = [
        "| PROJETO | DESCRIÇÃO | LINGUAGEM | STARS |",
        "| :--- | :--- | :---: | :---: |",
    ]
    for repo in featured:
        name = repo["name"]
        url = repo["html_url"]
        desc = (repo.get("description") or "Sem descricao.").replace("|", "\\|").strip()
        lang = repo.get("language") or "-"
        stars = repo.get("stargazers_count", 0)
        lines.append(f"| [{name}]({url}) | {desc} | `{lang}` | {stars} |")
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

    stats_svg = build_stats_svg(
        public_repos=int(user.get("public_repos", 0)),
        total_stars=total_stars,
        followers=int(user.get("followers", 0)),
        top_langs=top_langs,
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
