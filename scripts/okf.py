#!/usr/bin/env python3
"""okf.py - Open Knowledge Format (OKF v0.1) bundle toolkit.

Single-file, stdlib-only CLI for authoring and maintaining OKF knowledge
bundles. Subcommands: init, new, index, log, stamp, validate.

A bundle is a directory tree of markdown files with YAML frontmatter.
See references/spec.md for the full format rules.
"""
import argparse
import os
import re
import sys
from datetime import datetime, timezone

RESERVED = {"index.md", "log.md"}


# --------------------------------------------------------------------------- #
# time
# --------------------------------------------------------------------------- #
def now_iso():
    """Current time as ISO 8601 UTC, e.g. 2026-06-14T05:30:00Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------- #
# frontmatter
# --------------------------------------------------------------------------- #
FM_RE = re.compile(r"^---\s*\n(.*?\n)---\s*\n?(.*)$", re.DOTALL)


def split_frontmatter(text):
    """Return (raw_fm_text_or_None, body). raw_fm_text excludes the --- fences."""
    m = FM_RE.match(text)
    if not m:
        return None, text
    return m.group(1), m.group(2)


def _strip_quotes(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def parse_frontmatter(raw):
    """Minimal YAML-frontmatter parser. Handles scalars, inline lists
    ([a, b]), block lists (- item), and block scalars (| literal, > folded).
    OKF frontmatter is flat: nested mappings are unsupported and raise with a
    clear message. Sufficient for OKF fields and most producer keys. Returns
    dict; raises ValueError on unparseable structure."""
    meta, lines, i = {}, raw.split("\n"), 0
    key_re = re.compile(r"^([A-Za-z0-9_][\w.-]*):\s*(.*)$")
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = key_re.match(line)
        if not m:
            hint = (" (nested mappings are unsupported; OKF frontmatter is flat)"
                    if line[:1] in " \t" else "")
            raise ValueError("unparseable frontmatter line: %r%s" % (line, hint))
        key, val = m.group(1), m.group(2).strip()
        if val == "":
            # peek for a block list (- item)
            items, j = [], i + 1
            while j < len(lines):
                nxt = lines[j]
                if nxt.strip().startswith("- "):
                    items.append(_strip_quotes(nxt.strip()[2:]))
                    j += 1
                elif not nxt.strip():
                    j += 1
                else:
                    break
            meta[key] = items if items else None
            i = j if items else i + 1
        elif val in ("|", "|-", "|+", ">", ">-", ">+"):
            # block scalar: gather the more-indented lines that follow
            fold, blk, j, indent = val[0] == ">", [], i + 1, None
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    blk.append("")
                    j += 1
                    continue
                cur = len(nxt) - len(nxt.lstrip())
                if indent is None:
                    indent = cur
                if cur < indent:
                    break
                blk.append(nxt[indent:].rstrip())
                j += 1
            while blk and blk[-1] == "":
                blk.pop()
            meta[key] = " ".join(s for s in blk if s) if fold else "\n".join(blk)
            i = j
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            meta[key] = [_strip_quotes(x) for x in inner.split(",")] if inner else []
            i += 1
        else:
            meta[key] = _strip_quotes(val)
            i += 1
    return meta


def read_doc(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    raw, body = split_frontmatter(text)
    meta = parse_frontmatter(raw) if raw is not None else None
    return meta, body, text


def dump_frontmatter(meta):
    """Serialize a dict to a frontmatter block (with --- fences)."""
    out = ["---"]
    for k, v in meta.items():
        if v is None:
            out.append("%s:" % k)
        elif isinstance(v, (list, tuple)):
            out.append("%s: [%s]" % (k, ", ".join(str(x) for x in v)))
        else:
            out.append("%s: %s" % (k, v))
    out.append("---")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def concept_title(meta, path):
    if meta and meta.get("title"):
        return meta["title"]
    name = os.path.splitext(os.path.basename(path))[0]
    return name.replace("-", " ").replace("_", " ").title()


def iter_concepts(directory):
    """Yield concept .md filenames (non-reserved) directly in directory."""
    for name in sorted(os.listdir(directory)):
        if name.endswith(".md") and name not in RESERVED:
            yield name


def iter_subdirs(directory):
    for name in sorted(os.listdir(directory)):
        p = os.path.join(directory, name)
        if os.path.isdir(p) and not name.startswith("."):
            yield name


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_init(args):
    root = args.dir
    os.makedirs(root, exist_ok=True)
    idx = os.path.join(root, "index.md")
    if not os.path.exists(idx):
        title = os.path.basename(os.path.abspath(root))
        with open(idx, "w", encoding="utf-8") as f:
            f.write('---\nokf_version: "0.1"\n---\n# %s - Index\n\n'
                    "_Run `okf.py index .` to populate this listing._\n" % title)
    logf = os.path.join(root, "log.md")
    if not os.path.exists(logf):
        with open(logf, "w", encoding="utf-8") as f:
            f.write("# Update Log\n\n## %s\n* **Initialization**: Created bundle.\n"
                    % today_iso())
    print("Initialized OKF bundle at %s" % root)
    return 0


def cmd_new(args):
    bundle = args.bundle
    cid = args.concept_id[:-3] if args.concept_id.endswith(".md") else args.concept_id
    path = os.path.join(bundle, cid + ".md")
    if os.path.exists(path) and not args.force:
        print("ERROR: %s already exists (use --force)" % path, file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    meta = {"type": args.type}
    meta["title"] = args.title or os.path.basename(cid).replace("-", " ").title()
    if args.description:
        meta["description"] = args.description
    if args.resource:
        meta["resource"] = args.resource
    if args.tags:
        meta["tags"] = [t.strip() for t in args.tags.split(",") if t.strip()]
    meta["timestamp"] = now_iso()
    with open(path, "w", encoding="utf-8") as f:
        f.write(dump_frontmatter(meta))
        f.write("\n# %s\n\n_TODO: write the concept body._\n" % meta["title"])
    print("Created concept %s (%s)" % (cid, path))
    return 0


AUTO_BEGIN = "<!-- okf:auto - regenerated by `okf.py index`; edits between the markers are overwritten -->"
AUTO_END = "<!-- /okf:auto - put custom prose OUTSIDE these markers to keep it -->"


def _managed_split(text):
    """Return (preamble, postamble) around the auto block, or (None, None)."""
    b = text.find("<!-- okf:auto")
    e = text.find("<!-- /okf:auto")
    if b == -1 or e == -1 or e < b:
        return None, None
    line_end = text.find("\n", e)
    post = text[line_end + 1:] if line_end != -1 else ""
    return text[:b], post


def _subdir_description(directory, sub):
    """Best-effort subdir description: prefer a concept named like the subdir,
    else the subdir's sole concept. Empty if neither applies (deterministic)."""
    subpath = os.path.join(directory, sub)
    same = os.path.join(subpath, sub + ".md")
    if os.path.exists(same):
        return (read_doc(same)[0] or {}).get("description", "")
    concepts = list(iter_concepts(subpath))
    if len(concepts) == 1:
        return (read_doc(os.path.join(subpath, concepts[0]))[0] or {}).get("description", "")
    return ""


def _build_listing(directory):
    """The auto-managed body: subdirectory and concept listings. Concepts are
    grouped under their `type` as a heading for progressive disclosure."""
    lines = []
    subs = list(iter_subdirs(directory))
    if subs:
        lines.append("## Subdirectories\n")
        for s in subs:
            entry = "* [%s](%s/index.md)" % (s, s)
            desc = _subdir_description(directory, s)
            if desc:
                entry += " - %s" % desc
            lines.append(entry)
        lines.append("")
    groups = {}
    for name in iter_concepts(directory):
        meta, _, _ = read_doc(os.path.join(directory, name))
        groups.setdefault((meta or {}).get("type") or "Concepts", []).append(
            (concept_title(meta, name), name, (meta or {}).get("description", "")))
    for typ in sorted(groups):
        lines.append("## %s\n" % typ)
        for title, name, desc in groups[typ]:
            entry = "* [%s](%s)" % (title, name)
            if desc:
                entry += " - %s" % desc
            lines.append(entry)
        lines.append("")
    return "\n".join(lines).rstrip() or "_No concepts yet._"


def _default_preamble(directory, is_root, existing):
    """Scaffold for an index that has no auto markers yet (fresh or legacy)."""
    if is_root:
        ver = "0.1"
        raw = split_frontmatter(existing)[0] if existing else None
        if raw:
            try:
                m = parse_frontmatter(raw)
                if m.get("okf_version"):
                    ver = m["okf_version"]
            except ValueError:
                pass
        title = os.path.basename(os.path.abspath(directory))
        return '---\nokf_version: "%s"\n---\n# %s - Index\n' % (ver, title)
    title = os.path.basename(directory).replace("-", " ").replace("_", " ").title()
    return "# %s - Index\n" % title


def _write_index(directory, is_root):
    path = os.path.join(directory, "index.md")
    existing = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            existing = f.read()
    pre, post = _managed_split(existing)
    if pre is None:  # no markers yet: fresh bundle, init placeholder, or legacy file
        pre, post = _default_preamble(directory, is_root, existing), ""
    out = (pre.rstrip("\n") + "\n\n" + AUTO_BEGIN + "\n"
           + _build_listing(directory) + "\n" + AUTO_END + "\n")
    post = post.strip("\n")
    if post:
        out += "\n" + post + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)


def cmd_index(args):
    bundle = args.bundle
    count = 0
    for dirpath, dirnames, _ in os.walk(bundle):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        is_root = os.path.abspath(dirpath) == os.path.abspath(bundle)
        if not is_root and not (list(iter_concepts(dirpath)) or list(iter_subdirs(dirpath))):
            continue
        _write_index(dirpath, is_root)
        count += 1
    print("Regenerated %d index.md file(s)" % count)
    return 0


def cmd_log(args):
    scope = os.path.join(args.bundle, args.scope) if args.scope else args.bundle
    logf = os.path.join(scope, "log.md")
    entry = "* **%s**: %s" % (args.kind, args.message)
    today = today_iso()
    if os.path.exists(logf):
        with open(logf, encoding="utf-8") as f:
            text = f.read()
    else:
        text = "# Update Log\n"
    head = "## %s" % today
    if head in text:
        text = text.replace(head + "\n", head + "\n" + entry + "\n", 1)
    else:
        # insert new date block right after the H1
        m = re.match(r"(#[^\n]*\n)(.*)", text, re.DOTALL)
        if m:
            text = m.group(1) + "\n" + head + "\n" + entry + "\n" + m.group(2)
        else:
            text = "# Update Log\n\n" + head + "\n" + entry + "\n"
    with open(logf, "w", encoding="utf-8") as f:
        f.write(text)
    print("Logged to %s" % logf)
    return 0


def cmd_stamp(args):
    ts = now_iso()
    for path in args.files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        raw, body = split_frontmatter(text)
        if raw is None:
            print("SKIP (no frontmatter): %s" % path, file=sys.stderr)
            continue
        if re.search(r"^timestamp:.*$", raw, re.MULTILINE):
            raw = re.sub(r"^timestamp:.*$", "timestamp: %s" % ts, raw, count=1,
                         flags=re.MULTILINE)
        else:
            raw = raw.rstrip("\n") + "\ntimestamp: %s\n" % ts
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + raw + "---\n" + body)
        print("Stamped %s -> %s" % (path, ts))
    return 0


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _check_links(bundle, path, body, warnings):
    base = os.path.dirname(path)
    for target in LINK_RE.findall(body):
        t = target.split("#")[0].strip()
        if not t or "://" in t or t.startswith(("mailto:", "tel:")):
            continue
        if t.startswith("/"):
            resolved = os.path.join(bundle, t.lstrip("/"))
        else:
            resolved = os.path.join(base, t)
        if t.endswith("/"):
            ok = os.path.isdir(resolved)
        else:
            ok = os.path.exists(resolved)
        if not ok:
            rel = os.path.relpath(path, bundle)
            warnings.append("broken link in %s -> %s" % (rel, target))


def cmd_validate(args):
    bundle = args.bundle
    errors, warnings = [], []
    for dirpath, dirnames, filenames in os.walk(bundle):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, bundle)
            try:
                meta, body, _ = read_doc(path)
            except ValueError as e:
                errors.append("%s: %s" % (rel, e))
                continue
            if name in RESERVED:
                # §9.3: reserved files must follow their structure when present
                if name == "index.md":
                    is_root_idx = os.path.abspath(dirpath) == os.path.abspath(bundle)
                    allowed = {"okf_version"} if is_root_idx else set()
                    extra = sorted(set(meta) - allowed) if meta else []
                    if extra:
                        warnings.append("%s: index.md should not carry frontmatter "
                                        "keys: %s" % (rel, ", ".join(extra)))
                elif name == "log.md":
                    for ln in body.splitlines():
                        if ln.startswith("## ") and not \
                                re.match(r"## \d{4}-\d{2}-\d{2}\s*$", ln):
                            warnings.append("%s: log date heading is not ISO "
                                            "YYYY-MM-DD: %r" % (rel, ln.strip()))
                continue
            if meta is None:
                errors.append("%s: missing YAML frontmatter" % rel)
                continue
            if not meta.get("type"):
                errors.append("%s: missing required 'type' field" % rel)
            _check_links(bundle, path, body, warnings)

    for w in warnings:
        print("WARN  %s" % w)
    for e in errors:
        print("ERROR %s" % e)
    print("\n%d error(s), %d warning(s)" % (len(errors), len(warnings)))
    return 1 if errors else 0


def cmd_tags(args):
    """Consumption helper: browse concepts by tag (spec §3.1 synthesizes a tag
    view at read time). No args -> every tag + count; --tag T -> concepts in T."""
    bundle, idx = args.bundle, {}
    for dirpath, dirnames, filenames in os.walk(bundle):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if not name.endswith(".md") or name in RESERVED:
                continue
            path = os.path.join(dirpath, name)
            try:
                meta, _, _ = read_doc(path)
            except ValueError:
                continue
            for t in (meta or {}).get("tags") or []:
                idx.setdefault(t, []).append(
                    (concept_title(meta, name), os.path.relpath(path, bundle)))
    if args.tag:
        items = sorted(idx.get(args.tag, []))
        print("# %s (%d)" % (args.tag, len(items)))
        for title, rel in items:
            print("* %s - %s" % (title, rel))
    else:
        for t in sorted(idx):
            print("%s (%d)" % (t, len(idx[t])))
    return 0


def cmd_show(args):
    """Consumption helper: print a concept and its linked neighbors."""
    bundle = args.bundle
    cid = args.concept_id[:-3] if args.concept_id.endswith(".md") else args.concept_id
    path = os.path.join(bundle, cid + ".md")
    if not os.path.exists(path):
        print("ERROR: no such concept: %s" % path, file=sys.stderr)
        return 1
    meta, body, _ = read_doc(path)
    print("# %s" % concept_title(meta, path))
    for k in ("type", "description", "resource"):
        if meta and meta.get(k):
            print("%s: %s" % (k, meta[k]))
    if meta and meta.get("tags"):
        print("tags: %s" % ", ".join(meta["tags"]))
    print("\n" + body.strip())
    neighbors, base = [], os.path.dirname(path)
    for target in LINK_RE.findall(body):
        t = target.split("#")[0].strip()
        if not t or "://" in t or t.startswith(("mailto:", "tel:")):
            continue
        resolved = (os.path.join(bundle, t.lstrip("/")) if t.startswith("/")
                    else os.path.join(base, t))
        ok = os.path.isdir(resolved) if t.endswith("/") else os.path.exists(resolved)
        neighbors.append((t, "ok" if ok else "BROKEN"))
    if neighbors:
        print("\n## Linked concepts")
        for t, status in neighbors:
            print("* %s [%s]" % (t, status))
    return 0


# --------------------------------------------------------------------------- #
# cli
# --------------------------------------------------------------------------- #
def main(argv=None):
    p = argparse.ArgumentParser(prog="okf.py", description="OKF v0.1 bundle toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="initialize a new bundle")
    s.add_argument("dir")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("new", help="create a concept document")
    s.add_argument("bundle")
    s.add_argument("concept_id", help="path within bundle, e.g. tables/orders")
    s.add_argument("--type", required=True)
    s.add_argument("--title")
    s.add_argument("--description")
    s.add_argument("--resource")
    s.add_argument("--tags", help="comma-separated")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("index", help="regenerate all index.md files")
    s.add_argument("bundle")
    s.set_defaults(func=cmd_index)

    s = sub.add_parser("log", help="prepend a dated entry to log.md")
    s.add_argument("bundle")
    s.add_argument("--scope", help="subdirectory whose log.md to update")
    s.add_argument("--kind", default="Update")
    s.add_argument("--message", required=True)
    s.set_defaults(func=cmd_log)

    s = sub.add_parser("stamp", help="set timestamp frontmatter to now")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_stamp)

    s = sub.add_parser("validate", help="check conformance and links")
    s.add_argument("bundle")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("tags", help="browse concepts by tag")
    s.add_argument("bundle")
    s.add_argument("--tag", help="list concepts carrying this tag")
    s.set_defaults(func=cmd_tags)

    s = sub.add_parser("show", help="print a concept and its linked neighbors")
    s.add_argument("bundle")
    s.add_argument("concept_id", help="path within bundle, e.g. tables/orders")
    s.set_defaults(func=cmd_show)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
