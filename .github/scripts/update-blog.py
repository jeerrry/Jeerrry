"""Refresh the README from the public blog index, newest publication first."""

import json
import re
import sys
from pathlib import Path


def label(value):
    # Keep Markdown and HTML delimiters in post titles and tags literal.
    return re.sub(r"[\\\[\]<>*&_`~|]", lambda m: f"&#{ord(m[0])};", value)


def refresh(readme, index):
    posts = index["posts"]
    if len(posts) != index["total"] or len(posts) < 3:
        raise ValueError("Expected the complete published blog index")
    if any(type(post["createdAt"]) is not int or post["createdAt"] <= 0 for post in posts):
        raise ValueError("Blog index contains an invalid publication date")
    latest = sorted(posts, key=lambda post: (-post["createdAt"], post["slug"]))[:3]
    if len({post["slug"] for post in latest}) != 3:
        raise ValueError("Expected three distinct posts")
    lines = []
    for post in latest:
        slug, title = post["slug"], post["title"].strip()
        if not title or not re.fullmatch(r"[\w-]+", slug, re.ASCII):
            raise ValueError("Blog post has a missing title or an unexpected slug")
        tag = next(iter(post["tags"]), "")
        prefix = f"**{label(tag[:1].upper() + tag[1:])}** · " if tag else ""
        lines.append(f"- {prefix}[{label(title)}](https://uzairtariq.com/blog/{slug})")

    start, end = "<!-- blog:start -->", "<!-- blog:end -->"
    if readme.count(start) != 1 or readme.count(end) != 1 or readme.index(start) > readme.index(end):
        raise ValueError("Expected one ordered pair of blog markers in README.md")
    before, _, rest = readme.partition(start)
    after = rest.partition(end)[2]
    return before + start + "\n\n" + "\n".join(lines) + "\n\n" + end + after


if __name__ == "__main__":
    path = Path("README.md")
    original = path.read_text(encoding="utf-8")
    updated = refresh(original, json.load(sys.stdin.buffer))
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="\n")
