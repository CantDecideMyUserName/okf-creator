#!/usr/bin/env python3
"""Tests for okf.py. Run: python3 test_okf.py"""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

import okf


def _run(*argv):
    """Run a command, return (exit_code, captured_stdout)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = okf.main(list(argv))
    return rc, buf.getvalue()


class TestFrontmatter(unittest.TestCase):
    def test_parse_scalars_and_lists(self):
        raw = ('type: BigQuery Table\ntitle: "Orders"\n'
               'tags: [sales, orders]\ntimestamp: 2026-05-28T00:00:00Z\n')
        meta = okf.parse_frontmatter(raw)
        self.assertEqual(meta["type"], "BigQuery Table")
        self.assertEqual(meta["title"], "Orders")
        self.assertEqual(meta["tags"], ["sales", "orders"])

    def test_parse_block_list(self):
        meta = okf.parse_frontmatter("tags:\n  - a\n  - b\ntype: X\n")
        self.assertEqual(meta["tags"], ["a", "b"])
        self.assertEqual(meta["type"], "X")

    def test_parse_block_scalar(self):
        meta = okf.parse_frontmatter(
            "type: X\nnote: |\n  line one\n  line two\nsummary: >\n  a\n  b\n")
        self.assertEqual(meta["note"], "line one\nline two")
        self.assertEqual(meta["summary"], "a b")
        self.assertEqual(meta["type"], "X")

    def test_nested_map_raises_clear_error(self):
        with self.assertRaises(ValueError):
            okf.parse_frontmatter("type: X\nowner:\n  name: A\n")

    def test_split_no_frontmatter(self):
        raw, body = okf.split_frontmatter("# Just a heading\n")
        self.assertIsNone(raw)
        self.assertIn("heading", body)

    def test_bad_line_raises(self):
        with self.assertRaises(ValueError):
            okf.parse_frontmatter("this is not yaml\n")

    def test_dump_roundtrip(self):
        meta = {"type": "Metric", "tags": ["a", "b"], "title": "X"}
        out = okf.dump_frontmatter(meta)
        raw, _ = okf.split_frontmatter(out + "body")
        self.assertEqual(okf.parse_frontmatter(raw)["tags"], ["a", "b"])


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.b = os.path.join(self.d, "bundle")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_init(self):
        okf.main(["init", self.b])
        self.assertTrue(os.path.exists(os.path.join(self.b, "index.md")))
        self.assertTrue(os.path.exists(os.path.join(self.b, "log.md")))

    def test_new_creates_concept_with_timestamp(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "tables/orders", "--type", "BigQuery Table",
                  "--description", "One row per order.", "--tags", "sales,orders"])
        path = os.path.join(self.b, "tables", "orders.md")
        self.assertTrue(os.path.exists(path))
        meta, _, _ = okf.read_doc(path)
        self.assertEqual(meta["type"], "BigQuery Table")
        self.assertEqual(meta["tags"], ["sales", "orders"])
        self.assertTrue(meta["timestamp"].endswith("Z"))

    def test_new_no_overwrite(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X"])
        self.assertEqual(okf.main(["new", self.b, "a", "--type", "X"]), 1)

    def test_index_lists_concepts_and_subdirs(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "tables/orders", "--type", "T",
                  "--description", "Orders desc"])
        okf.main(["new", self.b, "tables/customers", "--type", "T"])
        okf.main(["index", self.b])
        with open(os.path.join(self.b, "index.md")) as f:
            root = f.read()
        self.assertIn("[tables](tables/index.md)", root)
        self.assertIn('okf_version: "0.1"', root)
        with open(os.path.join(self.b, "tables", "index.md")) as f:
            sub = f.read()
        self.assertIn("## T", sub)          # grouped under the concept type
        self.assertIn("orders.md", sub)
        self.assertIn("Orders desc", sub)

    def test_tags_lists_and_filters(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X", "--tags", "sales,kpi"])
        okf.main(["new", self.b, "b", "--type", "X", "--tags", "sales"])
        _, out = _run("tags", self.b)
        self.assertIn("sales (2)", out)
        self.assertIn("kpi (1)", out)
        _, out = _run("tags", self.b, "--tag", "sales")
        self.assertIn("a.md", out)
        self.assertIn("b.md", out)

    def test_show_prints_body_and_link_status(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X"])
        with open(os.path.join(self.b, "a.md"), "a") as f:
            f.write("\nSee [b](/b.md) and [ghost](/missing.md).\n")
        okf.main(["new", self.b, "b", "--type", "X"])
        rc, out = _run("show", self.b, "a")
        self.assertEqual(rc, 0)
        self.assertIn("/b.md [ok]", out)
        self.assertIn("/missing.md [BROKEN]", out)

    def test_validate_warns_bad_log_date(self):
        okf.main(["init", self.b])
        with open(os.path.join(self.b, "log.md"), "w") as f:
            f.write("# Update Log\n\n## May 2026\n* **Update**: nope.\n")
        rc, out = _run("validate", self.b)
        self.assertEqual(rc, 0)                       # structure issue is a warning
        self.assertIn("not ISO YYYY-MM-DD", out)

    def test_index_preserves_prose_outside_markers(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X", "--description", "first"])
        okf.main(["index", self.b])
        idx = os.path.join(self.b, "index.md")
        with open(idx) as f:
            text = f.read()
        with open(idx, "w") as f:  # user appends prose after the managed block
            f.write(text + "\n## Notes\nHand-written, must survive.\n")
        okf.main(["new", self.b, "b", "--type", "X", "--description", "second"])
        okf.main(["index", self.b])  # regenerate
        with open(idx) as f:
            out = f.read()
        self.assertIn("Hand-written, must survive.", out)  # prose preserved
        self.assertIn("[B](b.md)", out)                    # listing updated
        self.assertEqual(out.count(okf.AUTO_BEGIN), 1)      # block not duplicated

    def test_log_prepends_entry(self):
        okf.main(["init", self.b])
        okf.main(["log", self.b, "--kind", "Update", "--message", "Added thing"])
        with open(os.path.join(self.b, "log.md")) as f:
            text = f.read()
        self.assertIn("Added thing", text)
        self.assertIn("**Update**", text)

    def test_stamp_updates_timestamp(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X"])
        path = os.path.join(self.b, "a.md")
        meta, _, _ = okf.read_doc(path)
        # force an old timestamp then re-stamp
        with open(path) as f:
            txt = f.read()
        txt = txt.replace(meta["timestamp"], "2000-01-01T00:00:00Z")
        with open(path, "w") as f:
            f.write(txt)
        okf.main(["stamp", path])
        meta2, _, _ = okf.read_doc(path)
        self.assertNotEqual(meta2["timestamp"], "2000-01-01T00:00:00Z")

    def test_stamp_adds_when_missing(self):
        p = os.path.join(self.d, "x.md")
        with open(p, "w") as f:
            f.write("---\ntype: X\n---\nbody\n")
        okf.main(["stamp", p])
        meta, _, _ = okf.read_doc(p)
        self.assertIn("timestamp", meta)

    def test_validate_passes_clean_bundle(self):
        okf.main(["init", self.b])
        okf.main(["new", self.b, "a", "--type", "X"])
        self.assertEqual(okf.main(["validate", self.b]), 0)

    def test_validate_flags_missing_type(self):
        okf.main(["init", self.b])
        with open(os.path.join(self.b, "bad.md"), "w") as f:
            f.write("---\ntitle: No Type\n---\nbody\n")
        self.assertEqual(okf.main(["validate", self.b]), 1)

    def test_validate_flags_missing_frontmatter(self):
        okf.main(["init", self.b])
        with open(os.path.join(self.b, "bad.md"), "w") as f:
            f.write("# no frontmatter here\n")
        self.assertEqual(okf.main(["validate", self.b]), 1)

    def test_validate_warns_broken_link_but_passes(self):
        okf.main(["init", self.b])
        with open(os.path.join(self.b, "a.md"), "w") as f:
            f.write("---\ntype: X\n---\nSee [missing](/tables/ghost.md).\n")
        # broken link is a soft warning, not a conformance error
        self.assertEqual(okf.main(["validate", self.b]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
