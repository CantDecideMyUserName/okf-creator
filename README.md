# okf-creator

A tiny, zero-dependency toolkit for authoring and maintaining **Open Knowledge
Format (OKF v0.1)** knowledge bundles — agent-readable knowledge bases that are
just a folder of markdown files with YAML frontmatter. No server, no database,
no SDK. A bundle is a directory (ideally a git repo); that *is* the hosting.

Ships as a [Claude Code](https://docs.claude.com/en/docs/claude-code) **skill**
(`SKILL.md` + references), but the CLI (`scripts/okf.py`) is plain Python 3 and
works on its own from any shell.

## What is OKF?

OKF stores knowledge as a tree of markdown **concepts**, one file each, with a
short YAML frontmatter block for metadata. It's designed to be readable by
humans, parseable by agents, diffable in git, and portable across tools.

- **Bundle** — a directory tree of concept docs; the unit of distribution.
- **Concept** — one unit of knowledge = one markdown file (a table, an API, a
  metric, a playbook, an idea).
- **Reserved files** — `index.md` (directory listing) and `log.md` (changelog).
- **Conformance is deliberately permissive** — strict where it matters (every
  concept needs a `type`), tolerant everywhere else (unknown types, extra keys,
  and broken links never reject a bundle).

Format spec condensed in [`references/spec.md`](references/spec.md); copy-paste
starters in [`references/templates.md`](references/templates.md).

## Why this exists

Knowledge bases for agents usually mean a vector DB and an ingestion pipeline.
OKF is the opposite bet: plain markdown in git. You get history, attribution,
diffs, and code review for free, and any agent can orient itself by reading one
`index.md` instead of crawling the whole tree. This toolkit just automates the
fiddly, error-prone parts — scaffolding, index generation, timestamping, and
conformance checking — so the bundle stays consistent as it grows.

## Install

The CLI needs nothing but Python 3 (stdlib only):

```bash
git clone git@github.com:CantDecideMyUserName/okf-creator.git
python3 okf-creator/scripts/okf.py --help
```

To use it as a Claude Code skill, drop the repo into your skills directory:

```bash
git clone git@github.com:CantDecideMyUserName/okf-creator.git ~/.claude/skills/okf
```

Claude will then load it automatically when you talk about knowledge bundles,
OKF, `index.md`, concept docs, or "metadata as code."

## CLI

```bash
python3 scripts/okf.py init <dir>                 # scaffold a bundle (index.md + log.md)
python3 scripts/okf.py new <bundle> <concept-id> --type "BigQuery Table" \
        [--title T] [--description D] [--tags a,b] [--resource URI]
python3 scripts/okf.py index <bundle>             # (re)generate every index.md
python3 scripts/okf.py log <bundle> [--scope sub] --kind Update --message "..."
python3 scripts/okf.py stamp <file>...            # set timestamp: to now (UTC)
python3 scripts/okf.py validate <bundle>          # conformance + broken-link report
python3 scripts/okf.py tags <bundle> [--tag T]    # browse concepts by tag
python3 scripts/okf.py show <bundle> <concept-id> # print a concept + its links
```

`concept-id` is the path within the bundle without `.md` (e.g. `tables/orders`).

The first six commands **produce** bundles; `tags` and `show` **consume** them
(OKF is a producer *and* consumer format). `tags` synthesizes a tag-browsing
view at read time, as the spec invites; `show` prints a concept with the status
of every concept it links to.

### Quick example

```bash
python3 scripts/okf.py init my_kb
python3 scripts/okf.py new my_kb tables/orders --type "BigQuery Table" \
        --description "One row per completed order." --tags sales,orders
python3 scripts/okf.py index my_kb        # build the listings
python3 scripts/okf.py validate my_kb     # -> 0 error(s), 0 warning(s)
python3 scripts/okf.py tags my_kb         # -> orders (1), sales (1), ...
```

A complete worked bundle built by this CLI lives in
[`examples/sample-kb/`](examples/sample-kb/) — open its `index.md` files to see
type-grouped listings and auto-derived subdirectory descriptions.

## Notable design choices

- **Zero dependencies, on purpose.** Stdlib-only Python so it runs anywhere with
  no install step. Frontmatter is parsed by a small built-in reader (scalars,
  inline/block lists, and `|`/`>` block scalars) rather than pulling in a YAML
  library — keeping the "runs anywhere" promise and avoiding
  environment-dependent parsing. OKF frontmatter is flat by spec; nested
  mappings raise a clear error instead of being silently mishandled.
- **Non-destructive `index`.** Generated listings live between
  `<!-- okf:auto -->` markers. Any prose you add to an `index.md` outside those
  markers is preserved across regenerations. Listings group concepts by `type`
  and give single-concept subdirectories a description, for progressive
  disclosure.
- **Soft-fail validation.** Missing `type` or unparseable frontmatter are hard
  errors; broken cross-links are warnings only (they may be not-yet-written
  knowledge), per the OKF spec.

## Tests

```bash
cd scripts && python3 test_okf.py     # 22 tests, stdlib unittest
```

## Repository layout

```
okf-creator/
├── SKILL.md               # Claude Code skill entry point + workflows
├── LICENSE                # Apache-2.0
├── references/
│   ├── spec.md            # condensed OKF v0.1 format rules
│   └── templates.md       # copy-paste concept / index / log templates
├── examples/
│   └── sample-kb/         # a worked bundle built by this CLI
└── scripts/
    ├── okf.py             # the CLI (single file, stdlib only)
    └── test_okf.py        # test suite
```

## Credits & license

Implements the **Open Knowledge Format (OKF) v0.1** spec from
[GoogleCloudPlatform/knowledge-catalog](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md).
This repo is an independent toolkit for authoring and consuming OKF bundles.

Licensed under **Apache-2.0** (matching the upstream OKF spec) — see
[`LICENSE`](LICENSE).
