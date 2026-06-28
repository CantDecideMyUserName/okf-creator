# OKF v0.1 - condensed rules

Source: github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md
OKF = an open format for knowledge (metadata, context, curated insight) that is
readable by humans, parseable by agents, diffable in git, portable across tools.

## Terminology
- **Bundle** - self-contained directory tree of knowledge docs; the unit of distribution.
- **Concept** - one unit of knowledge = one markdown doc. May describe a tangible
  asset (table, API) or an abstract idea (metric, process).
- **Concept ID** - file path within bundle minus `.md` (`tables/users.md` -> `tables/users`).
- **Frontmatter** - YAML block delimited by `---` at file top. **Body** - everything after.
- **Link** - markdown link between concepts (a relationship). **Citation** - link to
  an external source backing a claim.

## Bundle structure
Directory tree of `.md` files; layout is domain-driven (producer's choice).
Distribute as: git repo (recommended - history/attribution/diffs), tarball/zip,
or a subdirectory of a larger repo.

Reserved filenames (defined meaning at any level; never use for concepts):
- `index.md` - directory listing (see below).
- `log.md` - update history (see below).
All other `.md` files are concepts.

## Concept frontmatter
**Required:** `type` - short string for routing/filtering/presentation
(e.g. `BigQuery Table`, `API Endpoint`, `Metric`, `Playbook`, `Reference`).
Not centrally registered; consumers MUST tolerate unknown types.

**Recommended (priority order):**
- `title` - display name (else derive from filename).
- `description` - one sentence; used in index/search/preview.
- `resource` - URI uniquely identifying the underlying asset (omit for abstract concepts).
- `tags` - YAML list of short strings for cross-cutting categorization.
- `timestamp` - ISO 8601 datetime of last meaningful change.

**Extensions:** producers MAY add any keys; consumers SHOULD preserve unknown
keys and SHOULD NOT reject docs with unrecognized fields.

## Concept body
Standard markdown; favor structure (headings, lists, tables, code) over prose.
No required sections. Conventional headings: `# Schema` (asset columns/fields),
`# Examples` (usage, often fenced code), `# Citations` (external sources).

## Cross-linking
- Absolute/bundle-relative (recommended): begins `/`, relative to bundle root -
  `[customers](/tables/customers.md)`. Stable across in-directory moves.
- Relative: `[neighbor](./other.md)`.
- A link A->B asserts an untyped relationship; kind is conveyed by prose.
- Consumers MUST tolerate broken links (may be not-yet-written knowledge).

## index.md (progressive disclosure)
MAY appear in any directory. Enumerates contents so a human/agent sees what
exists before opening docs. No frontmatter EXCEPT the bundle-root index.md MAY
hold `okf_version: "0.1"`. Body = sections (under headings) listing
`* [Title](url) - description`. Entries SHOULD reuse the concept's `description`.

## log.md (optional)
MAY appear at any level. Date-grouped entries, newest first. Date headings use
`## YYYY-MM-DD`. Entries are prose; leading bold word (**Update**, **Creation**,
**Deprecation**) is a convention, not a requirement.

## Citations
Claims sourced externally SHOULD be listed numbered under `# Citations`. Links
MAY be absolute URLs, bundle-relative paths, or paths into a `references/`
subdir that mirrors external material as first-class concepts.

## Conformance
A bundle conforms with v0.1 if:
1. Every non-reserved `.md` has a parseable YAML frontmatter block.
2. Every frontmatter has a non-empty `type`.
3. Reserved files (`index.md`, `log.md`) follow their structure when present.

Consumers SHOULD treat all else as soft guidance and MUST NOT reject a bundle
for: missing optional fields, unknown `type`, unknown extra keys, broken
cross-links, or missing `index.md`. (This permissiveness is intentional - keeps
OKF useful as bundles grow, refactor, and are partly agent-generated.)

## Versioning
Version `major.minor`. Minor = backward-compatible additions; major = breaking.
Bundles MAY declare the version via `okf_version: "0.1"` in the root index.md
frontmatter (the only place frontmatter is allowed in an index.md).
