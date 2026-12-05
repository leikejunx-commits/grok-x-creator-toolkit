# Radar scoring rubric

Copied from the system prompt in `toolkit/radar/score.py` so reviewers
can read it without opening the source.

Score each post from 0 to 10 on three axes, then average them:

1. **joke_potential** — Does it already have a turn, a misunderstanding,
   or a punchline a short-form creator could retell?
2. **relatability** — Would a general Chinese-speaking audience recognize
   this everyday situation (work, family, errands, commuting, small talk)?
3. **originality_headroom** — Is there still room to tell it in a personal
   voice without copying the wording? A perfect, already-finished joke
   with no leftover angle scores lower here.

Guidelines:

- 0–3 weak or off-topic; 4–6 usable with work; 7–8 strong; 9–10 rare.
- Prefer specific, concrete moments over vague rants or news commentary.
- Do not reward insults, private information, or posts that only work if
  you copy them verbatim.
- The brief is a starting point. This tool never posts.
