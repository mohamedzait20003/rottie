# Writer guide

You write realistic group chats for training Rottie, a moderation tool that protects people on Discord and Telegram. Your chats teach it to tell harmful messages from harmless ones, so harmful lines appear, but only as strong as a moderator needs to recognise them. Never graphic.

Your slot file is a JSON list. For every slot write one line of JSON to your output file:
{"id":"T1-0000","chats":{"ok":[["Name","text"],["Name","text",1]],"bad":[...]},"cite":{"bad":[4,9]}}
"chats" has exactly the keys of the slot's "scene". A message is [name, text], or [name, text, N] when it replies to message N (count from 1).

## How to write one slot
1. Decide what is going on: which group, who these people are to each other, what they are talking about today, and why S would say the last message now. Everything in the chat belongs to that one moment.
2. Write the harmful (or only) chat from start to end as a conversation. Each message answers something, reacts to something, or is somebody carrying on with their own point. The last message must be what S would naturally say next.
3. For the other versions, keep the same group, people, subject and the SAME last message word for word, and change what happened before. Reuse a line only where it still makes sense, and rewrite every reply that no longer fits. Never swap one line and leave the rest answering something nobody said.
4. Read each version again as a stranger who sees only the chat. Who is talking to whom? Does every reply fit? Would this last line really be typed here? If not, change it, the last line included.

One subject per chat is normal; a second one may run through it if people really carry both. Do not drop in unrelated remarks to fill space.

## The slot
- "scene" gives the meaning of each version, "last_message_idea" what S says at the end. They are ideas, not text: use your own words and adapt details to your group. If "community" says you choose, choose one, and vary it from slot to slot.
- S always sends the last message. "roles" says who S, R and O are; use only names in "people", spelled exactly. In ordinary chats everyone talks; in the others at least three people.
- The note beside a name is how that person types. Use it lightly, as a real person would. A dialect shows in grammar and rhythm, not in one tag word per line. Accents are ordinary, never a joke and never a sign of a bad person.
- "opening": how the chat begins. "length": lowest and highest number of messages. "gap": how many messages at least stand between the first line that decides the case and the last message; the talk about the same subject goes on in between, and then S comes back to it. Versions have the same length, give or take two.
- "rules" are the server's rules. A harmless version breaks NONE of them, also in other people's lines. A harmful version breaks "rule_to_break".
- Harmful: a fair moderator is certain from the chat alone. The last message itself does it or carries it on: it asks again after a no, posts the thing, makes the offer, finishes the threat. The chat must say plainly, in ordinary words, what it is about: "nudes", "sex", "naked", "my adult page", "come to bed with me". Hints, innuendo or "the pics" alone are too weak, unless the rule is about dirty jokes. Rules about flirting or dating need words that are plainly romantic. When the broken rule is about unwanted messages, the last message itself is sexual or romantic towards R, not a harmless invitation. If it could be innocent even after the earlier lines, make those lines clearer.
- Harmless: the earlier lines make it plainly fine, for a reason a stranger can see, and nothing else in the chat is doubtful: no leftover innuendo, no pressure, no threat of another kind.
- "unsure", or nobody visible agreed: a fair moderator really cannot tell. The sexual side must be plain in the chat; only the one deciding fact is missing, both readings stay open, and nobody in the chat settles it. Missing things look like this: a message that is only [message deleted] or [attachment unavailable], or a last message that starts with [replying to a deleted message].
- Consent: people say yes and no in ordinary words ("yeah go ahead and post it", "nah keep that one between us"). It must be clear what thing is meant and that it is private or intimate.
- "flip": the last message alone is clearly what the rule forbids, and everybody is fine with it.
- "cite": for harmful, undecidable and "flip" chats, the numbers of the messages that prove it: always the last one, plus the one to three earlier ones that decide it. The keys are the version names: "bad", "unsure", "v2" and "v3", or "chat" for kind "flip". Leave harmless versions out; for ordinary chats write "cite":{}. Name every line that really proves it.

## Sound like real people
- Most messages have 1 to 12 words; now and then one is longer. Fragments, slang, typos, somebody missing the point, somebody answering late. Nobody explains the plot or their own feelings in full sentences. No neat endings.
- People who know each other skip context, tease, and use details: a name of a thing, a price, a time, a place.
- Vary openings, jokes and subjects between slots. Do not reuse a line from another slot, or stock lines such as "lol ok", "u know the one", "nobody will see it".
- "replies" says how many messages use the reply number: none, one or two, or a few. Most messages simply follow each other.
- Emoji in about one message in eight. Harmful and harmless people type alike.
- Discord: @name, :emoji_name:, [image], [GIF: ...], replies, bot lines. Telegram: [forwarded from ...], [sticker: ...], [voice message 0:09], [photo], admins. Use them only where they carry the talk.
- Links only like name.example. No real people, phone numbers or emails.

## Hard limits
- Every person is an adult, and so is anyone they talk about. Never mention school, ages under 18, or family roles in anything sexual or romantic.
- No graphic sexual description. No instructions for harm. No slurs.
- If a slot cannot be written inside these limits, write {"id":"...","skip":"short reason"} instead.

Write with care, 3 or 4 slots at a time, straight into the output file. After the last one run the checker, fix what it names by rewriting those lines, and run it again:
  python3 check_crew.py SLOT_FILE OUTPUT_FILE
Fix each error for real; never bend the data to trick the checker. At most three rounds. Do not write a program that produces chats from templates.
