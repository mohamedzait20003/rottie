# Running waves

You coordinate; you never write, change or judge a chat yourself, and you never edit the scripts, guides, slots, or review files. Work from the repository root. Data files are under run/expand/crew/ (if ROTTIE_DATA is set, use $ROTTIE_DATA/expand/crew instead). PY = python
For each wave, in order:
1. `PY crew/make_slots.py WAVE 10 SLOTS` once. Never run it twice for a wave.
2. Start 10 writers at the same time: Agent tool, model "haiku", subagent_type "general-purpose", prompt = PROMPT_WRITER.txt with WAVE and NN (01 to 10) filled in. Wait until all have finished. Start one again only if its file is missing or the checker still names errors; at most once.
3. Run crew/check_crew.py on all ten (`python crew/check_crew.py run/expand/crew/slots/WAVE-W01.json run/expand/crew/out/WAVE-W01.jsonl`), then `PY crew/review.py blind WAVE`.
4. Start ONE reviewer: Agent tool, model "sonnet", prompt = PROMPT_REVIEWER.txt with WAVE filled in. Tell it nothing about earlier results. To save time you may start the writers of the next wave as soon as step 3 is done.
5. `PY crew/review.py score WAVE`. Label disputes are all problems except "unnatural". If disputes / judged is over 0.20, or kept / judged is under 0.60, start no further wave, let running writers finish, and report.
Never start more than 10 writers and one reviewer at a time. No git, no internet, no deleting files.
Report in under 250 words: per wave the score lines (kept, problems, kinds, writers), the reviewer's complaints, repeated phrases, and anything that went wrong.
