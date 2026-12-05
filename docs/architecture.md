# Architecture

Started December 2026. Three small modules share a Grok client and a local
similarity helper. Nothing in this repository publishes to X or anywhere else.

## Flow

```mermaid
flowchart LR
  subgraph inputs
    A[JSON posts or X recent search]
    D[Draft + past-post archive]
    G[Dictated story]
  end

  subgraph toolkit
    B[radar: Grok scores the rubric]
    E[originality: local similarity + flags + Grok judgment]
    H[rewrite: style guide + Grok drafts]
  end

  subgraph outputs
    C[Markdown topic brief]
    F[Risk report and tips]
    I[Hook variants]
  end

  A --> B --> C
  D --> E --> F
  G --> H --> I
  C --> J[Human reviews and edits]
  F --> J
  I --> J
  J --> K[Creator posts manually, if at all]
```

## How Grok is used

| Module | Local work | Grok API (live mode) |
| --- | --- | --- |
| radar | Load or fetch posts, render the brief | Score joke / relatability / headroom, suggest an original angle |
| originality | Character-ngram similarity, heuristic flags | Judge risk, explain, give quality-focused tips |
| rewrite | Load the YAML/Markdown style guide | Write 2–3 spoken-Chinese hook variants |

`--demo` skips the API and X fetch entirely. It still runs the local
pipeline (merge scores, similarity, report rendering) against canned
JSON, so a reviewer can run the commands with no keys.

Live Grok calls go to the OpenAI-compatible Chat Completions endpoint
(`XAI_API_BASE`, default `https://api.x.ai/v1`) with `XAI_API_KEY` and
`XAI_MODEL` (default `grok-4`). The model is asked to return JSON.

Live radar fetch uses the X API recent-search endpoint with
`X_BEARER_TOKEN`. The code path is read-only: there is no post, like,
follow, or media-upload client.

## Scoring rubric (radar)

Documented in `toolkit/radar/score.py` and summarized here:

- **joke_potential** — is there a turn, a misunderstanding, or a punchline
  a short-form creator could retell?
- **relatability** — would a general Chinese-speaking audience recognize
  the everyday situation?
- **originality_headroom** — is there still room to tell it in a personal
  voice without copying the wording?

Each axis is 0–10. Overall is their average. The brief highlights posts
at 6 or above and always prints the full table.

## Originality baseline

Local similarity is a blend of character-bigram Jaccard and
`difflib.SequenceMatcher` (see `toolkit/similarity.py`). Near-duplicates
of the creator's own archive, relay phrases such as “转自” / “刷到”,
and unattributed media notes raise a baseline risk. A live Grok
judgment can add reasons and tips, but it cannot talk a clearly risky
draft down below that baseline.
