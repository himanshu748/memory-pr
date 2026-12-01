# Preregistered independent agent trial

The [locked case manifest](independent-repo-preregistration.json) fixes two real
repositories, their commits, tasks, reference answers, and counterbalanced arm
order. One fresh local Kiro CLI session per arm per case; no conversation
resumption or retries. The scope is maintenance handoffs on these repos, not
general coding performance.

Each arm receives the same prompt and the same pinned repository snapshot. The
with-memory arm additionally gets a structured, commit-qualified recall receipt
seeded from the verified source lines. The without-memory arm has no receipt.
These are reviewer-seeded facts, not agent-generated memories; the comparison
isolates the handoff from the act of acquiring and reviewing memory.

Score only a completed answer whose values, source path, and commit all exactly
match the manifest. Report per-arm counts and the paired differences, including
ties. A CLI failure is missing data, not a zero or an incorrect answer. Stop on
an unavailable runtime rather than counting four repetitions of the same
infrastructure failure. Retain the exit code, stdout, and stderr, with only
authentication secrets omitted, and report all unstarted cells distinctly.

## Attempt 1: runtime unavailable

The preregistration was pushed in commit `c9d4bd7` before the first trial
invocation. Kiro CLI 3.8.0 exited 1 on the first arm: “Not logged in. Set the
KIRO_API_KEY environment variable or run `kiro-cli login` first.” No model
answered. The [raw run record](independent-repo-results.json) preserves the
CLI output and marks the remaining three arms not started. There is no
accuracy score, effect estimate, or evidence of a tie from this attempt.

An authenticated local Kiro session is needed to run the locked cases. Use a
fresh output filename so this attempt remains available.

From the repository root, with both subject repos checked out as siblings:

```sh
python demo/ab/independent_repo_trial.py --repos .. --output independent-repo-results.json
```
