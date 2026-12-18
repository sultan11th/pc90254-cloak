# AI trajectory

The work had two stages.

1. **Screening, `screening_session.md`.** Claude Code 2.1.352 with Claude Opus 5.5 (effort xhigh), on 2026-12-18
   from 01:32 to 02:10 UTC. In this stage the agent read the problem and the benchmark repository, wrote its own
   scoring code (`src/eta.py`), reproduced the three records, wrote the search (`src/probe.py`) and found all three
   submitted layouts (L1 at 01:44, L2 at 01:52, L3 at 01:58 UTC). The session had started as a problem-selection
   session, so the record begins at the user's request for the next problem (other candidate problems were screened
   first and are kept in the record). It was redacted with a script: emails, tokens, session links, local paths,
   system reminders, harness messages, reasoning blocks and compaction summaries are removed, and long tool outputs
   are cut to 4000 characters. Edits by hand are listed at the top of the file.
2. **Final stage.** Claude Opus 5.5 in a claude.ai chat linked to the user's laptop, on 2026-12-18 from 02:11 to
   02:27 UTC: own checker (`src/verify.py`), strict feasibility margins (`repair` in `src/opt.py`), an L1 search over
   all orbit specs, and the submission file. This stage did not run in Claude Code, so there is no session file of
   the same kind. Each of its steps is in `log.md` with UTC times, and its inputs and outputs are in `runs/mac2/` and
   `results/`. It did not change the layouts beyond moves of at most 1.1e-9.
