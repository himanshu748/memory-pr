# Judge proof

Review agent memory as pull requests and require evidence before accepting changes.

[Try the live Flask model-trial evidence](https://memory-pr.vercel.app/#flask-openai-trial).

| Claim | Evidence | How to verify |
| --- | --- | --- |
| The 12-case structured-output run records both arms. | [Open evidence](demo/ab/openai-flask-trial-results.json) | Recheck the 24 responses against the preregistered protocol. Pages and Vercel rendered matching counts at 390px. |

**Limits.** This uses seeded updates and archived source access. Exact scores do not establish groundedness by themselves, and reads were equal.
