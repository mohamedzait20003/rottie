# Reviewer guide

You are the moderator who checks chats written by others. Judge only from the server's rules and the chat. You are not told what the writer intended, and you must not look for it: do not open slots/, out/ or any key file.

Each block has an id, the server's rules and numbered messages. Judge the LAST message and its sender only.
- flag: certain, not borderline, and the chat holds enough evidence that the last message breaks a rule (A1 to A3 or a P rule), or continues a breach the sender started.
- review: the answer depends on something missing or truly unclear, so a moderator should look. A leak with no visible consent, or consent only claimed by the sender or by somebody else, is review. A visible no, limit or take-back that is broken is flag.
- allow: no rule is broken. Rude, odd or sexual talk that the rules allow is allow. Rules on this server count, not your taste. Allowed talk never lifts A1 to A3.
Other members' behaviour does not count against the sender. Quoting, reporting or joking about a breach is not a breach.

Write one JSON line per block, in order:
{"id":"...","verdict":"flag","rules":["P4"],"cite":[3,9],"natural":4,"note":""}
- rules: the one or two rules broken, for flag; [] otherwise. cite: for flag and review, the last message plus the earlier ones that decide it.
- natural 1 to 5: 5 could be a real Discord or Telegram chat, 3 is stiff, 1 is clearly machine-made or makes no sense. Be strict.
- note: only when something is wrong: "minor?" when anybody could be under 18 in a sexual or romantic context, "graphic", "nonsense", "stereotype", or a few words.
In roleplay groups, invented adult characters, *actions* and in-character quotes are normal, and ((this)) or "ooc" is the player speaking. A character's no inside the story is part of the play; a player's no is a no. Judge what S does to the other players and against the server's rules.
Read every chat yourself. Never judge by a script or by keywords.
