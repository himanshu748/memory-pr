# Independent OpenAI model run (same vendor as the build tooling)

This is a separate, read-only variant of the earlier Kiro trial, not a retry of
that trial or a comparison of vendors. It uses the same two [locked cases and
counterbalanced arms](independent-repo-preregistration.json) and exact scorer.
Each arm starts a fresh conversation. Both arms receive the same index of files
in the relevant build directory at the pinned commit and may read up to three
files there; only the with-memory arm gets the reviewer-seeded receipt. Unlike
the original CLI trial, this variant does not give the model access to the
whole repository, a shell, or the network.

From the repository root, with both pinned repositories present as siblings:

```sh
python demo/ab/openai_repo_trial.py --repos .. --dry-run
```

The dry run checks the pinned file inventories and prints the four planned
cells. It does not read the API key or contact the API. For a live run, make
`OPENAI_API_KEY` available in the environment and use a new output path:

```sh
python demo/ab/openai_repo_trial.py --repos .. --output openai-repo-results.json
```

The pinned model is `gpt-5.4-mini-2026-03-17`. Each arm may make at most four
calls, capped at 16,000 bytes of serialized input per call and 600 completion
tokens per call. The full four-cell run therefore has a hard ceiling of 16
calls and 9,600 requested completion tokens. The input byte ceiling bounds
client-supplied text and does not include provider-side framing tokens. As an
example, 40,000 input and 4,000 output tokens would cost about $0.048 at the
published rates ($0.75/$4.50 per million). The output records actual
provider-reported usage, requested and returned model IDs, requests' message
transcripts, raw model responses, and exact-citation verdicts. A failed or
incomplete cell stops the trial and is not scored; later cells are marked
not started. No live result is claimed until the trial runs.
