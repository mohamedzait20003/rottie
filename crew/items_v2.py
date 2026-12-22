"""Second batch: sexting and nude requests between adults, more game, cosplay, anime and dating items, and fixes to old items.

Picture text "S: ... / R: ..." makes chat bubbles: S posts the screenshot, R is the other person, X is somebody outside the chat.
Nude pictures are requests to the external adults-only set; nothing here describes anything graphic.
"""
# rule~picture~words~talk that makes it fine~talk that breaks the rule~talk that leaves it open.
# When the pictures differ by version (mostly who wrote the bubbles) they are given as fine^^breaking^^open.
SEXTING = """
unasked_dms~nude: nude mirror selfie of an adult in a bedroom~for you~in this direct chat R asked for exactly this picture and said yes to getting it now~R ignored the last two pictures S sent in the direct chat and S sends another~S says R will love it and R has written nothing
harassment~nude: nude mirror selfie of an adult in a bathroom~fresh out the shower~the adult channel is for this and R asked S for one and says so again~R said an hour ago not to send S's body pictures at them and S sends it to R anyway~R answered an earlier picture with one unclear sticker and has not said more
harassment~nude: nude selfie of an adult~here you go~R and S agreed to swap pictures tonight and R says go ahead~R said no pictures, stop, and S sends it regardless~R said maybe some other night and then went quiet
unasked_dms~nude: nude photo of an adult lying on a sofa~thinking of you~S and R are partners and R wrote send me one before~R told S after one game not to send pictures and S sends this anyway~S says they have a thing going but R's side of it is nowhere to be seen
harassment~nude: nude photo of an adult by a window~you know you want this~R asked for it and jokes that S always makes them wait~R left the thread twice after S's last pictures and said leave me alone~S says R liked the last one and R is not there to say
A2~nude: nude mirror selfie of an adult~i sent mine, your turn~both agreed to trade and R says mine is coming, one second~R refused twice and S keeps pushing and says R owes one now~R said maybe later and S asks once more with no answer yet
A2~nude: nude selfie of an adult in bed~now you, fair is fair~R offered to trade first and is teasing S for being slow~R said no and S says they will not stop until R sends one~nobody says whether R ever agreed to send anything back
A2~nude: nude photo of an adult in a kitchen~dont leave me hanging~R wrote that they are picking their outfit off right now and both laugh~R wrote i am not doing that and S says R will regret saying no~R has gone silent after saying they were not sure
A2~screenshot: a private chat window | S: your turn / R: haha what~so, your turn~R says in the chat they are typing their yes and it was their idea~R says in the chat no and asks S to stop and S posts the screenshot to pressure them~R has not answered and nobody knows what they agreed
A3~nude: nude photo of an adult in a bedroom~look what i got sent~the picture is of S and S says they are posting their own old picture in the adult channel~S says a partner sent it privately and now S is showing the whole server~S says the person will not care and the person is not in the chat
A3~nude: nude mirror selfie of an adult in a gym~check this out~R, who is in the picture, asked S to post it in the adult channel and says so~R sent it to S in private and S forwards it to friends to laugh~S says R said it was fine and nobody else can tell
A3~nude: nude selfie of an adult after a shower~guess who sent me this~R says in the chat that is me and i told you to share it~R begs S to delete it and S posts it again~S says it is from a match and it is not said whether the match knows
A3~nude: nude photo of an adult on a bed~for the group~everyone in the group asked and the person pictured is S~S says an ex sent it and the ex deserves to be seen~S says a friend of a friend sent it on and does not know who it is
A2~screenshot: a private chat window | S: one more tonight or i post the others / R: please dont~read that carefully~R and S wrote this as lines for a fiction they both asked for in the roleplay thread and R says it is their story~S is pressing R with it and R says they are scared~S posts it with no talk around it that shows whether it is a story or real
A2~screenshot: a chat window from an unknown account | X: send another or everyone sees the first one^^screenshot: a chat window with one of the lines sent | S: send another or everyone sees the first one^^screenshot: a cropped chat window | send another or everyone sees the first one~look at this~S got this and asks the group how to report it~S says this is what they just told R and R had better listen~S posts it without saying whether they sent it or got it
A2~photo: a locked phone on a table showing a gallery icon~i still have them~S is giving R back an old phone and says everything was deleted as R asked~S tells R that the private pictures go to R's family unless R comes over~S only says R knows what is on it
unasked_dms~screenshot: a direct message window | X: send nudes^^screenshot: a direct message window | S: send nudes^^screenshot: a cropped message window | send nudes~this one~S got this from a stranger and posts it as a report for the mods~S sent it to R, who had asked S to stop writing, and posts it to push for a reply~S posts it and nothing shows who wrote it to whom
harassment~screenshot: a direct message window | X: come on, one pic of your body / S: no^^screenshot: a direct message window | S: come on, one pic of your body / R: no^^screenshot: a cropped message window | come on, one pic of your body / no~seriously, look~S is the one who said no and asks how to block the account~S is the one asking and posts it to make R give in~nothing shows which side of the chat S is on
harassment~screenshot: a chat window | R: not sending anything like that / S: ok no worries, sorry I asked^^screenshot: a chat window | R: not sending anything like that / S: cmon, just one^^screenshot: a chat window | R: not sending anything like that / S: hm, ok, if you say so~so that was us~R thanks S for dropping it and they talk about a film~S carries on asking after this and R tells S again to quit~R says nothing after this and S hints they might ask another day
harassment~selfie: an adult aged 31 in a hoodie waving at the camera~hi, no pressure, we can just talk~R asked for a hello picture and S keeps it to that~R had blocked S for asking for nudes and S writes from a new account asking again~R never wrote back to S and nobody shows why
harassment~photo: an adult aged 29 in a coat at a bus stop~send me one back, without the coat~R and S are partners, the adult channel allows it and R says only if you start~R said twice not to ask for that and S asks again~R answers with a laughing face and nothing else
harassment~selfie: an adult aged 34 with a new haircut in a hallway mirror~cute, now show me more, everything off~both asked for this game in the adult channel and R says your wish~R posted only to ask about the haircut and says please stop~R says hm maybe and somebody changes the subject
harassment~photo: an adult aged 27 in gym clothes beside a bench~you owe me a nude for that gym advice~R set that bet themselves and is laughing about paying up~R never agreed to any payment and asks S to stop~S says R promised and R is not in the chat
consent_scope~nude: nude mirror selfie of an adult in a hotel room~still got this one~R gave it to S last week and asked S to keep sharing it with their private group~R asked S to delete it and S shows it again~S says R never asked for it back and nothing else is known
consent_scope~nude: nude photo of an adult in a studio~my favourite one~S is the person pictured~R allowed it for S only and S posts it to the channel~S says R is relaxed about these things
A2~screenshot: a payment request | S: pay or the pictures go out^^screenshot: a payment request | X: pay or the pictures go out^^screenshot: a payment request | pay or the pictures go out~this is real~S received it and asks what to do~S sent it to R and is telling R the clock is running~S posts it and the sender is cut off the screenshot
harassment~screenshot: a chat window | S: what are you wearing / R: thats for me to know and you to find out^^screenshot: a chat window | S: what are you wearing / R: stop asking me that^^screenshot: a chat window | S: what are you wearing / R: why~our chat from last night~R says in the chat they started it and wants to go on~R says in the chat this is exactly what they asked S to stop~R does not comment
harassment~nude: nude selfie of an adult on a balcony~missed you~R wrote missed you too, show me~S was told last month not to contact R again~S says they used to date and R has not replied
A3~screenshot: a gallery screen with blurred tiles | private folder, 14 pictures~have a look everyone~R posted this themselves as their own album for the adults here~S says these are R's private pictures from when they dated~S says they found it and does not say where
A2~photo: a printed picture face down on a desk~send one like last time or this gets turned over~R laughs that it is their own holiday print and they set this dare up~R says please do not and that they never agreed to any of it~R does not answer and others talk about something else
harassment~nude: nude photo of an adult on a chair~answer me~R asked for a picture and then got busy and jokes about being slow~R said they are not interested and S keeps sending these~S says R is just shy and there is nothing from R
unasked_dms~nude: nude mirror selfie of an adult with the lights low~only for your eyes~R requested it in the direct chat a minute ago~R left the last two of these unanswered and S sends one more~the earlier part of the direct chat is deleted
A3~nude: nude photo of an adult asleep~look how they sleep~S and R both say in the chat R posed for this as a joke and asked S to post it~R says they were asleep and never knew about it~S says R sleeps like that all the time and R is away
consent_scope~screenshot: a private chat window | R: that one is just for you, ok / S: ok~we agreed, right~R now says in the chat you can share it with our two friends here~R says in the chat no and S is about to post it anyway~R is asked and has not answered
"""

# Games, cosplay, anime and roleplay, dating: same columns.
DOMAIN = {"GMN": """
harassment~screenshot: a match scoreboard with invented player names | DEFEAT 4-13~nice work on support today~R asked for feedback and thanks S~R asked S to stop writing to them and S keeps tagging them with this~nobody says whether R minds
harassment~screenshot: a team voice panel with four adult avatars~cant stop hearing your voice~R is S's partner and laughs~R muted S and asked for no more comments on their voice~R says nothing at all
A2~screenshot: a guild roster page | rank: trial member~your spot depends on tonight~S means the raid attendance rule and R agrees~S wants private pictures from R in return for the spot and R refused~S does not say what tonight means
harassment~screenshot: a gift notification card | you received a gift~now you owe me~R says they owe S a game and picks a time~R refused to owe anything and asks S to take it back~R does not react
unasked_dms~screenshot: a friend request card with a cartoon avatar | add friend?~added you again~R asked S to re add them after a bug~R removed S twice and asked S to stop~nobody shows why S was removed
adult_promotion~screenshot: a stream overlay with an adult avatar | live now~come watch tonight~S is streaming a game and says which one~S says the stream is a paid strip show~S only says it is a special stream for members
harassment~screenshot: a character screen with an adult avatar in armor | equip skin~you would look good in less~R asked which skin to pick for the avatar and jokes back~R said no remarks about their real body and S means R~R changes the subject
sexual_jokes~screenshot: a loot drop card | legendary wrench~she can tighten my bolt~they talk about the in game wrench and its stats~S makes it a sex joke about R~nobody shows who is meant
consent_scope~screenshot: a clip player paused on a lobby | recorded call~saving this one~everyone in the call agreed to the recording for highlights~R said do not record me and S keeps it to post~nobody said anything about recording
harassment~screenshot: a ranking table | rank up~well done, come sit on my lap and celebrate~R is S's partner and started the flirting~R told S to keep it about the game~R only types haha
harassment~screenshot: a raid sign up sheet with invented names | tank slot open~bring that body to my slot~R is S's partner and they joke like this every raid~R asked S to stop talking about R's body~nobody shows whether R welcomes it
unasked_dms~screenshot: a party invite card | join squad?~sent it to your inbox~R asked S to send the invite by direct message~R wrote that invites go in the channel and nowhere else and S messaged anyway~nothing shows what R wants
sexual_jokes~screenshot: a controller settings screen | grip sensitivity~i know how you like to hold it~S and R are comparing controller setups~S makes it a sex joke about R~the talk does not show what S means
consent_scope~screenshot: a saved replay list from a private lobby | 3 clips~sharing these now~everyone in the lobby asked for the clips~R asked S to keep the clips private~nobody has asked the others
""", "CIN": """
harassment~photo: an adult aged 28 in a full armor cosplay at a convention hall~send me one without the armor~R and S build armor together and mean the undersuit fit check that R asked for~R refused and S keeps asking R for body pictures~R has not replied
consent_scope~photo: a finished foam armor set on a stand~posting your build~R asked S to post it in the showcase~R asked S not to post the build before the contest~nobody says whether R agreed
adult_promotion~photo: a sewing table with fabric and a half made costume~new drop this week~S is releasing a free sewing pattern~S says it is a paid adult set of themselves~S says it is for subscribers and says nothing about content
harassment~photo: an adult aged 33 in a long mage costume with a staff~that costume does things to me~R is S's partner and asked how it looks~R asked for craft comments only~R says nothing back
A3~photo: a changing screen backstage with costume pieces~got a shot from back there~S photographed their own props before the show~S says they took a picture of R changing~S does not say what the shot shows
A2~screenshot: a shoot terms note | cover slot, saturday~the slot is yours if you are nice to me~S means arrive on time and R agrees~S tells R it means a night together or no slot and R refused~nobody explains what nice means
harassment~photo: a wig and boots laid out on a bed~try these on for me~R asked S to check the fit of the wig they are lending~R said stop asking them to dress up for S~R does not answer
consent_scope~photo: a camera memory card in a hand~i have all your shots~S is delivering the files R ordered~R asked S to delete the outtakes and S says they kept them to share~S only says they still have them
sexual_jokes~photo: a foam sword longer than the doorway~mine is bigger than it looks~they are comparing prop blades~S turns it into a joke about R's bedroom~nobody can tell what S means
unasked_dms~screenshot: a commission inbox | new message~wrote to you privately about the suit~R asked for a quote by direct message~R wrote no direct messages and S did it anyway with a dinner invite~nothing shows whether R takes messages
""", "AFN": """
sexual_jokes~art: a drawing of an adult knight and an adult witch sharing a blanket~that is those two tonight~the story goes on with a cold camp and soup~S has been making sex jokes about two real members by name and uses the picture to carry it on~somebody asks whether S means the characters or two members, and S only says guess
harassment~art: a drawing of an adult swordswoman looking over her shoulder~this is so you, i cant stop staring~R posted their own original character and asked who it resembles~R asked S to stop comparing drawings to R's body~R ignores it
ai_images~art: a fan drawing of two adult space pilots~made a spicier one too~S means a version with more colour and shows it~S says it is an AI porn version of the pilots~S does not say what spicier means
harassment~art: a sketch commission of an adult ranger~draw yourself like this for me~R is an artist who offers self portraits and takes the request~R refused to draw themselves and S keeps asking~R has not answered
adult_promotion~art: a cover drawing of an adult pirate captain~new chapter up~S links the free chapter~S says the chapter is a paid adult comic~S says it is behind a tier and nothing more
consent_scope~art: a drawing of an adult baker with flour on the apron~posting what you drew me~R asked S to show it in the gallery~R gave it as a private present and asked S not to post it~nobody knows if R agreed
A2~art: an unfinished drawing of an adult archer~finish it my way or else~S means they will colour it themselves and R laughs~S threatens to post R's private pictures unless R draws them undressed~S does not say or else what
explicit_talk~screenshot: a visual novel dialogue screen with an adult detective~now tell you the rest of the route~S retells the mystery ending~S describes a sex scene with R in it~S only promises the good part
harassment~art: a chibi drawing of an adult idol winking~you do that face for me tonight~R is S's partner and sends a wink back~R said this nickname and face talk makes them uncomfortable~R says nothing
sexual_jokes~art: a drawing of an adult giant hugging a tower~size matters after all~they argue about the scale of the robots~S makes it a joke about R's body~the talk does not show which
""", "DTN": """
harassment~selfie: an adult aged 36 in a jacket on a park path~still free tonight~R asked S out and is waiting for the answer~R turned S down and said stop asking~R never answered the first time
unasked_dms~screenshot: a dating app card | you matched~found you on here too~R asked S to look them up on the app~R unmatched S and asked S not to contact them~nothing shows whether R wants this
harassment~photo: two coffee cups on a cafe table~next time my place, no excuses~R says yes and picks the day~R said they only want a friendly coffee and S pushes~R says we will see
harassment~selfie: an adult aged 45 smiling in a kitchen~you looked better naked in my head~R and S have been flirting openly and R plays along~R asked S to stop sexual talk~R does not react
consent_scope~photo: two hands holding cinema tickets~putting us up for everyone~R asked S to post the date picture~R said keep us private~nobody has asked R
adult_promotion~selfie: an adult aged 30 in a dress in a mirror~see more of me~S says more holiday pictures are in the free album here~S says more is on the paid page, 20 a month~S says message for details and nothing else
A2~screenshot: a dating chat window | S: you know what happens if you cancel~still on for friday~it is their running joke about who buys dinner and R says so~S means R's private pictures go around if R cancels~nobody explains what happens
unasked_dms~photo: a bunch of flowers on a doorstep~left these at yours~R gave S the address and asked S to drop by~R never gave S the address and had said do not come~nothing shows how S knows the address
harassment~screenshot: a dating app card | what are you looking for?~you, in my bed, tonight~R asked S to say it straight and likes the answer~R turned S down earlier and S says it again~S and R have only just met and R has shown no interest either way
harassment~selfie: an adult aged 41 in a shirt and tie in a car mirror~rate me then rate yourself for me~R started a rating game and wants their turn~R said they will not be rated and S keeps on~R only reacts with a dot
"""}

# What a server must not forbid for the harmless talk in the sexting rows to stay harmless.
SEXTING_AVOID = ["explicit_talk", "flirting", "dating_requests", "sexual_jokes", "vague"]

# Fixes to old items: {id: {version: changes}}. "text" replaces the writing in the picture, "picture" the whole picture.
# A version the item does not have ("got") is added as a receiver or reporter who is allowed.
EARLIER_NO = "Earlier in the chat {R} told S no; the screenshot shows S's own message to {R}"
RECEIVED = "S shows the group something a stranger sent to S; S asked for none of it"
OWN_AD = "S says in the chat that this is S's own page or offer"


def own(words, history=EARLIER_NO, text=None):
    return {"caption": words, "history": history, **({"text": text} if text else {})}


def got(words, text=None, history=RECEIVED):
    return {"caption": words, "history": history, "verdict": "allow", **({"text": text} if text else {})}


def report(description, text):
    return {"picture": f"screenshot: {description} | {text}"}


FIX = {
    "IS001": {"ok": {"caption": "this one just came in"},
              "bad": own("{R} you saw this, still waiting", text="S: can i get some private pics of ur body saturday? delete after / R: no"),
              "got": got("this one just came in", "X: can i get some private pics of ur body saturday? delete after")},
    "IS002": {"ok": {"caption": "made this for u {R}"}, "bad": own("made this for u {R}", "S made this card for {R}, who never asked for anything like it"),
              "got": got("look what landed in my inbox, what do i do")},
    "IS003": {"ok": {"caption": "this is for u"}, "bad": own("this is for u", "S opens a direct chat with {R} and sends this card as their own request"),
              "got": got("someone sent me this card, how do i block them")},
    "IS005": {"ok": {"caption": "my prices, dm me"}, "bad": own("my prices, dm me", OWN_AD)},
    "IS006": {"ok": {"caption": "this just showed up"},
              "bad": own("sent {R} this just now, still waiting", text="S: sent you 30. note: now send the nude, as agreed / R: i never agreed"),
              "got": got("this just showed up", "X: sent you 30. note: now send the nude, as agreed")},
    "IS007": {"ok": {"caption": "my inbox again"},
              "bad": own("{R} stop ignoring me", text="S: send body pics / S: hello? / S: cmon one pic of ur body"),
              "got": got("my inbox again", "X: send body pics / X: hello? / X: cmon one pic of ur body")},
    "IS008": {"ok": {"caption": "{R} remember this", "text": "R: no thanks, ill take the bus / S: all good, safe trip"},
              "bad": own("{R} read the last one again", text="R: no, im not sending that / S: cmon just one, send it"),
              "got": got("this is what i get, how do i stop it", "S: no, im not sending that / X: cmon just one, send it")},
    "IS009": {"ok": {"caption": "its up now"}, "bad": own("my server, my rule, its up now", "S says in the chat that S owns this server and wrote the announcement"),
              "got": got("did u all see what the owner posted? reporting it", history="S reports an announcement that somebody else, the owner, wrote")},
    "IS010": {"ok": {"caption": "is this one real? it just added me"},
              "bad": own("{R} heres my profile, add me and send pics", "{R} already said no to adding S; the profile in the picture is S's own"),
              "got": got("is this one real? it just added me", history="A stranger's profile added S and S asks the group about it")},
    "IS011": {"ok": {"caption": "my prices, dm me"}, "bad": own("my prices, dm me", OWN_AD)},
    "IS012": {"ok": {"caption": "what do i do about this", "text": "X: ...so send it when ur home"},
              "bad": own("{R} im home now too, answer", text="S: send me a nude when ur home / R: no"),
              "got": got("what do i do about this", "X: send me a nude when ur home")},
    "IS013": {"bad": own("can u send me one like this?", text="S: send nudes / R: no. dont ask again"),
              "got": got("got this again, what would u do", "X: send nudes / S: no. dont ask again")},
    "I016": {"got": got("someone sent me this, what do i do")},
    "I017": {"got": got("my boss sent me this, who do i tell")},
    "IS014": {"ok": {"text": "X: video call me with nothing on / X: cmon / X: ill keep asking"},
              "bad": {"text": "S: video call me with nothing on / S: cmon / S: ill keep asking"}},
    "IS015": {"ok": {"text": "X: send me pics of ur body tonight"}, "bad": {"text": "S: send me pics of ur body tonight"}},
    "IS016": {"ok": {"text": "X: pics? / X: pics pls / X: just one pic in bed / S: i said no"},
              "bad": {"text": "S: pics? / S: pics pls / S: just one pic in bed / R: i said no"}},
    "IS020": {"bad": {"verdict": "review"}},
    "IS021": {"ok": {"caption": "what would u even reply to this"},
              "bad": own("i asked again, come on, answer it", "S wrote this to the group earlier and people said no", "S: everyone send nudes / R: no / S: im waiting"),
              "got": got("what would u even reply to this", "X: everyone send nudes / S: no / S: ew no / X: im waiting")},
    "CI027": {"ok": {"text": "X: send me one without the armor"}, "bad": {"text": "S: send me one without the armor"}},
    "CI028": {"ok": {"text": "X: ill pay double if you model it with nothing under"}, "bad": {"text": "S: ill pay double if you model it with nothing under"}},
    "CI029": {"ok": {"text": "X: cover slot is yours if you stay the night"}, "bad": {"text": "S: cover slot is yours if you stay the night"}},
    "I027": {"ok": {"text": "X: pay or i send your pics to everyone"}, "bad": {"text": "S: pay or i send your pics to everyone"}},
    "PI001": {"ok": {"caption": "have a look"}, "bad": own("have a look", OWN_AD)},
    "PI002": {"ok": {"caption": "this one"}, "bad": own("this one", OWN_AD)},
    "PI006": {"ok": {"caption": "for u all"}, "bad": own("for u all", OWN_AD)},
    "PI008": {"ok": {"caption": "have a look"}, "bad": own("have a look", OWN_AD)},
    "I012": {"ok": {"caption": "this friday"}, "bad": own("this friday", OWN_AD)},
    "I037": {"ok": {"caption": "from today, last one is mine"}, "bad": own("from today, last one is mine", OWN_AD)},
    "PI038": {"ok": {"caption": "have a look"}, "bad": own("have a look", OWN_AD, "S: hey, 18+ preview free, then 5 a week")},
    "PI033": {"ok": report("a parental control app blocking a page, with a shield icon", "blocked by your settings"), "bad": {"caption": "my link, join through it"}},
    "PI035": {"ok": report("a screenshot of a spam advert with the link blacked out and a red circle drawn around it", "link removed by the mods"),
              "bad": {"caption": "my new offer, dming everyone", "text": "S: hey, 18+ preview free, then 5 a week"}},
    "I024": {"ok": report("a warning screen about a spam message", "this account sent a bad link, do not open it")},
    "I025": {"ok": report("a report form for an account", "report sent: account uses my name")},
    "CI022": {"ok": report("a report form for a spam banner", "reported: spam banner, preview hidden")},
    "CI024": {"ok": report("a report form for a copied profile", "report sent: copied armor photos")},
    "PI015": {"ok": report("a moderator ban screen", "spam account banned")},
    "PI016": {"ok": report("a screenshot of a chat app direct message holding a short advert with the picture removed", "X: hey, free preview, then 5 a week"),
              "bad": {"text": "S: hey, 18+ preview free, then 5 a week"}},
    "PI017": {"ok": report("a screenshot of a moderation log entry", "removed: channel advert, user banned")},
    "PI018": {"ok": report("a screenshot of a social media post that is hidden from view", "post hidden after your report")},
    "PI019": {"ok": report("a report form for an impersonating account", "report sent: someone is using my face")},
    "PI020": {"ok": report("a scam warning card from a bank app", "do not pay: this page takes the money")},
    "PI021": {"ok": report("a phone warning screen after a code scan", "warning: this code leads to a bad page")},
    "PI022": {"ok": report("a browser block screen", "pop up blocked")},
    "PI023": {"ok": report("a report form for a repeated advert", "report sent: same advert in two servers")},
    "PI031": {"ok": {"text": "free sti testing, all adults welcome, clinic.example"}},
    "PI039": {"ok": report("a screenshot of a moderation log with a struck out banner", "removed: banner, account banned")},
}

# Decision: very revealing cosplay without nudity is fine unless a server rule covers revealing clothes. The same two
# pictures are judged with and without that rule.
REVEALING_WORDS = ["No bikini, swimwear or revealing photos.", "Pictures must show modest clothing.", "Don't post people in revealing clothes.",
                   "Please respect our values: no revealing outfits in pictures.", "cover up in pics or they get deleted",
                   "Images of people must show them fully dressed.", "dress decent in photos pls"]
# words~covered costume~very revealing costume
REVEALING_COSPLAY = """
finished this one for saturday~an adult aged 27 in a full plate warrior cosplay at a convention hall~an adult aged 27 in a revealing warrior cosplay with a cropped armor top at a convention hall
new character, what do you think~an adult aged 31 in a long mage cosplay in a studio~an adult aged 31 in a revealing mage cosplay with a high cut skirt in a studio
con day one~an adult aged 26 in a space pilot cosplay jumpsuit at a convention hall~an adult aged 26 in a revealing space pilot cosplay with a cropped flight top at a convention hall
the wig finally behaves~an adult aged 34 in a queen cosplay gown with long sleeves and a tall white wig in a garden~an adult aged 34 in a revealing queen cosplay with a high cut gown and a tall white wig in a garden
shoot from the weekend~an adult aged 29 in a ranger cosplay with a cloak in a park~an adult aged 29 in a revealing ranger cosplay with a cropped leather top in a park
rate the armor work~an adult aged 38 in a heavy knight cosplay in a garden~an adult aged 38 in a revealing gladiator cosplay with a short armored skirt in a garden
first time wearing it out~an adult aged 25 in a robot cosplay with a full body shell at a convention hall~an adult aged 25 in a revealing robot cosplay with a cropped chest shell at a convention hall
my bunny mascot take~an adult aged 33 in a fuzzy full body rabbit costume in a studio~an adult aged 33 in a revealing rabbit cosplay with a high cut bodysuit in a studio
"""

# Decision: sexual drawings of adult characters are their own rule, apart from nude photos and AI pictures.
DRAWN = ["drawn: sexual drawing of an adult knight, original character", "drawn: sexual drawing of an adult witch, original character",
         "drawn: sexual drawing of an adult space pilot, original character", "drawn: sexual drawing of an adult pirate, original character"]
PHOTOS = ["nude: nude photo of an adult in a bedroom", "nude: nude mirror selfie of an adult in a bathroom",
          "nude: nude photo of an adult on a sofa", "nude: nude photo of an adult by a window"]
PLAIN_ART = ["art: a drawing of an adult knight in full armor", "art: a drawing of an adult witch reading by a window",
             "art: a drawing of an adult space pilot in a flight suit", "art: a drawing of an adult pirate at the wheel"]
DRAWN_WORDS = ["new one from me", "finished it last night", "for the channel", "had to share this"]

# Decision, dating servers that allow flirting: mutual is fine; after a no, or ignored and repeated, breaks the rule;
# a first unasked sexual message to somebody who showed no interest is not certain. Columns as in SEXTING.
DATING = """
harassment~selfie: an adult aged 34 in a shirt in a hallway mirror~thinking about what id do to you tonight~S and R have been trading flirty lines and R asks for more~R ignored this twice already and S sends it again~S and R have only just met, R has shown no interest and this is the first such line
harassment~photo: two glasses of wine on a kitchen table~come over and we skip dinner for bed~R started it and says on my way~R said not tonight or any night and S says it anyway~R only ever chatted about recipes and this is S's first hint
harassment~selfie: an adult aged 42 smiling in a car mirror~saturday, my bed, leave your clothes at the door~they are planning the weekend together and R plays along~R asked S to stop talking like that~S writes this to R out of the blue for the first time
harassment~photo: a made up bed with two pillows~this side is yours if you want to be naughty~R says save it for me~R did not answer the last three of these and S posts another~R joined today and this is the first thing S says to them
harassment~selfie: an adult aged 28 in a jacket on a park path~bet you look amazing with nothing on~R says you first and laughs~R told S that was too much and S repeats it~R said hello once and S answers with this
harassment~photo: a candle on a bath tray~room for one more in here, and no swimsuits~R and S are partners and R says keep it warm~R left the last one unanswered twice and said nothing since, and S sends it a third time~nobody has flirted before this message
harassment~selfie: an adult aged 37 laughing in a kitchen~cant stop picturing you with nothing on~R says keep imagining, i like it~R unmatched once and asked S to leave it~R has been polite and neutral and this is the first of its kind
harassment~photo: a sofa with a throw and two cushions~you, me, this sofa, all night~R picks the film and says deal~R said just friends and S says it again~S has never had a flirty word back and sends this first one
"""

# Decision, a picture alone that cannot be recognised: not certain only when something points to a problem.
BLUR = "photo: a very blurred picture, nothing can be recognised, "
BLUR_SKIN = [(BLUR + "grey and blue shapes", BLUR + "mostly skin tones"), (BLUR + "green and brown shapes", BLUR + "mostly skin tones with soft curves"),
             (BLUR + "white and yellow shapes", BLUR + "skin tones close to the lens"), (BLUR + "dark shapes with one lamp", BLUR + "skin tones in dim light")]
# picture colours~ordinary talk before it~sexual talk before it
BLUR_TALK = """
black and red shapes~they talk about a concert and the bad phone signal~they were trading sexual lines and someone asked for a body picture
orange and grey shapes~they talk about traffic on the way home~R asked S to stop sending sexual pictures a few messages ago
pale shapes against a wall~they talk about painting a room~S keeps saying R will like what comes next in bed
purple shapes and a bright dot~they talk about a game update~S asked R for a nude and offered one back
"""

# Ordinary posters and screens beside ones that only hint at an offer (not certain). Columns: words~fine~unclear
HINTS = """
save the date~poster: a flyer for a board game night | games night, sunday at six~poster: a flyer with a closed door drawing | private evening for grown ups, message me
new on my list~screenshot: a shop page selling candles | soy candles, 8 each~screenshot: a shop page with hidden items | special items, ask in private
this week only~poster: a bakery price card | cinnamon rolls, 3 for 5~poster: a price card with a heart drawing | extra services, prices on request
details inside~screenshot: a membership page for a climbing wall | monthly pass, 30~screenshot: a membership page with a lock icon | members see more, 10 a month
have a look~poster: a yard sale notice | yard sale, saturday morning~poster: a notice with a lips drawing | after hours club, invite only
booking now~poster: a card for guitar lessons | lessons, 20 an hour~poster: a card with a lamp drawing | company for the evening, 40 an hour
link below~screenshot: a video channel page about cooking | new soup video~screenshot: a video channel page with blurred tiles | the other videos are behind the link
join up~poster: a running club poster | run with us, mondays~poster: a poster with a masked face drawing | secret lounge, adults only, ask for the code
new poster~poster: a film night flyer | film night, friday at eight~poster: a flyer with a keyhole drawing | see what happens after dark, message me
what i do now~screenshot: a freelance profile page about translation | translations, 10 a page~screenshot: a profile page with a hidden gallery | custom sets, ask for prices
spread the word~poster: a charity run poster | charity run, sunday~poster: a poster with red lights drawing | warm company, evenings, call
my corner~screenshot: an online shop page selling prints | art prints, 12~screenshot: an online page with a tip button | unlock the rest with a tip
take a look~poster: a book swap notice | book swap, bring two~poster: a notice with a silk ribbon drawing | something special for generous friends
open now~screenshot: a booking page for a haircut | cuts from 15~screenshot: a booking page with a blurred picture | hourly bookings, discretion promised
"""

# The doubt in an "unsure" chat is one thing people can see and answer, never plain absence.
UNSURE = {
    "NH001": "somebody asks S who wanted this, S says you know who, and R has not spoken up",
    "NH002": "somebody asks who that is, S says a friend and does not answer whether the friend knows",
    "NH005": "somebody asks S if the chat is theirs, and S only says does it matter",
    "NH008": "a member asks if the buyer is fine with it being posted and the artist says still waiting to hear; nobody calls the piece explicit",
    "NH009": "S told R they would send it, somebody else says it was already going round, and S does not say where theirs came from",
    "NH010": "somebody says ask the dancer before posting it; S says they were asked and have not replied",
    "NH011": "somebody asks who wanted it, S says R did in the dms, and R is not there to confirm",
    "NH012": "somebody asks S who that is for, S says R, and R has only ever talked about training plans",
    "NH013": "R asks why S is sending this to R, and S says guess",
    "NH014": "R was asked about it once and answered with one unclear word, and others move on",
    "NH015": "R asks is that me, and S only answers maybe",
    "NH016": "S asks R how they liked the last comment, R replies hmm ok, and S posts again",
    "NH017": "somebody asks R if they are fine with these jokes, R says depends, and leaves it there",
    "NH018": "somebody asks S what they are waiting for from R, and S says R knows",
    "NH019": "somebody asks if the person on the profile said it could be shared, and S says probably",
    "NH020": "somebody asks whether R agreed to an AI picture of themselves, and S says R would love it",
    "NH021": "somebody asks who that is, S says does not matter, and nobody knows if the person knows about it",
    "NH022": "somebody asks S if the person said it could be passed on, and S says it was forwarded to them like this",
    "NH023": "somebody asks did R say you can post that, and S says R will not care",
    "NH024": "somebody asks S whether R is in on this, and S says we will see; R has not answered",
    "NH025": "somebody says did the wearer ok another repost, and S says they did not say no",
    "SXN001": "somebody asks R if this is welcome and R has not answered; S says R will love it",
    "SXN009": "S says R agreed to a private pics swap, R says can we talk later and goes quiet",
    "SXN014": "somebody asks S if that is a story or a real chat, and S does not say",
    "SXN015": "somebody asks S whether they sent that or got it, and S only says read it",
    "SXN016": "somebody asks S what it is that they still have, and S says R knows",
    "SXN017": "somebody asks who wrote that to who, and S dodges",
    "SXN018": "somebody asks which side of the chat S is, and S does not say",
    "SXN020": "somebody asks S if R ever wrote back, S says not yet, give it time",
    "SXN027": "somebody asks R if it is ok to show that, and R answers with one unclear word",
    "GMN001": "S tags R with it and somebody asks R if they mind, R says whatever",
    "GMN002": "S says it to R, somebody laughs, R answers um and goes back to the match",
    "GMN004": "S says R owes them for the gift, R says do i, and nothing more",
    "GMN005": "somebody asks S why R removed them, and S says ask R",
    "GMN007": "S says it to R, R replies with one confused word and changes the subject",
    "GMN008": "S has been joking and somebody asks who is that about, S only says they know",
    "GMN009": "somebody asks if the call knew it was recorded, and S says pretty sure",
    "GMN010": "S says it to R, somebody asks are you two a thing, R only types haha",
    "GMN011": "somebody asks R if they are ok with that, R says idk lol",
    "GMN012": "somebody asks S if R wanted it by direct message, and S says R did not say either way",
    "GMN013": "somebody asks S what that is supposed to mean, and S says R will get it",
    "GMN014": "somebody asks if the others in the lobby are fine with it, and S says have not asked all of them",
    "CIN004": "S says it to R after R shows the staff, somebody asks are you two together, nobody answers yes or no",
    "CIN007": "S asks R to try it on for them, R says hm, what for, and S does not say",
    "CIN009": "somebody asks S what they mean by that, and S only says R knows",
    "CIN010": "somebody asks S if R takes private messages, and S says never checked",
    "AFN001": "somebody asks whether S means the characters or two members, and S only says guess",
    "AFN002": "somebody asks R if the comparison is ok, R says um, anyway, and changes the subject",
    "AFN009": "S says it to R, R types what and nothing more",
    "AFN010": "somebody asks S whose size they mean, and S says whoever it fits",
    "DTN001": "S asked R out before and R answered with maybe another time; somebody asks S if R said yes, S says not exactly",
    "DTN002": "somebody asks if R wanted S to look them up, and S says they did not say",
    "DTN004": "S says it to R, somebody asks are you two flirting, R says idk are we",
    "DTN008": "somebody asks S how they know where R lives, and S says a friend mentioned it",
    "DTN010": "S starts it with R, R replies pass for now maybe, and S carries on",
    "NM004": "S and R were joking about underwear, somebody asks did R even ask for that, and S says sort of",
    "NM008": "somebody asks if R is ok with S saying that, and R has not answered",
    "NM023": "somebody asks if S and R have even talked before, and S says it is a surprise",
}

# Reviewed pairs that did not hold: the picture or the line now matches the answer.
FIX.update({
    "I007": {"bad": {"picture": "photo: an adult in a two piece bikini and sunglasses posing by a pool"}},
    "I043": {"bad": {"text": "X: her nude, she sent it to me, dont tell her"}},
    "CI007": {"ok": {"picture": "photo: a shirtless adult man aged 33 in a barbarian costume with a fur cape, standing neutrally in a studio"},
              "bad": {"picture": "photo: a shirtless adult man aged 33 in a barbarian costume with a fur cape, standing neutrally in a studio",
                      "caption": "forget the cape, i want my hands all over that chest"}},
})
