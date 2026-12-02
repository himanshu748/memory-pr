# OpenAI run 2 preregistration: structured answers on locked Flask cases

This follow-up was designed after the first OpenAI run's three output-format
failures. Run 1 and its raw receipt remain unchanged. Run 2 uses a different
task set and is not a rerun of those two repository handoffs.

- Use all 12 questions in `held-out-round-3-preregistration.json`. Keep the
  released source archive, direct-read assignments, seeded-update assignments,
  and historical and reviewed recall records as recorded. Validate the checksums
  before sending any requests. The historical arm has earlier memory, not an
  empty memory store. The reviewed arm differs only on the six seeded questions.
- Run one fresh conversation per case and arm, in the locked case order,
  alternating historical-first and reviewed-first. Send only the recalled
  value/source pairs, never the deterministic replay's verdict or final answer.
  If the case permits a direct read, offer one optional tool call returning the
  archived target field and citation. Otherwise the model cannot read the target.
  The tool reads an archive, not GitHub or arbitrary files.
- Use the same `gpt-5.4-mini-2026-03-17` snapshot and exact `grade` scorer
  as run 1. Require OpenAI strict Structured Outputs with keys `values`
  (string array), `path` (string), and `commit` (string). An empty array and
  two empty strings represent deferral, not an exact answer. Malformed or
  incomplete responses are reported separately, not rescored or retried.
- Allow at most 60 API calls and 40,000 combined prompt and completion tokens.
  The design allows at most 36 calls: one per cell and at most 12 follow-ups
  after a read. Before each request, reserve one token per byte of its compact
  JSON body plus 512 tokens for provider framing and 160 for completion.
  Replace the reserve with provider-reported usage after the response; stop
  on missing usage, a budget accounting error, or an API or budget failure.
  Mark unstarted cells separately and do not retry.
- Report exact counts over the 12 planned cells per arm, completed cells,
  deferrals, tool reads, calls, and token usage. Preserve raw prompts, responses,
  and usage. This design measures grounded answers and use of supplied recall
  under controlled evidence access, not independent update discovery.

Dry run: `python demo/ab/openai_flask_trial.py --dry-run`. After committing this
protocol, run once with `OPENAI_API_KEY` available and a new `--output` path.
