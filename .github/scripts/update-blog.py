"""Regenerate the profile's linked blog cards and text alternative from the public index."""

import json
import re
import sys
from datetime import datetime, timezone, timedelta
from html import escape
from itertools import combinations
from pathlib import Path
from unicodedata import combining, east_asian_width
from xml.etree import ElementTree

from blog_scenes import MOTION, scene

# Each landscape owns three fixed files. Moving a post need not rewrite its images.
THEMES = (
    ("sunset", "consensus", "#ffb887"),
    ("lighthouse", "linearizability", "#86e6dc"),
    ("mountains", "quorums", "#dbb3ff"),
    ("clock", "logical clocks", "#ffa79f"),
    ("bridge", "fault tolerance", "#97ecc5"),
    ("city", "serializability", "#ffd48d"),
)
# Width -> card height, title size, left inset, metadata size, art scale, right inset.
SIZES = {
    282: (116, 16.5, 13, 12, 0.54, 51),
    338: (123, 17.5, 16, 12.5, 0.58, 56),
    410: (112, 18.5, 19, 13, 0.54, 69),
}
PKT = timezone(timedelta(hours=5))
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def width(text):
    """Estimate half-em units. Leave some room for differing SVG font fallbacks."""
    total = 0
    for c in text:
        if combining(c):
            continue
        if east_asian_width(c) in "WF" or c in "WM@…":
            total += 2
        elif c in " iIltrf:.,'!":
            total += 0.55
        elif c.isupper():
            total += 1.4
        else:
            total += 1
    return total


def shorten(text, limit):
    if width(text) <= limit:
        return text
    prefix = text[: int(limit * 2)]
    while prefix and width(prefix) > limit - 2:
        prefix = prefix[:-1]
    return prefix.rstrip() + "…"


def title_lines(title, count, limit):
    # Bound the search even for huge input. The full title remains in alt and text.
    title = shorten(title, count * limit)
    words = title.split()
    if width(title) <= limit:
        return [title]

    def score(lines):
        widths = [width(line) for line in lines]
        return (
            max(widths)
            + 0.14 * (max(widths) - min(widths))
            + sum(2 for line in lines if line.endswith((" the", " in", " Is")))
        )

    splits = (
        [" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))]
        for cuts in combinations(range(1, len(words)), count - 1)
    )
    rows = min(splits, key=score, default=words)
    if all(width(line) <= limit for line in rows):
        return rows
    # When words cannot be balanced, show a continuous prefix, including long tokens.
    rows = []
    for _ in range(count - 1):
        if width(title) <= limit:
            break
        end = len(shorten(title, limit)) - 1
        cut = title.rfind(" ", 0, end + 1)
        cut = cut if cut > 0 else end
        rows.append(title[:cut])
        title = title[cut:].lstrip()
    return rows + [shorten(title, limit)]


def draw(title, description, tag, date, i, artwork, w):
    h, size, x, meta, scale, offset = SIZES[w]
    large = w == 410
    accent = THEMES[i][2]
    rows = title_lines(title, 2 if large else 3, {410: 28, 338: 25, 282: 22}[w])
    lines = "".join(
        f'<tspan x="{x}" y="{(61 if large else 50) + j * (24 if large else 21)}">{escape(t)}</tspan>'
        for j, t in enumerate(rows)
    )
    date_short = date if large else date[:-6] + " ’" + date[-2:]
    label = tag.upper()

    def cells_used(s):
        return sum(2 if east_asian_width(c) in "WF" else 1 for c in s)

    if cells_used(label) > 15:
        label = label[:14]
        while cells_used(label) > 14:
            label = label[:-1]
        label += "…"
    cells = cells_used(label)
    date_x = x + cells * (0.60 * meta + 0.4) + 8
    artx = round(w - offset - scale * 278) - (8 if i == 2 else 0)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h + 8}" viewBox="0 0 {w} {h + 8}">
    <title>{escape(title)}</title><desc>{escape(description)}</desc>
    <defs><clipPath id="edge"><rect x="3" y="0" width="{w - 6}" height="{h}" rx="11"/></clipPath>
    <linearGradient id="shade"><stop offset="{53 if large else 51}%" stop-color="#101324"/><stop offset="{67 if large else 69}%" stop-color="#101324" stop-opacity=".88"/><stop offset="87%" stop-color="#101324" stop-opacity="0"/></linearGradient></defs>
    <g clip-path="url(#edge)">
    <rect width="{w}" height="{h}" fill="#101324"/>
    <g transform="translate({artx},0) scale({scale})">{artwork}</g>
    <rect width="{w}" height="{h}" fill="url(#shade)"/>
    <g font-family="Consolas, Liberation Mono, monospace" font-size="{meta}" letter-spacing=".4">
    <text x="{x}" y="{29 if large else 24}" font-weight="bold" fill="{accent}">{escape(label)}</text>
    <text x="{date_x:.1f}" y="{29 if large else 24}" fill="#cad0df">/ {date_short.upper()}</text></g>
    <text font-family="Georgia, Times New Roman, Liberation Serif, serif" font-size="{size}" letter-spacing="-.25" fill="#fffaf2">{lines}</text>
    <path d="M{w - 27} 14h10v10m0 -10-11 11" fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"/>
    </g><rect x="3.5" y=".5" width="{w - 7}" height="{h - 1}" rx="11" fill="none" stroke="#ffffff" stroke-opacity=".14"/></svg>'''


def select_posts(index):
    posts = index["posts"]
    count = len(THEMES)
    if not isinstance(posts, list) or len(posts) != index["total"] or len(posts) < count:
        raise ValueError("Expected the complete published blog index")
    for p in posts:
        if type(p.get("createdAt")) is not int or p["createdAt"] <= 0:
            raise ValueError("Blog index contains an invalid publication date")
        if not isinstance(p.get("slug"), str) or not re.fullmatch(r"[\w-]+", p["slug"], re.ASCII):
            raise ValueError("Unexpected post slug")
    latest = sorted(posts, key=lambda p: (-p["createdAt"], p["slug"]))[:count]
    if len({p["slug"] for p in latest}) != count:
        raise ValueError("Expected six distinct posts")
    for p in latest:
        if not isinstance(p.get("title"), str) or not p["title"].strip():
            raise ValueError("Missing post title")
        for field in ("tags", "series"):
            values = p.get(field, [])
            if not isinstance(values, list) or not all(isinstance(t, str) for t in values):
                raise ValueError(f"Invalid {field}")
        if not isinstance(p.get("excerpt", ""), str):
            raise ValueError("Invalid excerpt")
    return latest


def assign_scenes(posts):
    # Reserve tag matches first so a new topic cannot take another post's scene.
    free = list(range(len(THEMES)))
    assigned = {}
    for post in posts:
        tags = {tag.strip().casefold() for tag in post.get("tags", [])}
        for i in free:
            if THEMES[i][1] in tags:
                assigned[post["slug"]] = i
                free.remove(i)
                break
    for post in posts:
        if post["slug"] not in assigned:
            assigned[post["slug"]] = free.pop(0)
    return assigned


def refresh(readme, index):
    start, end = "<!-- blog:start -->", "<!-- blog:end -->"
    if (
        readme.count(start) != 1
        or readme.count(end) != 1
        or readme.index(start) > readme.index(end)
    ):
        raise ValueError("Expected one ordered pair of blog markers in README.md")
    posts = select_posts(index)
    assigned = assign_scenes(posts)
    links, items, files = [], [], {}
    for post in posts:
        slug = post["slug"]
        i = assigned[slug]
        name, topic, _ = THEMES[i]
        tags = [" ".join(t.split()) for t in post.get("tags", []) if t.strip()]
        tag = next((t for t in tags if t.casefold() == topic), tags[0] if tags else "Notes")
        title = " ".join(post["title"].split())
        excerpt = " ".join(post.get("excerpt", "").split())
        day = datetime.fromtimestamp(post["createdAt"] / 1000, PKT)
        date = f"{MONTHS[day.month - 1]} {day.day}, {day.year}"
        metadata = f"{date} · {tag}"
        description = metadata + (" · " + excerpt if excerpt else "")
        url = "https://uzairtariq.com/blog/" + slug
        base = f"assets/blog/{name}"
        artwork = scene(i)
        # Some browsers ignore reduced motion inside an SVG loaded as an image.
        # Select motion in the document, with a still fallback at each width.
        for suffix, style in (("-motion", MOTION), ("", "")):
            for w in SIZES:
                svg = draw(title, description, tag, date, i, style + "\n" + artwork, w)
                ElementTree.fromstring(svg)
                files[f"{base}-{w}{suffix}.svg"] = svg + "\n"
        links.append(
            f'<a href="{url}"><picture>'
            f'<source media="(prefers-reduced-motion: no-preference) and (max-width: 1123px)" srcset="./{base}-282-motion.svg">'
            f'<source media="(prefers-reduced-motion: no-preference) and (max-width: 1263px)" srcset="./{base}-338-motion.svg">'
            f'<source media="(prefers-reduced-motion: no-preference)" srcset="./{base}-410-motion.svg">'
            f'<source media="(max-width: 1123px)" srcset="./{base}-282.svg">'
            f'<source media="(max-width: 1263px)" srcset="./{base}-338.svg">'
            f'<img src="./{base}-410.svg" alt="{escape(title + " — " + metadata)}"></picture></a>'
        )
        summary = "<br>" + escape(excerpt) if excerpt else ""
        items.append(
            f'<p><strong><a href="{url}">{escape(title)}</a></strong><br>{escape(metadata)}{summary}</p>'
        )

    block = []
    if all("designing-data-intensive-applications" in p.get("series", []) for p in posts):
        block.append("<p>Notes from <em>Designing Data-Intensive Applications</em></p>")
    # An ordinary space permits wrapping within each pair on narrow README columns.
    pairs = [" ".join(links[j : j + 2]) for j in range(0, len(links), 2)]
    block.append('<p align="center">' + "<br>\n".join(pairs) + "</p>")
    block.extend(["<details><summary>Text links and excerpts</summary>", *items, "</details>"])
    before, _, rest = readme.partition(start)
    after = rest.partition(end)[2]
    generated = "\n\n" + "\n".join(block) + "\n\n"
    if "\r\n" in before:
        generated = generated.replace("\n", "\r\n")
    files["README.md"] = before + start + generated + end + after
    return files


def update(root, index):
    readme = (root / "README.md").read_bytes().decode("utf-8")
    # Validate and render everything before touching the checkout.
    files = refresh(readme, index)
    for name, content in files.items():
        path = root / name
        data = content.encode("utf-8")
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


if __name__ == "__main__":
    update(Path.cwd(), json.load(sys.stdin.buffer))
