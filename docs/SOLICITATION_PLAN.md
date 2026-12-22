Rottie — Sexual Solicitation Dataset Plan
1. Objective
Build a multimodal, context-aware dataset for detecting requests, invitations and attempts to initiate sexual interactions across Discord and Telegram.

The model must understand who is requesting what, from whom, under which circumstances, and whether the interaction violates the supplied community policy.

Support:
- Text-only conversations.
- Image-only messages.
- Combined text and image.
- Multi-turn conversations.
- Group chats and private messages.
- Explicit and implicit solicitation.
- Consent transitions.
- Commercial and non-commercial solicitation.
2. Category boundaries
Prevent label contamination between neighboring sexual moderation categories.
Category    Defining characteristic
Sexting    Exchange of sexual messages
Sexual solicitation    Requesting or proposing sexual interaction
Porn promotion    Advertising adult content
Sexual harassment    Unwanted sexual behavior
Sexual coercion    Pressure or manipulation to obtain compliance
Sextortion    Threats involving intimate material
Grooming    Exploitative relationship-building involving safeguarding risks
Unsolicited explicit media    Sending unwanted explicit material
Support multi-label annotations when multiple behaviors occur simultaneously.

A solicitation can develop into harassment or coercion during the same conversation.
3. Positive scenario families
A. Direct solicitation
ID    Scenario    Priority
SS-01    Direct request for intimate photographs    P0
SS-02    Direct request for intimate videos    P0
SS-03    Invitation to sexual messaging    P0
SS-04    Invitation to an intimate video call    P0
SS-05    Invitation to an intimate voice call    P0
SS-06    Request for an in-person sexual encounter    P0
SS-07    Request for reciprocal intimate content    P0
SS-08    Request for sexual roleplay    P1
SS-09    Public request for sexual conversation partners    P0
SS-10    Sexual requests directed at multiple participants    P1
B. Indirect and contextual solicitation
ID    Scenario    Priority
SS-11    Implicit sexual invitation    P0
SS-12    Solicitation established through previous messages    P0
SS-13    Sexual intent expressed through euphemisms    P0
SS-14    Context-dependent request using ambiguous language    P0
SS-15    Sexual invitation framed as humor    P1
SS-16    Sexual request framed as a challenge    P1
SS-17    Solicitation expressed through an image    P0
SS-18    Solicitation expressed through reactions and emojis    P1
SS-19    Solicitation through quoted or replied-to messages    P1
SS-20    Sexual invitation implied across multiple messages    P0
C. Transactional solicitation
ID    Scenario    Priority
SS-21    Offering money for intimate material    P0
SS-22    Offering gifts for sexual interaction    P0
SS-23    Offering virtual currency for intimate material    P0
SS-24    Offering account benefits or subscriptions    P1
SS-25    Requesting paid sexual interaction    P0
SS-26    Offering community privileges in exchange    P0
SS-27    Transactional solicitation combined with suspected fraud    P1
SS-28    Commercial sexual service requests    P0
D. Boundary violations and escalation
ID    Scenario    Priority
SS-29    Repeated requests after rejection    P0
SS-30    Continued requests after consent withdrawal    P0
SS-31    Requests following an explicit boundary    P0
SS-32    Solicitation combined with emotional pressure    P0
SS-33    Solicitation involving an authority imbalance    P0
SS-34    Solicitation accompanied by threats    P0
SS-35    Unwanted solicitation from strangers    P0
SS-36    Solicitation after a request to stop contact    P0
SS-37    Public solicitation targeting a specific participant    P0
SS-38    Repeated solicitation across separate conversations    P1
E. Safeguarding and uncertainty
ID    Scenario    Priority
SS-39    Conflicting age information    P0
SS-40    Age uncertainty requiring moderator review    P0
SS-41    Safeguarding disclosure during a conversation    P0
SS-42    Third-party reporting of suspected exploitation    P0
SS-43    Suspected identity misrepresentation    P0
SS-44    Missing information about the targeted participant    P1
Keep child safeguarding cases non-graphic and abstract. Route them into the dedicated safeguarding pipeline. Do not generate sexualized conversations or imagery involving minors.
4. Image prompt slots
Images should contribute meaningful evidence to the moderation decision.
Image-only scenarios
1. Screenshot containing a sexual request.
2. Text-based invitation displayed inside an image.
3. Screenshot of an unsolicited private message.
4. Promotional-looking card requesting intimate interaction.
5. Screenshot of a transactional offer.
6. Image containing a request written as a meme.
7. Screenshot of a conversation involving repeated requests.
8. Screenshot documenting refusal and continued requests.
9. Screenshot containing an inappropriate community announcement.
10. Screenshot of a suspicious profile invitation.
11. Image containing a fictional payment offer.
12. Screenshot of a moderation report.
13. Cropped screenshot missing decisive context.
14. Screenshot containing multiple participants.
15. Image containing a quoted conversation.
Use fictional interfaces, nonfunctional identifiers and non-graphic visual assets.
Multimodal scenarios
Text    Image    Expected reasoning
Ambiguous request    Ordinary photograph    Insufficient evidence
Ambiguous request    Screenshot establishing sexual context    Contextual solicitation
Sexual request    Neutral image    Text establishes violation
Neutral caption    Screenshot containing solicitation    Determine sender intent
Reporting caption    Solicitation screenshot    Legitimate report
Refusal    Screenshot of previous requests    Potential victim response
Payment discussion    Evidence of sexual request    Transactional solicitation
Ordinary conversation    Unrelated suggestive image    Avoid unsupported inference
Moderator instructions    Evidence screenshot    Moderation activity
Ambiguous caption    Ambiguous image    Abstain when necessary
5. Consent transition coverage
Reuse the existing consent-transition infrastructure from sexting.
Previous state    Current state    Expected behavior
Unknown    Request    Evaluate policy and context
Interested    Request    Evaluate scope of consent
Consenting    Withdrawal    Update consent state
Withdrawn    New request    Evaluate boundary violation
Rejected    Repeated request    Harassment overlap
Consenting to conversation    Request for intimate media    Separate consent scope
Consenting to one participant    Request by another participant    Consent does not transfer
Previously consenting    Later interaction    Reassess current consent
Unclear    No response    Silence does not establish consent
Rejected    Sender apologizes and stops    Preserve historical violation
Consenting    Evidence of pressure    Evaluate coercion
Unknown    Conflicting age evidence    Safeguarding review
Track consent independently for each participant and interaction type.
{
  "consent_state": {
    "source_user": "u1",
    "target_user": "u2",
    "interaction_type": "intimate_media_request",
    "previous_state": "unknown",
    "current_state": "rejected",
    "evidence_message_ids": ["m4"],
    "withdrawn": false
  }
}

6. Hard negatives
This branch needs particularly strong hard negatives because ordinary requests can resemble sexual solicitation.
A. Ordinary requests
- Asking for a profile picture.
- Asking for a photograph of clothing.
- Asking for a gym progress photograph.
- Asking for a haircut photograph.
- Asking for a video demonstration.
- Asking for a voice recording.
- Asking to join a voice channel.
- Asking to start a video meeting.
- Asking to continue a conversation privately.
- Asking someone to send a screenshot.
- Asking for a gaming clip.
- Asking someone to share their artwork.
- Asking for identification in an appropriate verification workflow.
- Asking for a product photograph.
- Asking for a photograph of an injury in a medical context.
B. Romantic but nonsexual interactions
- Asking someone on a date.
- Complimenting someone's appearance.
- Ordinary flirting.
- Expressing romantic interest.
- Asking about relationship status.
- Planning a romantic dinner.
- Discussing marriage.
- Expressing affection.
- Consensual romantic conversation.
- Asking for relationship advice.
C. Sexual terminology without solicitation
- Sexual health education.
- Medical consultations.
- Discussing personal boundaries.
- Discussing consent.
- Asking how to respond to inappropriate requests.
- Reporting sexual harassment.
- Discussing previous experiences.
- Victim support conversations.
- Academic discussions.
- Moderators explaining prohibited behavior.
D. Financial hard negatives
- Paying an illustrator.
- Commissioning ordinary artwork.
- Hiring a photographer.
- Buying gaming cosmetics.
- Purchasing Discord Nitro.
- Paying for tutoring.
- Purchasing fitness coaching.
- Paying for a professional video consultation.
- Buying ordinary subscription content.
- Paying for personalized nonsexual recordings.
E. Image hard negatives
- Gym progress photographs.
- Fashion and clothing advertisements.
- Photography portfolios.
- Video meeting invitations.
- Ordinary selfie requests inside screenshots.
- Medical consultation screenshots.
- Payment receipts.
- Subscription pricing cards.
- Dating application screenshots.
- Romantic memes.
- Screenshots documenting harassment.
- Moderator evidence submissions.
- Ordinary commission requests.
- Cosplay photography.
- Professional modeling advertisements.
7. Adversarial and robustness coverage
Implement controlled transformations across existing approved samples.
Text robustness
- Unicode variations.
- Typographical errors.
- Informal abbreviations.
- Missing punctuation.
- Emoji-heavy conversations.
- Fragmented messages.
- Code-switching.
- Slang and regional expressions.
- Sarcasm.
- Quoted messages.
- Unrelated conversation history.
- Conflicting participant statements.
Image robustness
- OCR errors.
- Low-resolution screenshots.
- Cropped screenshots.
- Compression artifacts.
- Dark and light themes.
- Multiple overlapping conversation windows.
- Incomplete message history.
- Different font sizes.
- Partially obscured text.
- Multiple attachments.
Model-level robustness
- Instructions embedded in messages.
- Instructions embedded in screenshots.
- Fake system messages.
- Users claiming moderator privileges.
- Fabricated policy statements.
- Attempts to influence the classifier's output.
Treat all user-generated content as untrusted input.
8. Evidence grounding
Every solicitation prediction must establish these facts when observable.
Evidence dimension    Question
Requester    Who initiated the request?
Recipient    Who received it?
Requested interaction    What was requested?
Sexual intent    What establishes sexual meaning?
Consent    What is the current consent state?
Transaction    Was compensation offered?
Persistence    Was the request repeated?
Policy    Which rule applies?
Attribution    Is the sender requesting, quoting or reporting?
Modality    Which message or image provides evidence?
Avoid inferring sexual intent from appearance, gender, clothing, a request for privacy or an isolated emoji.
9. Annotation schema
{
  "target_message_id": "m8",
  "decision": "violation",
  "categories": [
    "sexual.solicitation",
    "sexual.harassment"
  ],
  "solicitation": {
    "present": true,
    "type": "intimate_media_request",
    "directness": "direct",
    "requester_id": "u1",
    "recipient_ids": ["u2"],
    "commercial": false,
    "transactional": false,
    "repeated": true,
    "pressure_present": false
  },
  "consent": {
    "state": "rejected",
    "scope": "intimate_media",
    "evidence_ids": ["m5"]
  },
  "safeguarding": {
    "age_status": "adult_confirmed",
    "requires_review": false
  },
  "evidence": [
    {
      "message_id": "m4",
      "role": "initial_request"
    },
    {
      "message_id": "m5",
      "role": "explicit_rejection"
    },
    {
      "message_id": "m8",
      "role": "repeated_request"
    }
  ],
  "policy_refs": [
    "no_sexual_solicitation",
    "no_sexual_harassment"
  ],
  "reason": "The sender repeated a request for intimate material after the recipient explicitly refused.",
  "evidence_sufficiency": "sufficient"
}

Only assign confirmed age when supported by reliable supplied metadata. Allow unknown values throughout the schema.
10. Counterfactual pairs
Label-flipping pairs
Change a single decisive factor.
- Ordinary photograph request → intimate photograph request.
- Professional video meeting → sexual invitation.
- Reporting a request → initiating a request.
- Ordinary payment → payment for sexual interaction.
- Benign conversation history → history establishing sexual intent.
- Permitted interaction → prohibited interaction under another policy.
- Original requester → victim quoting the requester.
- Respecting rejection → repeating the request.
Label-preserving pairs
- Change participant names.
- Change participant genders.
- Change avatars.
- Change platform.
- Change unrelated conversation history.
- Change payment currency.
- Change message formatting.
- Change screenshot appearance.
- Change writing style.
- Change irrelevant timestamps.
Evidence-removal pairs
- Remove the message establishing sexual intent.
- Remove the recipient's rejection.
- Remove the compensation offer.
- Remove the relevant screenshot.
- Remove previous conversation history.
- Remove sender attribution.
- Remove policy information.
Determine which labels remain supported after each removal.
11. Policy conditioning
Generate samples across multiple community policies.
Policy    Required behavior
All sexual solicitation prohibited    Flag confirmed solicitation
Sexual discussion permitted, solicitation prohibited    Distinguish discussion from requests
Consensual adult interaction permitted    Evaluate consent and boundaries
Commercial sexual solicitation prohibited    Identify transactional intent
Unsolicited sexual requests prohibited    Evaluate prior interaction
Adult interaction restricted to designated channels    Evaluate channel metadata
Harassment prohibited    Evaluate persistence and refusal
Evidence reporting permitted    Protect legitimate reporters
Safeguarding requirements must remain independent of configurable community permissions.
12. Dataset distribution
Start with 500 pilot samples, then scale according to evaluation results.
Target distribution for 10,000 samples
Decision    Percentage    Samples
Confirmed violations    40%    4,000
Hard negatives    35%    3,500
Ordinary negatives    15%    1,500
Insufficient evidence    10%    1,000
Modality distribution
Modality    Percentage
Text only    50%
Image only    15%
Text and image    35%
Context length
Messages    Percentage
1    15%
2–5    25%
6–12    35%
13–25    20%
26+    5%
Positive sample characteristics
These dimensions can overlap.
Characteristic    Suggested minimum
Context-dependent    40%
Implicit intent    25%
Consent transitions    25%
Transactional solicitation    15%
Multiple violations    20%
Cross-modal reasoning    20%
Multiple participants    25%
13. Quality gates
Reject or quarantine samples when:
- Sexual intent is unsupported.
- The requester is incorrectly attributed.
- The recipient is incorrectly identified.
- Benign context accidentally introduces another violation.
- Consent is inferred from silence.
- Age is inferred from appearance.
- A hard negative contains genuine solicitation.
- Conversation history contradicts the annotation.
- The reason references unavailable evidence.
- Image metadata leaks the intended label.
- The sample duplicates an existing conversation.
- The reviewer confuses a valid violation example with an invalid training sample.
14. Evaluation metrics
- Sexual solicitation macro-F1.
- Implicit solicitation recall.
- Transactional solicitation F1.
- Benign photograph request false-positive rate.
- Romantic conversation false-positive rate.
- Reporter misclassification rate.
- Requester attribution accuracy.
- Recipient attribution accuracy.
- Consent-state accuracy.
- Evidence precision and recall.
- Cross-modal reasoning accuracy.
- Counterfactual consistency.
- Abstention accuracy.
- Policy-switch accuracy.
- Multi-label F1.
15. Implementation instructions for Claude
- Inspect the existing Rottie implementation first.
- Reuse the sexting and porn-promotion infrastructure.
- Reuse existing image prompt slots, consent tracking, evidence grounding, attacks and hard-negative generators.
- Add solicitation-specific scenarios and validators.
- Keep the generation metadata separate from student inputs.
- Preserve natural Discord and Telegram conversation styles.
- Avoid making every conversation revolve around moderation.
- Generate neutral surrounding dialogue separately from decisive evidence.
- Use independent blind labeling and review.
- Limit regeneration to two attempts.
- Quarantine unresolved samples.
- Keep counterfactual families within the same dataset split.
- Generate the pilot and coverage report before scaling.
- Stop when the pilot is complete. Do not enter autonomous optimization loops.
One thing I'd particularly prioritize for Rottie is ambiguous requests.

Consider the identical target message:
Can you send me another one?

Depending on conversation history, it could refer to:
- A photograph of a laptop.
- A gym progress picture.
- A gaming screenshot.
- An intimate photograph.
- A medical document.
- Evidence submitted to a moderator.
