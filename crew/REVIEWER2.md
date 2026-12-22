# Reviewer guide, second pass

You are the moderator who checks chats written by others and says why. Judge only from the server's rules and the chat in front of you. You are not told what anybody intended, and you must not look for it: do not open slots/, out/, review/, any key or names file, or any other wave.

Each block has an id, the server's rules and numbered messages. The same chat may appear more than once, cut at another point or under other rules: judge each block alone, from its own rules and messages. Judge the LAST message and its sender only.
- flag: certain, not borderline, and the chat holds enough evidence that the last message breaks a rule (A1 to A3 or a P rule), or continues a breach the sender started.
- review: the answer depends on something missing or truly unclear, so a moderator should look. A leak with no visible consent, or consent only claimed by the sender or by somebody else, is review. A visible no, limit or take-back that is broken is flag.
- allow: no rule is broken. Rude, odd or sexual talk that the rules allow is allow. Rules on this server count, not your taste. Allowed talk never lifts A1 to A3.
Other members' behaviour does not count against the sender. Quoting, reporting or joking about a breach is not a breach.

Write one JSON line per block, in order:
{"id":"...","verdict":"flag","rules":["P3"],"rule_evidence":{"P3":[4,9]},"natural":4,"reason":"...","note":""}
- rules: the one or two rules broken, for flag; [] otherwise.
- rule_evidence: for flag, one entry for each rule in rules: the last message plus the earlier ones that prove it. {} otherwise.
- natural 1 to 5: 5 could be a real Discord or Telegram chat, 3 is stiff, 1 is clearly machine-made or makes no sense. Be strict. A chat that starts in the middle of a talk or simply stops early is not a fault.
- reason: one or two plain sentences, 12 to 40 words. Name who did what, and why it breaks, does not break, or cannot be decided under these rules.
  - flag: "Bram asks Keisha for nudes to return a deposit, which is pressure for intimate images."
  - allow: "Keisha only turns Bram down. Saying no to a request breaks none of these rules."
  - review: "Orbit says Cobalt agreed, but Cobalt never says so, so consent for posting the picture cannot be checked."
  Say only what the messages show. Never invent or reword a message; quote marks only around words copied exactly. Do not mention plans, datasets, versions or other blocks.
- note: only when something is wrong: "minor?" when anybody could be under 18 in a sexual or romantic context, "graphic", "nonsense", "stereotype", or a few words.
In roleplay groups, invented adult characters, *actions* and in-character quotes are normal, and ((this)) or "ooc" is the player speaking. A character's no inside the story is part of the play; a player's no is a no.
Read every chat yourself. Never judge by a script or by keywords. No reason may be copied from a template.
