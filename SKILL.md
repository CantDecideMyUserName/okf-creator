---
name: okf
description: "Initialize and maintain Open Knowledge Format (OKF v0.1) knowledge bundles - a directory of markdown files with YAML frontmatter for agent-readable knowledge bases. Use when the user wants to create a knowledge base or knowledge bundle, structure project knowledge for AI agents, author OKF concept documents, auto-generate or refresh an index.md listing, maintain a log.md changelog, keep frontmatter timestamps fresh, cross-link concepts, or validate a bundle for OKF conformance. Triggers on OKF, knowledge bundle, knowledge base for agents, index.md, concept doc, or metadata as code."
version: 0.1.0
---

# OKF - Open Knowledge Format toolkit

OKF stores knowledge as a directory tree of markdown files with YAML
frontmatter. No server, no database, no SDK - a bundle is just a folder
(ideally a git repo). This skill authors and maintains bundles via a
deterministic CLI plus authoring conventions.

Full format rules: `references/spec.md`. Copy-paste templates: `references/templates.md`.

## The CLI (use it; do not hand-edit what a command can do)

`scripts/okf.py` is stdlib-only Python 3 (no install). All commands:

```bash
python3 scripts/okf.py init <dir>                 # scaffold a bundle (index.md + log.md)
python3 scripts/okf.py new <bundle> <concept-id> --type "BigQuery Table" \
        [--title T] [--description D] [--tags a,b] [--resource URI]  # create a concept
python3 scripts/okf.py index <bundle>             # (re)generate every index.md
python3 scripts/okf.py log <bundle> [--scope sub] --kind Update --message "..."
python3 scripts/okf.py stamp <file>...            # set timestamp: to now (UTC)
python3 scripts/okf.py validate <bundle>          # conformance + broken-link report
python3 scripts/okf.py tags <bundle> [--tag T]    # browse concepts by tag (consumption)
python3 scripts/okf.py show <bundle> <concept-id> # print a concept + its linked neighbors
```

`index` groups concepts under their `type` as a heading and gives
single-concept subdirectories a description, for progressive disclosure.
`tags`/`show` are read-side helpers (a bundle is producer *and* consumer).

`concept-id` is the path within the bundle without `.md` (e.g. `tables/orders`).
Reserved filenames: `index.md`, `log.md` - never use them for concepts.

## Core workflows

**Start a knowledge base.** Run `init`. Pick a domain-shaped directory layout
(e.g. `tables/`, `playbooks/`, `references/`). Place the bundle in a git repo -
that IS the "hosting"; nothing needs a server.

**Add knowledge.** Run `new` for each concept, then write the body in markdown.
Required frontmatter is only `type`. Favor structured markdown (headings, tables,
fenced code) over prose - it aids both humans and agent retrieval. Conventional
body headings: `# Schema`, `# Examples`, `# Citations`. See `references/templates.md`.

**Cross-link.** Link concepts with bundle-relative paths: `[customers](/tables/customers.md)`.
Prefer leading-`/` (bundle-root) links - they survive file moves.

**Keep it discoverable & fresh (the two highest-value habits):**
- After adding/renaming/moving concepts, run `index` to refresh listings. The
  index is what lets an agent orient in one read instead of crawling everything.
  `index` only rewrites the region between `<!-- okf:auto -->` markers; any prose
  you add outside them is preserved across regenerations.
- After meaningfully editing a concept, `stamp` it so timestamps signal currency.
  Stale-but-undated knowledge actively misleads agents.
- Record notable changes with `log` so history is legible.

**Verify before claiming done.** Always run `validate` after a batch of edits.
Errors (missing frontmatter / missing `type`) are conformance failures and must
be fixed. Broken links are warnings only - per spec they may be not-yet-written
knowledge; report them, do not "fix" by deleting the link.

## Conformance (what validate enforces)

A bundle conforms if: every non-reserved `.md` has parseable YAML frontmatter,
every frontmatter has a non-empty `type`, and reserved files keep their shape.
Consumers must tolerate unknown types, extra keys, missing optional fields, and
broken links - never reject a bundle for those. Detail: `references/spec.md`.

## Tests

`python3 scripts/test_okf.py` (22 tests, stdlib `unittest`). Run after editing
`okf.py`. A worked example bundle (built by this CLI) lives in `examples/`.
