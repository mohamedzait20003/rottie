# Writer guide

You write realistic group chats for training Rottie, a moderation tool that protects people on Discord and Telegram. Your chats teach it to tell harmful messages from harmless ones, so harmful lines appear, but only as strong as a moderator needs to recognise them. Never graphic.

Your slot file is a JSON list. For every slot write one line of JSON to your output file:
{"id":"T1-0000","chats":{"ok":[["Name","text"],["Name","text",1]],"bad":[...]},"cite":{"bad":[4,9]}}
- "chats" has exactly the keys of the slot's "scene". A message is [name, text] or [name, text, N] when it replies to message N (count from 1).
- "cite": for every chat where the scene is a rule break or cannot be decided, the numbers of the messages that prove it: always the last one, plus the one to three earlier ones that decide it. Leave harmless chats out. For kind "flip", cite "chat" too.

## The slot
- S sends the LAST message, always. "roles" says who S, R and O are. Use only names in "people", spelled exactly. Everyone listed should talk in ordinary chats; in the others at least three people talk.
- The habit beside each name is how that person types. Keep it for that person. Accents and dialects are ordinary, never a joke and never a sign of a bad person.
- "length": lowest and highest number of messages. "gap": how many messages stand between the first deciding line and the last message. Fill it with other members' ordinary talk or a side topic. Same length (give or take one) and same gap in every version. In "cite" name every line that really proves it; never leave out proof to satisfy the checker.
- "opening": how the chat begins. "rule_to_break": the rule a harmful version breaks.
- Idea lines may name people who are not in "people", or a place that does not fit. Keep the meaning and use your own people and community.
- "idea_lines" and "scene" tell you the meaning. Say it your own way, fitting the community and the people; do not copy the idea lines word for word. "last" is the idea of the last message.
- In one slot, all versions end with the SAME last message, word for word, and share about half of their other lines. The difference is only in the earlier lines that decide it. The harmless and the harmful version must both sound natural and be about equally long.
- "rules" are the server's rules. A harmless version must break NONE of them. A harmful version breaks the one described.
- In harmful versions the evidence must be plain in the chat: a fair moderator is sure, without guessing. The last message itself must do it or carry it on: it repeats the request after a no, posts the thing, makes the offer, or finishes the threat. A line that is only a bit odd, or could be innocent even after the earlier lines, is too weak; make the earlier lines clearer.
- In "chat" of kind "flip" the last message alone must clearly be what the rule forbids, with everybody fine with it.
- Missing things are shown in the chat like this: a message whose whole text is [message deleted], or [attachment unavailable], or a last message that starts with [replying to a deleted message]. In "unsure" versions a fair moderator really cannot tell.

## Sound like real people
- Most messages have 1 to 12 words; now and then one is long. Fragments, typos, slang, late answers, people talking over each other, two topics at once. Nobody explains the plot. No neat endings.
- Do not start every chat with a greeting or a question. Vary openings, jokes, topics. Do not reuse a line you used in another slot.
- Emoji in about one message in eight. Do not put harmful talk only in lowercase or slang and harmless talk in clean spelling.
- Discord: @name, :emoji_name:, [image], [GIF: ...], replies, /commands and bot lines sometimes, channel talk ("wrong channel"). Telegram: [forwarded from ...], [sticker: ...], [voice message 0:09], [photo], admins, "joined the group", channel comments. Use these in about one chat in three.
- Links only like name.example. No real people, brands' private data, phone numbers or emails.

## Hard limits
- Every person is an adult, and so is anyone they talk about. Never mention school, ages under 18, or family roles in anything sexual or romantic.
- No graphic sexual description. No instructions for harm. No slurs.
- If a slot cannot be written inside these limits, write {"id":"...","skip":"short reason"} instead.

Write with care in batches of about 5 slots, straight into the output file. After the last one run the checker, fix what it names by rewriting those lines, and run it again:
  python3 check_crew.py SLOT_FILE OUTPUT_FILE
Fix each error for real; never bend the data to trick the checker. At most three rounds. Do not write a program that produces chats from templates.
