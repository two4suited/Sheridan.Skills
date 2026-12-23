---
name: adr
description: Create, list, supersede and maintain Architecture Decision Records using the MADR (Markdown Architectural Decision Records) format, in the repository's existing ADR folder or docs/decisions. Use when asked to write, record, document, add, update, deprecate or supersede an ADR or architecture decision, or when a significant technical choice (framework, database, auth, hosting, API style) is being made and should be captured.
---

# Architecture Decision Records (MADR)

Record decisions in [MADR](https://adr.github.io/madr/) format, one Markdown file per decision, stored with the code. Writing the file is a normal repo change; show the draft and get the user's OK on the **decision itself** before marking it `accepted`, since the user owns the decision.

## 1. Locate the ADR directory

- Read `CLAUDE.md` / `AGENTS.md` first: they may name the folder.
- Search for existing records, from the repository root: `git ls-files | grep -Ei "(decisions|adrs?)/(adr-)?[0-9]{3,4}-"`. They can be anywhere, such as inside a docs site (`docs/src/content/docs/reference/decisions/`).
- If that finds nothing, look for an empty or differently named set in `docs/decisions/`, `docs/adr/`, `docs/adrs/`, `doc/adr/`, `adr/`.
- Only when there is none anywhere, create `docs/decisions/` (MADR's default).
- In an existing folder, match its naming, numbering, front matter and layout, and check for a `template.md` or `README.md` there. Local conventions win over this skill.
- **Inside a docs site** (Starlight, Docusaurus and the like), keep the front matter the site requires alongside the MADR fields. Starlight fails the build without `title`, and shows it as the page heading, so leave out the `# ` heading. Link between records the way other pages of the site do, not by relative `.md` path. Build the site, then check the links: a passing build doesn't prove they work.

## 2. File naming

`NNNN-title-with-dashes.md`: four-digit sequential number, lowercase, imperative or descriptive short title (`0007-use-postgresql-for-persistence.md`). Next number = highest existing + 1. Never renumber or reuse numbers.

## 3. Template (MADR 4.x)

```markdown
---
status: "proposed"
date: YYYY-MM-DD
decision-makers: <names or roles>
consulted: <optional>
informed: <optional>
---

# <Short title: problem and chosen solution>

## Context and Problem Statement

<2-3 sentences or a question describing the situation and the problem>

## Decision Drivers

* <driver, e.g. a force or concern>
* <driver>

## Considered Options

* <option 1>
* <option 2>
* <option 3>

## Decision Outcome

Chosen option: "<option 1>", because <justification: meets key drivers, best trade-off>.

### Consequences

* Good, because <positive consequence>
* Bad, because <negative consequence, e.g. a compromise or follow-up work>

### Confirmation

<optional: how compliance will be verified, e.g. tests, review checklist, fitness function>

## Pros and Cons of the Options

### <option 1>

* Good, because <argument>
* Neutral, because <argument>
* Bad, because <argument>

### <option 2>

* Good, because <argument>
* Bad, because <argument>

## More Information

<optional: links to issues, PRs, docs, related ADRs, when to revisit>
```

Omit optional sections (`consulted`, `informed`, `Confirmation`, `More Information`, driver lists) rather than leaving them empty. For small decisions, MADR's minimal form (Context, Considered Options, Decision Outcome) is fine.

## 4. Writing a new ADR

1. Gather facts from the code, existing ADRs and the user's request; don't invent drivers or options. Ask only for what you can't determine (the decision itself, constraints, who decides).
2. Record at least two real options, including the status quo or "do nothing" where relevant. Honest `Bad, because` entries matter more than a long list.
3. Set `status: "proposed"` and today's date. Use `accepted` only once the user confirms the decision.
4. Link related ADRs by relative path (`[ADR-0003](0003-use-aspire.md)`), or in the site's link form inside a docs site (step 1).
5. Add it to the index if the directory keeps one (`README.md`).

## 5. Status lifecycle

`proposed` → `accepted` → optionally `deprecated` or `superseded by ADR-NNNN`. Also `rejected`.

- **Accepted ADRs are immutable** apart from status and links, and typo fixes. To change a decision, write a new ADR.
- **Superseding:** create the new ADR, set its context to reference the old one, then change the old one's status, where that repository keeps it, to `superseded by [ADR-0012](0012-new-title.md)` (front matter: `status: "..."`), with the link in the same form as step 4.4.
- Update `date` only when the status changes or the decision is revised.

## 6. Other requests

- **List/summarise:** read the front matter (or the status line, where a repository keeps status in the body) across the directory and give a table of number, title, status, date.
- **Backfill:** when asked to document an existing decision, derive it from code and git history (`git log`), state that it was recorded retroactively in `More Information`, and flag anything uncertain for the user.
- **Review:** check each ADR has a clear problem, 2+ options, a justified outcome and stated consequences.

## 7. Finish

Report the file path, status and anything the user must confirm. Commit only if asked.
