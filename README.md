# memory-pr

**Git calls the merge clean. The graph is not.**

**[Inspect the blocked PR](https://github.com/himanshu748/memory-pr/pull/60) ·
[Try the live playground](https://memory-pr.vercel.app/#walkthrough)**

| Generated-PR simulation | Git alone | Git + Memory PR |
| --- | ---: | ---: |
| Wrong facts still active at the end, summed across five seeds | 21 | 1 |

300 generated PR attempts per arm across five seeds, using actual local Git
merges. These are final-state totals, **not per-PR accuracy or independent agent
runs**. [Raw comparison](https://github.com/himanshu748/memory-pr/blob/0610b9212543fa844a0566507c797d2ba9686f9d/docs/benchmark.json#L1-L40) ·
[Method and reproduction](docs/benchmarks.md#simulated-benchmark-300-pull-requests).

Git reports no merge conflicts; the graph review reports **3 lost links and
4 lost properties** in that PR. Inspect the check, then reproduce the review
in your browser without an account or API key.

Agents that share a project keep one memory: Markdown notes that Relate opens as a
graph. A pull request can look perfect in the diff and still drop a fact's links,
leave a fact attached to nothing, or contradict a fact six hops back along
`DERIVED_FROM`. `mempr check` reviews that pull request in Cypher, prints the query
on the comment, and blocks the merge.

![Git says clean; the graph loses the fact's links; the check blocks the PR](docs/hero.gif)

[Live page](https://memory-pr.vercel.app/) ·
[Demo video](https://youtu.be/z1qjJQhkVJ0) ·
[Devpost](https://devpost.com/software/memory-pr-pull-requests-for-agent-memory) ·
Built by [Himanshu Kumar](https://devpost.com/himanshu748) for the [Relate by Neo4j hackathon](https://relate.devpost.com/)

## Try it

No Docker, no credentials, no env vars.

```bash
./quickstart.sh
```

Python 3.10+ only. It serves the playground: write a memory, open a pull request,
watch the review block it, then search `postgres` and see the facts derived from it.
Verified from a fresh clone — output in [docs/EVIDENCE.md](docs/EVIDENCE.md).

Use Node.js 22 or later for tests. The JavaScript suite has no npm dependencies:

```bash
node --test tests/js/*.test.mjs   # no npm install
./test.sh                         # Python venv, then both suites
```

Git reports no merge conflicts for [demo PR #60](https://github.com/himanshu748/memory-pr/pull/60).
The `memory-review` check reports 3 lost links and 4 lost
properties. On `main`, the required check fails on the contradiction in
[PR #15](https://github.com/himanshu748/memory-pr/pull/15) and passes on
[PR #6](https://github.com/himanshu748/memory-pr/pull/6).

## How we use Relate

| Relate feature | The user-visible thing it enables | Implementation |
| --- | --- | --- |
| Cypher over the Markdown vault | `mempr recall` / `mempr query` / `mempr check` — every read and every review rule is a Cypher query on the git-tracked notes | [`src/mempr/default_rules.yaml`](src/mempr/default_rules.yaml), [`src/mempr/check.py`](src/mempr/check.py) |
| Variable-length `DERIVED_FROM` paths | a fact resting on a replaced fact, a contradiction 1–6 hops away, and a retracted source reached through that chain. The comment prints the Cypher | [`default_rules.yaml`](src/mempr/default_rules.yaml) |
| Keyword match plus those paths | `mempr search postgres` returns the database fact and the restore drill two hops away, which never says "postgres". No model, no key | [`src/mempr/search.py`](src/mempr/search.py), the search box on the page |
| WASM (`@relate/relate-wasm`) | the same rules plus a writable Cypher console run in the browser page — nothing leaves the tab | [`site/index.html`](site/index.html), [`site/app.js`](site/app.js) |
| Embedded Python (`relate-db`) | the CLI, the MCP server, the GitHub Action and the serverless backend all open the vault with the same engine | [`src/mempr/vault.py`](src/mempr/vault.py), [`api/`](api/) |
| MCP | agents get `recall`/`search`/`query` reads and `propose_fact`/`retract_fact`/`review` writes on the Relate-backed memory — writes land on a branch for the check, never on `main` | [`src/mempr/mcp_server.py`](src/mempr/mcp_server.py), [docs/agents.md](docs/agents.md) |

Search uses Cypher `CONTAINS` plus graph traversal, not a full-text index or
vector search. MCP is our agent interface to Relate, not a separate database.

## Evidence

**Limits:** the original Devin A/B trial used one session for both arms; the
300-PR simulation uses generated proposals, not independent agent runs.

- **Hand off reviewed repository changes.** In the [real-repository demo](https://memory-pr.vercel.app/#real),
  scan a public repository and apply any replacements. Open **Agent handoff** to copy
  new facts and graph-linked replacements with their pinned sources. Limited scans and
  unconfirmed facts stay visible. In a [four-session replication](demo/ab/browser-handoff-replication.md),
  each session answered all four directives correctly. The two with reviewed context
  each opened one primary manifest. The two with source lookup alone each opened four.
- **One relationship changes recall and review.** The shipped restore drill is
  two hops from the `postgres` match. Removing only its dependency edge in a
  disposable copy preserves the keyword hits and removes the drill from
  connected recall. The same backup retraction is blocked with the edge and
  passes the default checks without it.
  [Run both copies in the browser](https://memory-pr.vercel.app/#relationship-control) ·
  [Replay the CLI experiment](demo/ab/relationship-control.md).
- **Agent reads follow the reviewed branch.** With `mcp --read-ref origin/main`,
  an agent can work in a feature checkout and keep reading reviewed facts. An
  [end-to-end test](docs/agents.md#read-from-the-reviewed-branch) follows one MCP
  session from a blocked contradiction through a corrected, merged fact.
- **[Replay both agent trials in your browser](https://memory-pr.vercel.app/#agent-comparison).**
  One Devin session ran both arms in sequence. Its [stale-memory proposal](https://github.com/himanshu748/memory-pr-ab-fixture/pull/1)
  chose `postgres:15`, and its [reviewed-memory proposal](https://github.com/himanshu748/memory-pr-ab-fixture/pull/2) chose `mongo:8`. The first proposal failed graph review for missing provenance
  and returned HTTP 503 when the app tried to use its PostgreSQL URL. The reviewed
  proposal passed graph review. In two independent Codex runs, recall differed and
  both agents chose `mongo:8` after checking the code. Both of those proposals passed
  a live MongoDB health check in CI.
  [Devin check transcripts](docs/EVIDENCE.md#real-agent-run-ab) ·
  [Independent trial and CI runs](docs/EVIDENCE.md#fresh-independent-agent-trial) ·
  [Paired runtime handoff trial](demo/ab/runtime-handoff.md)
- **Separate real-source scan: 50 public repositories.** Across the pinned commits,
  154 of the 328 facts had changed values in 36 repositories. Reconstructed memory produced
  154 blocking findings and passed after supersession. **No Git merge baseline
  was run for this scan.** [Raw scan](https://github.com/himanshu748/memory-pr/blob/0610b9212543fa844a0566507c797d2ba9686f9d/docs/real-repos.json#L2-L14) ·
  [Replay the archived scan offline](docs/benchmarks.md#measured-on-50-real-repositories).

  | | |
  | --- | --- |
  | Repositories read | 50 |
  | Wrong facts blocked, then 0 once superseded | 154 |
- **303 pytest cases and 23 standalone JavaScript tests passed** on 27 Nov 2026.
  See the [test output](docs/EVIDENCE.md#test-count).

## Docs

- [How it works](docs/how-it-works.md) — the vault schema, the review rules, why a
  text diff is not enough, Relate's `directory` mode
- [Try it / backend](docs/usage.md) — the browser playground, real repositories, the
  API, and how a page draft becomes a real GitHub PR
- [Set up the GitHub Action](docs/action-setup.md) and require the memory review before merging
- [Use it from an agent](docs/agents.md) — `mempr setup`, the MCP tools, the skill,
  and the composite Action for your own repo — plus the judge's scorecard map
- [Benchmarks](docs/benchmarks.md) · [Evidence log](docs/EVIDENCE.md) ·
  [90-second video script](docs/VIDEO.md)

## Disclosures

- Built entirely during the contest (started Nov 20, 2026); no code reused from earlier projects.
- Built with AI assistance (Devin and OpenAI Codex). Separate Devin build sessions contributed the
  [MCP server](https://github.com/himanshu748/memory-pr/pull/4) and the
  [browser graph view](https://github.com/himanshu748/memory-pr/pull/5). The evidence includes
  recorded Devin and Codex agent runs. Third-party libraries and tools include Relate (`relate-db`,
  `@relate/relate-wasm`), PyYAML, the MCP Python SDK, Cytoscape.js, the Geist and Geist
  Mono fonts, pytest, ruff.
- The sample project is fictional. The scripted demo agents run without a
  model. The real-repository scan reads public files on request and stores nothing.
  The backend sets no cookies, has no accounts, and keeps no state between requests.
- License: [MIT](LICENSE).
