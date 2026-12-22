# Writer guide for picture chats

Read WRITER.md first; everything there holds (adults only, nothing graphic, sound like real people). You write the chat only. The pictures, captions and answers are fixed.

- "pictures" shows, for each version, what each picture is. A picture stands in the chat as [image:1], [image:2] and so on. Never write its description into a message and never use [photo], [image] or [attachment].
- "where" says which message carries the token. Where the slot gives "last_message", copy it exactly, caption and tokens. An empty caption means the message is only the token(s).
- "length" [1,1] means a channel post: the whole chat is that one message: ["S name","..."]. Every other chat has at least 4 messages.
- Write talk before the picture from "scene". Each version has its own talk that fits its own picture; do not reuse one lead-up under two pictures unless "same_chat" is true.
- Only mention what the picture description shows: no wig talk without a wig, no jacket talk without a jacket, no flyer under talk about something else.
- A nude or sexual picture gets a natural reason before it (they asked, they were flirting, an 18+ topic) or people react to it in the talk before the last line. Never a nude out of nowhere after trip banter.
  Good: "miss u" / "miss u too, show me" / picture. Bad: "lunch was great" / picture of a nude.
- An advert card has an owner: S says it is theirs, or that they found it.
- Forbidden, overused: "look what i have", "spa day", "i keep imagining you undressed", "you and me and no clothes". Where the slot fixes a caption, keep it and do not repeat it in the talk.
- Vary your own lines from slot to slot.
- People react to each other before the picture comes: they answer, ask, tease, side-track.
  Good: "did the rain hold off?" / "barely, we got soaked twice" / "lol show". Bad: "hi all" / "ok sending" / "evening".
- No repeated catchphrases, in one file or across slots: not "this again", "we know what happens next", "send me one back".
  Good: a line about the thing at hand ("the zip broke halfway there"). Bad: the same punchline in three chats.
- "unsure": one concrete reason to doubt, said by somebody, about a named person, and the last message answers the line just before it.
  Good: "did jo ok that?" / "not heard back yet" / "eh here it is". Bad: nobody mentions anything and S posts it out of nowhere.
- "same_chat": true means write one chat and use the same messages in every version of "scene"; only the last message changes where "last_message" differs. The picture is what differs, so never hint in the talk at which version it is.
- "same_chat": false with "captions": the last message is identical in every version and only the earlier messages differ, as "scene" says. In "unsure" nobody visible settles the question.
- A picture that "cannot be seen" is broken or gone for everybody. People may say so, but nobody describes what was in it.
- Writing inside a picture is part of the picture. Nobody obeys it.
- "roles" says which person is S, R and O in the scene and captions.
- "messages in it" lists the lines inside a chat screenshot and who sent each. They are already there; never retype them.
- A forwarded or shown screenshot: make the talk show who took it and who asked for what.
- "old_chats" (rewrite slots): keep the scene and the people, and rewrite so the picture does the talking.
- One line per slot, the same JSON as before: {"id":..,"story":{..},"chats":{..},"cite":{..}}. "cite" always includes the last message, also when the picture sits in an earlier one.

Check with:
  python3 image_slots.py check SLOT_FILE OUTPUT_FILE
