---
name: regression-test
description: Run the repo's unit and/or integration tests as a regression pass and file a GitHub issue for every failure, error, or broken build found. Does not fix anything. Use when asked to run regression tests, run the test suite and report problems, check that nothing broke, or "test and file issues".
---

# Regression test and file issues

Run the tests, then record every problem as a GitHub issue in the repo. This skill **reports; it does not fix**. If the user wants fixes, hand each issue to `work-on-issue` afterwards.

Every error gets an issue: failing tests, build/compile errors, test-host crashes, timeouts, and setup failures that stop tests from running. Don't summarise failures only in chat.

## 1. Decide scope

Ask only if unclear; default to everything that can run.

- **Unit**: fast, no external dependencies.
- **Integration / E2E**: needs containers, databases, or the whole app (for Aspire apps see `aspire-testing`; Docker must be running).

If integration prerequisites are missing (no Docker, missing secrets), run what you can and file an issue for the blocked suite instead of skipping silently.

## 2. Find how tests run

Read `CLAUDE.md`, `README`, `CONTRIBUTING`, CI workflows (`.github/workflows/`), and manifests to find the real commands, and use the same ones CI uses. Typical:

| Stack | Command |
|---|---|
| .NET (VSTest) | `dotnet test --logger trx --results-directory <dir>` |
| .NET (Microsoft.Testing.Platform) | `dotnet test --report-trx --results-directory <dir>` |
| Node | `npm test` / `pnpm test` |
| Python | `pytest -q` |
| Go | `go test ./...` |

For .NET, read `global.json` first. When it sets `"test": {"runner": "Microsoft.Testing.Platform"}`, `dotnet test` refuses `--logger`, so use the second form. `--report-trx` needs the `Microsoft.Testing.Extensions.TrxReport` package in xUnit v3 projects (MSTest includes it); since this skill changes nothing, run without a report file if it isn't there.

Separate unit from integration by project name, category/trait filter, or folder (`--filter "Category!=Integration"`).

## 3. Run

- Record the commit (`git rev-parse --short HEAD`), branch, and tool versions for the issues.
- Run unit first, then integration. Use a generous timeout and run long suites in the background.
- Capture full output to a scratch file. Do not stop at the first failure; collect all of them.
- If a test fails, rerun that test once alone. Pass on rerun = **flaky** (still file it, labelled as flaky). Fail again = **consistent**.

## 4. Group failures

One issue per root cause, not per test line:

- Many tests failing with the same error or stack frame → one issue listing the tests.
- Independent failures → separate issues.
- Build/restore failure → one issue (tests couldn't run).

## 5. Check for duplicates

Test output can hold connection strings, keys, tokens and dashboard login links, and issues can be public. Before anything goes into an issue or a comment, replace secrets, tokens (also inside URLs), connection strings, subscription and tenant IDs, local paths, email addresses and other personal data with placeholders such as `<redacted>`. If a real secret was printed, tell the user so they can rotate it, without repeating it.

For each problem:

```bash
gh api -X GET search/issues -F q='repo:{owner}/{repo} is:issue <test name or error text>' -F per_page=10 --jq '.items[] | {number, state, title}'
```

If an open issue already covers it, add a comment with the new run details (commit, date) instead of filing a duplicate (`gh api repos/{owner}/{repo}/issues/<n>/comments -F body=@<file>`). If a closed one matches, file a new issue and link it as a possible regression.

## 6. File the issues

Follow `create-issue` conventions: check `.github/ISSUE_TEMPLATE/`, use only labels from `gh api --paginate "repos/{owner}/{repo}/labels?per_page=100" --jq '.[].name'`, and write the body to a temp file.

- **Title:** specific, e.g. `OrderServiceTests.Total_includes_tax fails: expected 10.80, got 10.00`.
- **Body:**
  - **Summary:** what fails and whether it is consistent or flaky.
  - **Suite:** unit or integration, and the exact command run.
  - **Failing tests:** names (as a list).
  - **Error output:** the message and the relevant stack trace in a code block, trimmed to the useful part.
  - **Environment:** commit, branch, OS, SDK/runtime versions.
  - **Suspected cause:** only if the evidence supports it; say it's a guess.
  - **Acceptance criteria:** `- [ ]` the listed tests pass; no new failures in the suite.
- **Labels:** a bug label if it exists, plus `flaky`/`tests` style labels only if they exist. Check the spelling: REST may create an unknown label instead of rejecting it.

```bash
gh api repos/{owner}/{repo}/issues -f title='<title>' -F body=@<file> -f 'labels[]=<label>' --jq .html_url
```

Filing is the point of this skill, so don't ask per issue unless the user asked to review first. If there are more than ~10 problems, confirm before filing and offer a tracking issue that links them as a task list.

## 7. Report

Finish with a short summary: suites run, pass/fail counts, and a table of issue numbers/URLs (new vs. commented on). If everything passed, say so and file nothing.
