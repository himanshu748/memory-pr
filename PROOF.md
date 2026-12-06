# Judge proof

Review agent memory as pull requests and require evidence before accepting changes.

[Open the 60-second merge challenge](https://memory-pr.vercel.app/#walkthrough) ·
[Run the one-edge control](https://memory-pr.vercel.app/#relationship-control)

| Claim | Evidence | How to verify |
| --- | --- | --- |
| Git merges a change that graph review blocks. | [Blocked pull request](https://github.com/himanshu748/memory-pr/pull/60) · [Browser replay](https://memory-pr.vercel.app/#walkthrough) | Check Git, then the graph, then the repair. The browser replays exported Git and Relate results; `mempr demo` runs a local Git merge and review. |
| A single dependency changes recall and review without changing keyword matches. | [Live Relate control](https://memory-pr.vercel.app/#relationship-control) · [Local replay](README.md#reproduce-from-a-checkout) | The intact graph finds the drill two hops away and blocks the retraction. Cut only that edge and the same retraction passes; retire the drill instead and the review passes with the edge preserved. |
| The 12-case structured-output run records both arms. | [Open evidence](demo/ab/openai-flask-trial-results.json) | Recheck the 24 responses against the preregistered protocol. Pages and Vercel rendered matching counts at 390px. |

**Limits.** Graph review checks links and recorded values; it cannot certify external facts. The model trial uses seeded updates and archived source access. Exact scores do not establish groundedness by themselves, and reads were equal.
