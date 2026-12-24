---
name: create-issue
description: Turn a rough idea, bug report, or request into a well-formed GitHub issue with a clear title, context, acceptance criteria and labels, after checking for duplicates, so it is ready for the work-on-issue skill. Use when asked to create, file, open, write up, or log an issue, bug, feature request or task.
---

# Create a GitHub issue

The goal is an issue that someone (or `work-on-issue`) can pick up without a follow-up conversation. Creating an issue is outward-facing, so show the draft and get the user's OK before creating it, unless they already said to just file it, or another skill's workflow files it in the user's own repository (such as a follow-up from `review-and-merge` or a deferred update from `dependabot-triage`): those don't stop to ask. An issue in someone else's repository always needs the OK.

These commands use REST because Claude Code cloud sessions refuse the `gh` commands that use GraphQL, such as `gh issue` and `gh pr view`. Run them in the repo's clone, where `gh` fills in `{owner}/{repo}`.

## 1. Understand the repo

- Identify the repo (`gh api repos/{owner}/{repo} --jq .full_name`) and read `CLAUDE.md` / `CONTRIBUTING.md` for conventions.
- Look at `.github/ISSUE_TEMPLATE/`. If templates exist, follow the matching one (bug vs feature) and keep its headings.
- List the real labels: `gh api --paginate "repos/{owner}/{repo}/labels?per_page=100" --jq '.[].name'`. Only use labels that exist. Don't invent new ones without asking.

## 2. Check for duplicates

```bash
gh api -X GET search/issues -F q='repo:{owner}/{repo} is:issue <key terms>' -F per_page=20 --jq '.items[] | {number, state, title}'
```

If an open issue already covers it, tell the user and offer to comment on it instead. If a closed one does, link it in the new issue's context.

## 3. Gather facts, don't guess

Search the code for the area involved so the issue names real files, commands and symbols. For bugs, confirm what you can by reproducing it; if you can't, say so in the issue. Ask the user only for what you can't find out (expected behaviour, severity, who it affects).

## 4. Draft

**Title:** short, specific, imperative or descriptive (`Fix null reference when cart is empty`, not `Bug`). No prefixes like `[Bug]` if labels carry that.

**Body**, adapted to the template if there is one:

- **Context / problem:** why this matters, in two to four sentences.
- **Bug:** steps to reproduce, expected vs actual, environment and versions, relevant logs.
- **Feature:** the desired behaviour and the use case, plus anything explicitly out of scope.
- **Acceptance criteria:** a checklist of observable, testable outcomes (`- [ ] ...`), including tests and README/docs updates where the repo expects them.
- **Notes:** pointers to affected files, related issues/PRs (`#123`), and constraints.

Keep it proportionate: a one-line fix gets a short issue.

**Labels:** one type label (bug, enhancement, documentation, ...) plus any area labels that exist. Where the repo has `priority:*` labels, also add one, as `triage-issues` defines them, except on a question. Leave `now`, `next`, `later` and version labels to triage. **Assignee/milestone/project:** only if the user asked.

Issues can be public. Leave out of the title and body (logs included) secrets, tokens (also inside URLs), connection strings, subscription and tenant IDs, local paths, email addresses and other personal data, putting placeholders such as `<redacted>` in their place. If you find that a real secret was printed, tell the user so they can rotate it, without repeating it.

## 5. Large requests

If the idea is really several independent changes, propose splitting it into separate issues (one PR each), optionally with a tracking issue that links them as a task list. Create them only after the user agrees to the breakdown, unless a workflow as above is filing them.

## 6. File it

Write the body to a temp file to avoid shell-quoting problems. Check the label names first: REST doesn't reject an unknown one the way `gh issue create` does, and may create it.

```bash
gh api repos/{owner}/{repo}/issues -f title='<title>' -F body=@<file> -f 'labels[]=<l1>' -f 'labels[]=<l2>' --jq .html_url
```

Report the issue URL and number. Offer `work-on-issue` as the next step, but don't start it unprompted.
