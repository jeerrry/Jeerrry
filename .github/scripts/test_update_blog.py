import re
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from xml.etree import ElementTree as ET

script = run_path(str(Path(__file__).with_name("update-blog.py")))
refresh, update = script["refresh"], script["update"]
README = "intro\n<!-- blog:start -->\nold\n<!-- blog:end -->\narchive"
SERIES = "designing-data-intensive-applications"


def post(n, **fields):
    return {
        "slug": f"entry-{n}",
        "title": f"Article {n}",
        "excerpt": f"Summary {n}.",
        "tags": ["systems"],
        "series": [SERIES],
        "createdAt": 1797599730827 + n,
        **fields,
    }


def index(posts):
    return {"posts": posts, "total": len(posts)}


def parse(readme):
    block = readme.split("<!-- blog:start -->")[1].split("<!-- blog:end -->")[0]
    return ET.fromstring(
        "<block>" + re.sub(r"<(source|img|br)\b([^>]*)>", r"<\1\2/>", block) + "</block>"
    )


class BlogTest(TestCase):
    def setUp(self):
        self.posts = [post(i, pinned=i == 0) for i in range(7)]

    def test_newest_six_stable_on_reorder_ties_and_repeat(self):
        self.posts[5]["createdAt"] = self.posts[6]["createdAt"]
        files = refresh(README, index(self.posts))
        readme = files["README.md"]
        self.assertTrue(readme.startswith("intro\n<!-- blog:start -->\n"))
        self.assertTrue(readme.endswith("\n<!-- blog:end -->\narchive"))
        self.assertIn("Designing Data-Intensive Applications", readme)
        self.assertEqual(files, refresh(readme, index(self.posts[::-1])))
        links = parse(readme).findall('p[@align="center"]/a')
        self.assertEqual(
            [a.get("href").split("/")[-1] for a in links],
            [f"entry-{i}" for i in (5, 6, 4, 3, 2, 1)],
        )

    def test_each_card_has_matching_links_text_and_responsive_images(self):
        self.posts[-1].update(
            title='Paths <a> & "quotes" [x] *y*',
            excerpt="A <script> & </details>",
            tags=["a < b & c"],
        )
        files = refresh(README, index(self.posts))
        doc = parse(files["README.md"])
        self.assertIsNone(doc.find(".//script"))
        cards = doc.findall('p[@align="center"]/a')
        fallback = doc.findall("details/p")
        self.assertEqual((len(cards), len(fallback), len(files)), (6, 6, 37))
        self.assertEqual(len(doc.findall('p[@align="center"]/br')), 2)
        self.assertTrue(doc.findtext("details/summary"))
        used = set()
        for card, entry, p in zip(cards, fallback, reversed(self.posts)):
            url = "https://uzairtariq.com/blog/" + p["slug"]
            self.assertEqual(card.get("href"), url)
            link = entry.find("strong/a")
            self.assertEqual((link.get("href"), link.text), (url, p["title"]))
            self.assertIn(p["excerpt"], "".join(entry.itertext()))
            pic = card.find("picture")
            img = pic.find("img")
            self.assertEqual(img.get("alt"), p["title"] + " — Dec 18, 2026 · " + p["tags"][0])
            sources = pic.findall("source")
            self.assertEqual(
                [s.get("media") for s in sources],
                [
                    "(prefers-reduced-motion: no-preference) and (max-width: 1123px)",
                    "(prefers-reduced-motion: no-preference) and (max-width: 1263px)",
                    "(prefers-reduced-motion: no-preference)",
                    "(max-width: 1123px)",
                    "(max-width: 1263px)",
                ],
            )
            paths = [s.get("srcset") for s in sources] + [img.get("src")]
            for path, w in zip(paths, (282, 338, 410) * 2):
                self.assertTrue(path.startswith("./assets/blog/"))
                used.add(path[2:])
                svg = ET.fromstring(files[path[2:]])
                self.assertEqual(svg.get("width"), str(w))
                self.assertEqual(svg.findtext("{*}title"), p["title"])
                self.assertIn(p["excerpt"], svg.findtext("{*}desc"))
                self.assertIsNone(svg.find(".//{*}script"))
            for moving, still in zip(paths[:3], paths[3:]):
                animated_svg, static_svg = files[moving[2:]], files[still[2:]]
                self.assertIn("@keyframes", animated_svg)
                self.assertNotIn("<style>", static_svg)
                self.assertEqual(animated_svg.replace(script["MOTION"], ""), static_svg)
        self.assertEqual(used, set(files) - {"README.md"})

    def test_long_unicode_and_unbroken_titles_keep_full_accessible_text(self):
        titles = [
            "W" * 500,
            "東京の同期と合意 🚀 " * 90,
            "one two three " * 600,
            "x",
            "Über Café",
            "مرحبا بالعالم",
        ]
        posts = [post(i, title=t.strip(), tags=["." * 300]) for i, t in enumerate(titles)]
        files = refresh(README, index(posts))
        doc = parse(files.pop("README.md"))
        for entry, img, p in zip(doc.findall("details/p"), doc.findall(".//img"), posts[::-1]):
            self.assertEqual(entry.findtext("strong/a"), p["title"])
            self.assertTrue(img.get("alt").startswith(p["title"] + " —"))
        for data in files.values():
            svg = ET.fromstring(data)
            w = int(svg.get("width"))
            rows = svg.findall(".//{*}tspan")
            self.assertTrue(1 <= len(rows) <= (2 if w == 410 else 3))
            self.assertLessEqual(len(svg.findtext("{*}g/{*}g/{*}text")), 15)
            for row in rows:
                self.assertLessEqual(script["width"](row.text), {410: 28, 338: 25, 282: 22}[w])
            if len(svg.findtext("{*}title")) > 150:
                self.assertTrue(rows[-1].text.endswith("…"))

    def test_new_topic_reuses_free_artwork_without_duplicate_scenes(self):
        self.posts[-1]["tags"] = ["consensus"]
        self.posts[-2]["tags"] = ["consensus"]
        new = post(9, title="A new topic", tags=[], series=[], excerpt="")
        files = refresh(README, index(self.posts + [new]))
        block = files["README.md"]
        self.assertNotIn("Designing Data-Intensive Applications", block)
        self.assertIn("A new topic — Dec 18, 2026 · Notes", block)
        self.assertNotIn("entry-1", block)
        images = parse(block).findall(".//img")
        self.assertEqual(images[1].get("src"), "./assets/blog/sunset-410.svg")
        self.assertEqual(len({i.get("src") for i in images}), 6)

    def test_regeneration_restores_missing_file_and_skips_unchanged_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "README.md"
            path.write_bytes(README.replace("\n", "\r\n").encode())
            update(root, index(self.posts))
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
            cards = sorted(root.glob("assets/blog/*.svg"))
            original = {c: c.read_bytes() for c in cards}
            stamps = {c: c.stat().st_mtime_ns for c in cards + [path]}
            update(root, index(self.posts[::-1]))
            self.assertEqual(stamps, {c: c.stat().st_mtime_ns for c in cards + [path]})
            cards[0].unlink()
            update(root, index(self.posts))
            self.assertEqual(cards[0].read_bytes(), original[cards[0]])
            self.posts[-1]["excerpt"] = "Updated excerpt"
            update(root, index(self.posts))
            self.assertEqual(sum(c.read_bytes() != original[c] for c in cards), 6)
            self.assertIn("Updated excerpt", path.read_text(encoding="utf-8"))
            update(root, index(self.posts + [post(7)]))
            self.assertNotIn("entry-1", path.read_text(encoding="utf-8"))
            self.assertEqual(set(cards), set(root.glob("assets/blog/*.svg")))

    def test_invalid_feed_or_markers_leave_existing_files_untouched(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_bytes(README.encode())
            update(root, index(self.posts))
            before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            for bad in [
                dict(posts=self.posts, total=99),
                index(self.posts[:5]),
                index(self.posts + [self.posts[-1]]),
                *(
                    index(self.posts + [post(8, **field)])
                    for field in [
                        {"slug": "../bad"},
                        {"createdAt": True},
                        {"title": " "},
                        {"tags": "text"},
                        {"excerpt": 12},
                    ]
                ),
            ]:
                with self.assertRaises(ValueError):
                    update(root, bad)
            self.assertEqual(before, {p: p.read_bytes() for p in root.rglob("*") if p.is_file()})
        for malformed in ("", README + README, "<!-- blog:end --><!-- blog:start -->"):
            with self.assertRaises(ValueError):
                refresh(malformed, index(self.posts))


if __name__ == "__main__":
    main()
