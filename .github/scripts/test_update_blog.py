from pathlib import Path
from runpy import run_path
from unittest import TestCase, main

refresh = run_path(str(Path(__file__).with_name("update-blog.py")))["refresh"]


class LatestPostsTest(TestCase):
    def test_older_pin_and_input_order_do_not_affect_latest_three(self):
        posts = [
            {"slug": slug, "title": slug, "createdAt": date, "pinned": pin, "tags": []}
            for slug, date, pin in [
                ("older-pin", 1, True), ("second", 3, False),
                ("third", 2, False), ("newest", 4, False),
            ]
        ]
        readme = "intro\n<!-- blog:start -->\n<!-- blog:end -->\narchive"
        result = refresh(readme, {"posts": posts, "total": 4})
        expected = [f"- [{slug}](https://uzairtariq.com/blog/{slug})" for slug in ("newest", "second", "third")]
        self.assertEqual([line for line in result.splitlines() if line.startswith("- ")], expected)
        self.assertEqual(result, refresh(result, {"posts": posts[::-1], "total": 4}))


if __name__ == "__main__":
    main()
