"""Read the public blog's rendered HTML on stdin and refresh its three README links."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class BlogCards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.posts = []
        self.href = self.field = None
        self.title = self.tag = ""
        self.awaiting_tag = False
        self.is_card = False

    def handle_starttag(self, name, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if name == "a":
            self.href = attrs.get("href")
            self.title = self.tag = ""
            self.field = None
            self.awaiting_tag = self.is_card = False
        elif self.href:
            if name == "h3" and "blog-title" in classes:
                self.is_card = True
                self.field = "title"
            elif "blog-tags" in classes:
                self.awaiting_tag = True
            elif name == "span" and self.awaiting_tag:
                self.field = "tag"
                self.awaiting_tag = False

    def handle_data(self, data):
        if self.field == "title":
            self.title += data
        elif self.field == "tag":
            self.tag += data

    def handle_endtag(self, name):
        if (name, self.field) in {("h3", "title"), ("span", "tag")}:
            self.field = None
        if name == "a":
            if self.is_card:
                self.posts.append((self.href, self.title.strip(), self.tag.strip()))
            self.href = self.field = None
            self.is_card = False


def label(value):
    # Keep Markdown and HTML delimiters in post titles and tags literal.
    return re.sub(r"[\\\[\]<>*&_`~|]", lambda m: f"&#{ord(m[0])};", value)


def refresh(readme, html):
    cards = BlogCards()
    cards.feed(html)
    cards.close()
    posts = cards.posts[:3]
    if len({href for href, _, _ in posts}) != 3:
        raise ValueError("Expected three distinct blog cards")
    lines = []
    for href, title, tag in posts:
        if not title or not re.fullmatch(r"/blog/[\w-]+/?", href, re.ASCII):
            raise ValueError("Blog card has a missing title or an unexpected link")
        prefix = f"**{label(tag[:1].upper() + tag[1:])}** · " if tag else ""
        lines.append(f"- {prefix}[{label(title)}](https://uzairtariq.com{href})")

    start, end = "<!-- blog:start -->", "<!-- blog:end -->"
    if readme.count(start) != 1 or readme.count(end) != 1 or readme.index(start) > readme.index(end):
        raise ValueError("Expected one ordered pair of blog markers in README.md")
    before, _, rest = readme.partition(start)
    after = rest.partition(end)[2]
    return before + start + "\n\n" + "\n".join(lines) + "\n\n" + end + after


if __name__ == "__main__":
    path = Path("README.md")
    original = path.read_text(encoding="utf-8")
    updated = refresh(original, sys.stdin.buffer.read().decode("utf-8"))
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="\n")
