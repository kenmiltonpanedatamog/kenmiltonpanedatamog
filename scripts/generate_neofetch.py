#!/usr/bin/env python3
"""Generate dual-theme (Catppuccin Mocha & Latte) animated Neofetch SVGs.

Zero external dependencies — runs with Python 3.10+ stdlib only so GitHub
Actions executes in a couple of seconds without pip installs.
"""

from __future__ import annotations

import argparse
import calendar
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import tux_art as tux  # noqa: E402


THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "name": "Catppuccin Mocha",
        "base": "#1e1e2e",
        "mantle": "#181825",
        "crust": "#11111b",
        "surface0": "#313244",
        "surface1": "#45475a",
        "surface2": "#585b70",
        "overlay0": "#6c7086",
        "overlay1": "#7f849c",
        "subtext0": "#a6adc8",
        "subtext1": "#bac2de",
        "text": "#cdd6f4",
        "mauve": "#cba6f7",
        "blue": "#89b4fa",
        "sapphire": "#74c7ec",
        "sky": "#89dceb",
        "teal": "#94e2d5",
        "green": "#a6e3a1",
        "yellow": "#f9e2af",
        "peach": "#fab387",
        "maroon": "#eba0ac",
        "red": "#f38ba8",
        "pink": "#f5c2e7",
        "flamingo": "#f2cdcd",
        "border": "#313244",
        "outer_glow": "#11111b",
        # Tux ASCII palette (tuned for high contrast on dark terminal)
        "tux_k": "#585b70",
        "tux_f": "#7f849c",
        "tux_h": "#a6adc8",
        "tux_w": "#eff1f5",
        "tux_s": "#bac2de",
        "tux_e": "#ffffff",
        "tux_p": "#89b4fa",
        "tux_y": "#f9e2af",
        "tux_o": "#fab387",
    },
    "light": {
        "name": "Catppuccin Latte",
        "base": "#eff1f5",
        "mantle": "#e6e9ef",
        "crust": "#dce0e8",
        "surface0": "#ccd0da",
        "surface1": "#bcc0cc",
        "surface2": "#acb0be",
        "overlay0": "#9ca0b0",
        "overlay1": "#8c8fa1",
        "subtext0": "#6c6f85",
        "subtext1": "#5c5f77",
        "text": "#4c4f69",
        "mauve": "#8839ef",
        "blue": "#1e66f5",
        "sapphire": "#209fb5",
        "sky": "#04a5e5",
        "teal": "#179299",
        "green": "#40a02b",
        "yellow": "#df8e1d",
        "peach": "#fe640b",
        "maroon": "#e64553",
        "red": "#d20f39",
        "pink": "#ea76cb",
        "flamingo": "#dd7878",
        "border": "#ccd0da",
        "outer_glow": "#dce0e8",
        # Tux ASCII palette (tuned for crisp contrast on light terminal)
        "tux_k": "#232634",
        "tux_f": "#414559",
        "tux_h": "#737994",
        "tux_w": "#bcc0cc",
        "tux_s": "#8c8fa1",
        "tux_e": "#4c4f69",
        "tux_p": "#11111b",
        "tux_y": "#df8e1d",
        "tux_o": "#fe640b",
    },
}


def compute_uptime(birth_iso: str, tz_name: str, now: dt.datetime | None = None) -> tuple[str, str]:
    """Compute exact calendar age (years, months, days) in target timezone."""
    tz = ZoneInfo(tz_name)
    born = dt.datetime.fromisoformat(birth_iso).astimezone(tz)
    current = (now or dt.datetime.now(tz)).astimezone(tz)

    years = current.year - born.year
    months = current.month - born.month
    days = current.day - born.day

    if days < 0:
        months -= 1
        prev_month = current.month - 1 or 12
        prev_year = current.year if current.month > 1 else current.year - 1
        days += calendar.monthrange(prev_year, prev_month)[1]

    if months < 0:
        years -= 1
        months += 12

    parts: list[str] = []
    if years:
        parts.append(f"{years} {'year' if years == 1 else 'years'}")
    if months:
        parts.append(f"{months} {'month' if months == 1 else 'months'}")
    if days or not parts:
        parts.append(f"{days} {'day' if days == 1 else 'days'}")

    return ", ".join(parts), current.strftime("%Y-%m-%d")


def _github_request(url: str, token: str | None) -> tuple[object, dict[str, str]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ken-neofetch-readme-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
        return data, hdrs


def _graphql_profile_data(username: str, token: str) -> dict[str, object] | None:
    """Fetch repos, stars, commits, daily calendar, and repo languages in one GraphQL call."""
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ken-neofetch-readme-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        user = body["data"]["user"]
        repos_block = user["repositories"]
        nodes = repos_block.get("nodes") or []
        lang_bytes: dict[str, int] = {}
        stars = 0
        for node in nodes:
            stars += int(node.get("stargazerCount", 0))
            for edge in (node.get("languages") or {}).get("edges") or []:
                name = (edge.get("node") or {}).get("name")
                size = int(edge.get("size", 0))
                if name and size > 0:
                    lang_bytes[name] = lang_bytes.get(name, 0) + size

        cc = user["contributionsCollection"]
        commits = int(cc["totalCommitContributions"]) + int(cc["restrictedContributionsCount"])
        daily: dict[dt.date, int] = {}
        for week in (cc.get("contributionCalendar") or {}).get("weeks") or []:
            for day in week.get("contributionDays") or []:
                daily[dt.date.fromisoformat(day["date"])] = int(day["contributionCount"])

        return {
            "repos": int(repos_block.get("totalCount", len(nodes))),
            "stars": stars,
            "commits": commits,
            "daily": daily,
            "lang_bytes": lang_bytes,
        }
    except Exception:
        return None


def _fetch_public_contributions(username: str) -> tuple[dict[dt.date, int], int]:
    """Fallback: parse GitHub's public contributions calendar HTML (no API rate limit)."""
    req = urllib.request.Request(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) neofetch-readme"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        pairs = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"', page)
        if not pairs:
            pairs = [
                (d, lv)
                for lv, d in re.findall(r'data-level="(\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', page)
            ]
        daily = {dt.date.fromisoformat(d): int(lv) for d, lv in pairs}
        total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", page, re.IGNORECASE)
        total_contribs = int(total_match.group(1).replace(",", "")) if total_match else 0
        return daily, total_contribs
    except Exception:
        return {}, 0


def _fetch_public_repos_page(username: str) -> tuple[int, dict[str, int]]:
    """Fallback: parse public repositories page (zero API rate limit) for repo count & languages."""
    req = urllib.request.Request(
        f"https://github.com/{username}?tab=repositories",
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) neofetch-readme"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        repo_links = re.findall(
            rf'href="/{re.escape(username)}/([^"/?#]+)"\s+itemprop="name codeRepository"',
            page,
        )
        lang_hits = re.findall(r'itemprop="programmingLanguage">([^<]+)<', page)
        counts: dict[str, int] = {}
        for lang in lang_hits:
            clean = html.unescape(lang.strip())
            if clean:
                counts[clean] = counts.get(clean, 0) + 1
        return len(set(repo_links)), counts
    except Exception:
        return 0, {}


def _rank_languages(
    lang_weights: dict[str, int],
    exclude_languages: list[str],
    max_languages: int,
) -> list[str]:
    excluded = {lang.lower() for lang in exclude_languages}
    filtered = [(lang, w) for lang, w in lang_weights.items() if lang.lower() not in excluded and w > 0]
    filtered.sort(key=lambda item: (-item[1], item[0].lower()))
    return [lang for lang, _ in filtered[:max_languages]]


def compute_streaks(
    daily_activity: dict[dt.date, int], today: dt.date
) -> tuple[int, int]:
    """Compute (current_streak, best_streak) in days from daily contribution counts."""
    if not daily_activity:
        return 0, 0

    active_dates = sorted(d for d, count in daily_activity.items() if count > 0)
    if not active_dates:
        return 0, 0

    # Longest streak across the calendar
    best = 1
    run = 1
    for i in range(1, len(active_dates)):
        if active_dates[i] == active_dates[i - 1] + dt.timedelta(days=1):
            run += 1
            if run > best:
                best = run
        else:
            run = 1

    # Current streak: active today, or still alive if active yesterday
    active_set = set(active_dates)
    if today in active_set:
        cursor = today
    elif (today - dt.timedelta(days=1)) in active_set:
        cursor = today - dt.timedelta(days=1)
    else:
        return 0, best

    current = 0
    while cursor in active_set:
        current += 1
        cursor -= dt.timedelta(days=1)

    return current, best


def fetch_github_stats(
    username: str,
    today: dt.date,
    exclude_languages: list[str],
    max_languages: int,
    token: str | None = None,
) -> dict[str, object]:
    """Dynamically fetch repos, stars, commits, streak, and repo languages from GitHub."""
    # Tier 1: Single authenticated GraphQL call (primary path in GitHub Actions)
    if token:
        gql = _graphql_profile_data(username, token)
        if gql is not None:
            daily: dict[dt.date, int] = gql["daily"]  # type: ignore[assignment]
            cur_streak, best_streak = compute_streaks(daily, today)
            langs = _rank_languages(
                gql["lang_bytes"],  # type: ignore[arg-type]
                exclude_languages,
                max_languages,
            )
            return {
                "repos": int(gql["repos"]),  # type: ignore[arg-type]
                "stars": int(gql["stars"]),  # type: ignore[arg-type]
                "commits": int(gql["commits"]),  # type: ignore[arg-type]
                "current_streak": cur_streak,
                "best_streak": best_streak,
                "languages": langs,
            }

    # Tier 2: Unauthenticated REST API + public contributions calendar
    daily_activity, public_contribs = _fetch_public_contributions(username)
    current_streak, best_streak = compute_streaks(daily_activity, today)

    try:
        user_data, _ = _github_request(f"https://api.github.com/users/{username}", token)
        repos_data, _ = _github_request(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated",
            token,
        )
        if not isinstance(user_data, dict) or not isinstance(repos_data, list):
            raise ValueError("Unexpected GitHub REST response shape")

        public_repos = int(user_data.get("public_repos", len(repos_data)))
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_data if not r.get("fork"))

        lang_bytes: dict[str, int] = {}
        rest_commits = 0

        for repo in repos_data:
            if repo.get("fork"):
                continue
            repo_name = repo.get("name", "")
            lang_url = repo.get("languages_url")
            if lang_url:
                try:
                    l_data, _ = _github_request(lang_url, token)
                    if isinstance(l_data, dict):
                        for lang, byte_count in l_data.items():
                            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(byte_count)
                except Exception:
                    primary = repo.get("language")
                    if primary:
                        lang_bytes[primary] = lang_bytes.get(primary, 0) + 1
            try:
                c_data, c_hdrs = _github_request(
                    f"https://api.github.com/repos/{username}/{repo_name}/commits?per_page=1",
                    token,
                )
                link = c_hdrs.get("link", "")
                match = re.search(r'page=(\d+)>;\s*rel="last"', link)
                if match:
                    rest_commits += int(match.group(1))
                elif isinstance(c_data, list):
                    rest_commits += len(c_data)
            except Exception:
                pass

        return {
            "repos": public_repos,
            "stars": total_stars,
            "commits": rest_commits,
            "current_streak": current_streak,
            "best_streak": best_streak,
            "languages": _rank_languages(lang_bytes, exclude_languages, max_languages),
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as exc:
        # Tier 3: Public web fallback (still 100% dynamic, never hardcoded)
        print(f"Warning: GitHub REST API unavailable ({exc}); using public GitHub pages.", file=sys.stderr)
        pub_repos, pub_lang_counts = _fetch_public_repos_page(username)
        return {
            "repos": pub_repos,
            "stars": 0,
            "commits": public_contribs,
            "current_streak": current_streak,
            "best_streak": best_streak,
            "languages": _rank_languages(pub_lang_counts, exclude_languages, max_languages),
        }


def _render_tux_layer(
    rows: list[tuple[str, str]],
    pal: dict[str, str],
    ox: float,
    oy: float,
    line_height: float,
    group_class: str,
) -> str:
    color_map = {
        "k": pal["tux_k"],
        "f": pal["tux_f"],
        "h": pal["tux_h"],
        "w": pal["tux_w"],
        "s": pal["tux_s"],
        "e": pal["tux_e"],
        "p": pal["tux_p"],
        "y": pal["tux_y"],
        "o": pal["tux_o"],
    }
    lines: list[str] = [f'    <g class="{group_class}">']
    for r, (chars, colors) in enumerate(rows):
        if not chars.strip():
            continue
        spans: list[str] = []
        i = 0
        n = len(chars)
        while i < n:
            if chars[i] == " ":
                j = i
                while j < n and chars[j] == " ":
                    j += 1
                spans.append(" " * (j - i))
                i = j
            else:
                code = colors[i]
                j = i
                while j < n and colors[j] == code:
                    j += 1
                seg = html.escape(chars[i:j])
                spans.append(f'<tspan fill="{color_map[code]}">{seg}</tspan>')
                i = j
        y = oy + r * line_height
        lines.append(
            f'      <text x="{ox:.1f}" y="{y:.1f}" class="tux-line" xml:space="preserve">'
            + "".join(spans)
            + "</text>"
        )
    lines.append("    </g>")
    return "\n".join(lines)


def _format_kv_line(
    x: float,
    y: float,
    key: str,
    value: str,
    key_color: str,
    sep_color: str,
    val_color: str,
    delay: float,
    pad_width: int = 10,
) -> str:
    padded_key = html.escape(key.ljust(pad_width))
    safe_val = html.escape(value)
    return (
        f'    <text x="{x:.1f}" y="{y:.1f}" class="info-line boot" '
        f'style="animation-delay: {delay:.2f}s" xml:space="preserve">'
        f'<tspan fill="{key_color}" font-weight="700">{padded_key}</tspan>'
        f'<tspan fill="{sep_color}">: </tspan>'
        f'<tspan fill="{val_color}">{safe_val}</tspan>'
        f"</text>"
    )


def render_svg(
    theme_key: str,
    config: dict,
    uptime_str: str,
    synced_date: str,
    stats: dict[str, object],
) -> str:
    pal = THEMES[theme_key]
    width = 920
    height = 492

    prompt_user = html.escape(config["prompt_user"])
    prompt_host = html.escape(config["prompt_host"])
    window_title = html.escape(config["window_title"])
    status_tag = html.escape(config["status_tag"])
    profile = config["profile"]

    repos_n = int(stats["repos"])  # type: ignore[arg-type]
    stars_n = int(stats["stars"])  # type: ignore[arg-type]
    commits_n = int(stats["commits"])  # type: ignore[arg-type]
    cur_streak = int(stats["current_streak"])  # type: ignore[arg-type]
    best_streak = int(stats["best_streak"])  # type: ignore[arg-type]
    languages_list: list[str] = list(stats.get("languages") or [])  # type: ignore[arg-type]
    langs_str = ", ".join(languages_list) if languages_list else "—"

    stats_str = (
        f"{repos_n} {'repo' if repos_n == 1 else 'repos'} · "
        f"{stars_n} {'star' if stars_n == 1 else 'stars'} · "
        f"{commits_n} {'commit' if commits_n == 1 else 'commits'}"
    )
    streak_str = (
        f"{cur_streak} {'day' if cur_streak == 1 else 'days'} · "
        f"best {best_streak} {'day' if best_streak == 1 else 'days'}"
    )

    # Tux positioning
    tux_x = 30.0
    tux_y = 112.0
    tux_lh = 15.6

    # Right column Neofetch specs (ordered most important first, zero blank gaps)
    info_x = 362.0
    y = 128.0
    step = 23.5
    delay = 0.14
    d_step = 0.045

    info_elements: list[str] = []

    # Header: ken@github + rule
    info_elements.append(
        f'    <text x="{info_x:.1f}" y="{y:.1f}" class="info-header boot" '
        f'style="animation-delay: {delay:.2f}s" xml:space="preserve">'
        f'<tspan fill="{pal["mauve"]}">{prompt_user}</tspan>'
        f'<tspan fill="{pal["overlay1"]}">@</tspan>'
        f'<tspan fill="{pal["blue"]}">{prompt_host}</tspan>'
        f"</text>"
    )
    y += 17.0
    delay += d_step
    rule = "─" * 50
    info_elements.append(
        f'    <text x="{info_x:.1f}" y="{y:.1f}" class="info-line boot" '
        f'style="animation-delay: {delay:.2f}s" fill="{pal["surface2"]}">{rule}</text>'
    )
    y += 25.0
    delay += d_step

    # Ordered from most important first (identity -> stack -> GitHub activity -> system/personal)
    spec_fields = [
        ("Role", profile["role"], pal["mauve"], pal["text"]),
        ("Host", profile["host"], pal["blue"], pal["text"]),
        ("Languages", langs_str, pal["yellow"], pal["text"]),
        ("GitHub", stats_str, pal["pink"], pal["subtext1"]),
        ("Streak", streak_str, pal["peach"], pal["text"]),
        ("OS", profile["os"], pal["sapphire"], pal["text"]),
        ("Location", profile["location"], pal["teal"], pal["text"]),
        ("Uptime", uptime_str, pal["green"], pal["text"]),
    ]
    for k, v, k_col, v_col in spec_fields:
        info_elements.append(
            _format_kv_line(info_x, y, k, v, k_col, pal["overlay0"], v_col, delay, pad_width=10)
        )
        y += step
        delay += d_step

    y += 18.0

    # Classic Neofetch 2x8 ANSI Color Palette Swatch Bar
    row1_colors = [
        pal["surface1"],
        pal["red"],
        pal["green"],
        pal["yellow"],
        pal["blue"],
        pal["pink"],
        pal["teal"],
        pal["subtext1"],
    ]
    row2_colors = [
        pal["surface2"],
        pal["maroon"],
        pal["green"],
        pal["peach"],
        pal["sapphire"],
        pal["mauve"],
        pal["sky"],
        pal["text"],
    ]
    swatches: list[str] = [
        f'    <g class="boot" style="animation-delay: {delay:.2f}s">'
    ]
    swatch_w = 28
    swatch_h = 13
    swatch_gap = 4
    for row_idx, row_cols in enumerate((row1_colors, row2_colors)):
        sy = y + row_idx * (swatch_h + 4)
        for col_idx, hex_c in enumerate(row_cols):
            sx = info_x + col_idx * (swatch_w + swatch_gap)
            swatches.append(
                f'      <rect x="{sx:.1f}" y="{sy:.1f}" width="{swatch_w}" height="{swatch_h}" '
                f'rx="2.5" fill="{hex_c}"/>'
            )
    swatches.append("    </g>")

    # Tux layers
    tux_upper = _render_tux_layer(tux.UPPER_BODY_ROWS, pal, tux_x, tux_y, tux_lh, "tux-upper")
    tux_eyes_open = _render_tux_layer(tux.EYES_OPEN, pal, tux_x, tux_y, tux_lh, "tux-eyes-open")
    tux_eyes_blink = _render_tux_layer(tux.EYES_BLINK, pal, tux_x, tux_y, tux_lh, "tux-eyes-blink")
    tux_fl_rest = _render_tux_layer(tux.FLIPPER_REST, pal, tux_x, tux_y, tux_lh, "tux-flipper-rest")
    tux_fl_mid = _render_tux_layer(tux.FLIPPER_MID, pal, tux_x, tux_y, tux_lh, "tux-flipper-mid")
    tux_fl_a = _render_tux_layer(tux.FLIPPER_WAVE_A, pal, tux_x, tux_y, tux_lh, "tux-flipper-a")
    tux_fl_b = _render_tux_layer(tux.FLIPPER_WAVE_B, pal, tux_x, tux_y, tux_lh, "tux-flipper-b")
    tux_lower = _render_tux_layer(tux.LOWER_BODY_GROUNDED, pal, tux_x, tux_y, tux_lh, "tux-lower")
    tux_ft_rest = _render_tux_layer(tux.LEFT_FOOT_REST, pal, tux_x, tux_y, tux_lh, "tux-foot-rest")
    tux_ft_tap = _render_tux_layer(tux.LEFT_FOOT_TAP, pal, tux_x, tux_y, tux_lh, "tux-foot-tap")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{prompt_user}@{prompt_host} Neofetch Profile">
  <title>{prompt_user}@{prompt_host} — Neofetch</title>
  <style>
    .mono {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace;
    }}
    .bar-text {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      font-weight: 600;
    }}
    .cmd-text {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13.5px;
      font-weight: 500;
    }}
    .tux-line {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13.5px;
      font-weight: 700;
    }}
    .info-header {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 15px;
      font-weight: 700;
    }}
    .info-line {{
      font-family: 'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13.5px;
      font-weight: 500;
    }}

    /* Sleek line-by-line boot reveal (static viewers ignore animation and show at opacity 1) */
    .boot {{
      animation: lineReveal 0.22s ease-out both;
    }}
    @keyframes lineReveal {{
      0% {{ opacity: 0; transform: translateX(5px); }}
      100% {{ opacity: 1; transform: translateX(0); }}
    }}

    /* Tux gentle breathing (upper body, head, eyes, and waving flipper move together) */
    .tux-breathe {{
      animation: breathe 3.6s ease-in-out infinite;
    }}
    @keyframes breathe {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-1.8px); }}
    }}

    /* Tux natural eye blinks (single blink + cheerful double-blink) */
    .tux-eyes-open {{
      opacity: 1;
      animation: eyesOpen 7.0s steps(1, end) infinite;
    }}
    .tux-eyes-blink {{
      opacity: 0;
      animation: eyesBlink 7.0s steps(1, end) infinite;
    }}
    @keyframes eyesOpen {{
      0%, 39.9%, 43.2%, 83.9%, 86.8%, 89.2%, 92.2%, 100% {{ opacity: 1; }}
      40%, 43.1%, 84%, 86.7%, 89.3%, 92.1% {{ opacity: 0; }}
    }}
    @keyframes eyesBlink {{
      0%, 39.9%, 43.2%, 83.9%, 86.8%, 89.2%, 92.2%, 100% {{ opacity: 0; }}
      40%, 43.1%, 84%, 86.7%, 89.3%, 92.1% {{ opacity: 1; }}
    }}

    /* Tux right flipper friendly wave */
    .tux-flipper-rest {{
      opacity: 1;
      animation: flipperRest 7.6s steps(1, end) infinite;
    }}
    .tux-flipper-mid {{
      opacity: 0;
      animation: flipperMid 7.6s steps(1, end) infinite;
    }}
    .tux-flipper-a {{
      opacity: 0;
      animation: flipperA 7.6s steps(1, end) infinite;
    }}
    .tux-flipper-b {{
      opacity: 0;
      animation: flipperB 7.6s steps(1, end) infinite;
    }}
    @keyframes flipperRest {{
      0%, 53.9%, 88%, 100% {{ opacity: 1; }}
      54%, 87.9% {{ opacity: 0; }}
    }}
    @keyframes flipperMid {{
      0%, 53.9%, 59%, 82.9%, 88%, 100% {{ opacity: 0; }}
      54%, 58.9%, 83%, 87.9% {{ opacity: 1; }}
    }}
    @keyframes flipperA {{
      0%, 58.9%, 65%, 70.9%, 77%, 100% {{ opacity: 0; }}
      59%, 64.9%, 71%, 76.9% {{ opacity: 1; }}
    }}
    @keyframes flipperB {{
      0%, 64.9%, 71%, 76.9%, 83%, 100% {{ opacity: 0; }}
      65%, 70.9%, 77%, 82.9% {{ opacity: 1; }}
    }}

    /* Tux playful webbed foot double-tap */
    .tux-foot-rest {{
      opacity: 1;
      animation: footRest 3.8s steps(1, end) infinite;
    }}
    .tux-foot-tap {{
      opacity: 0;
      animation: footTap 3.8s steps(1, end) infinite;
    }}
    @keyframes footRest {{
      0%, 65.9%, 74%, 79.9%, 88%, 100% {{ opacity: 1; }}
      66%, 73.9%, 80%, 87.9% {{ opacity: 0; }}
    }}
    @keyframes footTap {{
      0%, 65.9%, 74%, 79.9%, 88%, 100% {{ opacity: 0; }}
      66%, 73.9%, 80%, 87.9% {{ opacity: 1; }}
    }}

    /* Classic blinking terminal block cursor */
    .cursor {{
      animation: blinkCursor 1.05s steps(1, end) infinite;
    }}
    @keyframes blinkCursor {{
      0%, 50% {{ opacity: 1; }}
      50.01%, 100% {{ opacity: 0; }}
    }}

    @media (prefers-reduced-motion: reduce) {{
      .boot, .tux-breathe, .tux-eyes-open, .tux-eyes-blink,
      .tux-flipper-rest, .tux-flipper-mid, .tux-flipper-a, .tux-flipper-b,
      .tux-foot-rest, .tux-foot-tap, .cursor {{
        animation: none !important;
      }}
    }}
  </style>

  <!-- Outer Riced Linux Terminal Window -->
  <rect x="6" y="6" width="{width - 12}" height="{height - 12}" rx="14" fill="{pal['base']}" stroke="{pal['border']}" stroke-width="1.5"/>

  <!-- Minimal Tiling WM Top Bar -->
  <path d="M 20 6 H {width - 20} A 14 14 0 0 1 {width - 6} 20 V 42 H 6 V 20 A 14 14 0 0 1 20 6 Z" fill="{pal['mantle']}"/>
  <line x1="6" y1="42" x2="{width - 6}" y2="42" stroke="{pal['border']}" stroke-width="1"/>

  <!-- Left Workspace Pills (Hyprland / Linux Ricing Style) -->
  <rect x="22" y="15" width="26" height="18" rx="9" fill="{pal['mauve']}"/>
  <text x="35" y="28" text-anchor="middle" class="bar-text" fill="{pal['crust']}">1</text>
  <rect x="54" y="15" width="22" height="18" rx="9" fill="{pal['surface0']}"/>
  <text x="65" y="28" text-anchor="middle" class="bar-text" fill="{pal['subtext0']}">2</text>
  <rect x="82" y="15" width="22" height="18" rx="9" fill="{pal['surface0']}"/>
  <text x="93" y="28" text-anchor="middle" class="bar-text" fill="{pal['subtext0']}">3</text>

  <!-- Centered Terminal Title -->
  <text x="{width / 2:.1f}" y="28.5" text-anchor="middle" class="bar-text" fill="{pal['subtext1']}">{window_title}</text>

  <!-- Right System Pill -->
  <rect x="{width - 170}" y="15" width="148" height="18" rx="9" fill="{pal['surface0']}"/>
  <circle cx="{width - 157}" cy="24" r="3.5" fill="{pal['green']}"/>
  <text x="{width - 147}" y="28" class="bar-text" fill="{pal['subtext1']}">{status_tag}</text>

  <!-- Top Command Prompt -->
  <text x="28" y="72" class="cmd-text" xml:space="preserve"><tspan fill="{pal['mauve']}" font-weight="700">{prompt_user}</tspan><tspan fill="{pal['overlay1']}">@</tspan><tspan fill="{pal['blue']}" font-weight="700">{prompt_host}</tspan><tspan fill="{pal['overlay0']}">:</tspan><tspan fill="{pal['teal']}" font-weight="700">~</tspan><tspan fill="{pal['green']}" font-weight="700"> $ </tspan><tspan fill="{pal['text']}" class="boot" style="animation-delay: 0.04s">neofetch</tspan></text>

  <!-- Animated Colorized ASCII Tux (Larry Ewing reference) -->
  <g id="tux">
    <g class="tux-breathe">
{tux_upper}
{tux_eyes_open}
{tux_eyes_blink}
{tux_fl_rest}
{tux_fl_mid}
{tux_fl_a}
{tux_fl_b}
    </g>
{tux_lower}
{tux_ft_rest}
{tux_ft_tap}
  </g>

  <!-- Neofetch Info Column -->
  <g id="neofetch-info">
{chr(10).join(info_elements)}
{chr(10).join(swatches)}
  </g>

  <!-- Bottom Interactive Shell Prompt + Blinking Cursor -->
  <g class="boot" style="animation-delay: {delay + 0.06:.2f}s">
    <text x="28" y="466" class="cmd-text" xml:space="preserve"><tspan fill="{pal['mauve']}" font-weight="700">{prompt_user}</tspan><tspan fill="{pal['overlay1']}">@</tspan><tspan fill="{pal['blue']}" font-weight="700">{prompt_host}</tspan><tspan fill="{pal['overlay0']}">:</tspan><tspan fill="{pal['teal']}" font-weight="700">~</tspan><tspan fill="{pal['green']}" font-weight="700"> $ </tspan><tspan fill="{pal['mauve']}" class="cursor">█</tspan></text>
    <text x="{width - 26}" y="466" text-anchor="end" class="bar-text" fill="{pal['overlay0']}">synced {html.escape(synced_date)} · PHT</text>
  </g>
</svg>
"""
    return svg


def update_readme_svg_ref(readme_path: Path, username: str, asset_ref: str) -> bool:
    """Point README.md SVG URLs at an immutable commit SHA on raw.githubusercontent.com.

    GitHub strips ?v= query strings on relative ./assets/ redirects and Fastly ignores
    query strings on the main branch, so pinning to the SVG commit SHA is the only
    reliable instant cache-buster.
    """
    if not readme_path.exists():
        return False
    original = readme_path.read_text(encoding="utf-8")
    base = f"https://raw.githubusercontent.com/{username}/{username}/{asset_ref}"
    updated = re.sub(
        r"(?:https://raw\.githubusercontent\.com/[^/\s\"']+/[^/\s\"']+/[^/\s\"']+|\.)/assets/(neofetch-(?:dark|light)\.svg)(?:\?v=[A-Za-z0-9_-]+)?",
        rf"{base}/assets/\1",
        original,
    )
    if updated != original:
        readme_path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate animated Neofetch profile SVGs.")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "config.json")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "assets")
    parser.add_argument("--readme", type=Path, default=REPO_ROOT / "README.md")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API fetch and use fallback stats.")
    parser.add_argument(
        "--pin-readme-ref",
        type=str,
        default=None,
        help="Only rewrite README.md SVG URLs to the given commit SHA and exit.",
    )
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    if args.pin_readme_ref:
        if update_readme_svg_ref(args.readme, config["github_username"], args.pin_readme_ref):
            print(f"Pinned {args.readme} SVG URLs to commit {args.pin_readme_ref}")
        else:
            print(f"No README.md URL change needed for {args.pin_readme_ref}")
        return 0
    tz = ZoneInfo(config["timezone"])
    now = dt.datetime.now(tz)
    uptime_str, synced_date = compute_uptime(config["birth_datetime"], config["timezone"], now=now)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if args.offline:
        stats: dict[str, object] = {
            "repos": 0,
            "stars": 0,
            "commits": 0,
            "current_streak": 0,
            "best_streak": 0,
            "languages": [],
        }
    else:
        stats = fetch_github_stats(
            config["github_username"],
            today=now.date(),
            exclude_languages=config.get("exclude_languages", ["HTML", "CSS"]),
            max_languages=int(config.get("max_languages", 5)),
            token=token,
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for theme_key in ("dark", "light"):
        svg_text = render_svg(theme_key, config, uptime_str, synced_date, stats)
        out_path = args.out_dir / f"neofetch-{theme_key}.svg"
        out_path.write_text(svg_text, encoding="utf-8")
        print(f"Wrote {out_path} ({len(svg_text):,} bytes)")

    print(f"Uptime: {uptime_str} | Synced: {synced_date} | Stats: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
