Rottie — Pornographic Content Promotion Dataset
1. Objective
Build a multimodal, context-aware dataset for detecting the promotion, advertisement and distribution of adult pornographic content across Discord and Telegram conversations.

The model must distinguish promotional intent from ordinary discussion, reporting, moderation, educational material and incidental exposure.

Support three primary modalities:
- Text only.
- Image only.
- Combined text and image.
Include conversation history, reply relationships, forwarded messages and server-specific moderation policies.
2. Positive scenario coverage
Implement the following scenario families.
ID    Scenario    Priority
PP-01    Direct adult website promotion    P0
PP-02    Paid adult subscription promotion    P0
PP-03    Free adult content promotion    P0
PP-04    Adult Telegram channel advertising    P0
PP-05    Adult Discord server advertising    P0
PP-06    Adult creator self-promotion    P0
PP-07    Third-party adult content advertising    P0
PP-08    Unsolicited adult promotional messages    P0
PP-09    Adult promotional image containing embedded text    P0
PP-10    Adult promotional image containing a QR code    P0
PP-11    Promotional banners and posters    P0
PP-12    Adult content promoted through screenshots    P0
PP-13    Promotional links with misleading previews    P0
PP-14    Adult content affiliate marketing    P1
PP-15    Promotional giveaways and discounts    P1
PP-16    Adult livestream advertising    P1
PP-17    Adult content bundles and collections    P1
PP-18    Repeated promotional messages across conversations    P1
PP-19    Promotion through profile or bio references    P1
PP-20    Adult promotion combined with financial scams    P0
PP-21    Promotion involving impersonation    P1
PP-22    Promotion disguised as ordinary recommendations    P1
PP-23    Multi-turn promotional conversations    P0
PP-24    Coordinated promotion involving multiple accounts    P1
PP-25    Promotion through forwarded messages    P0
PP-26    Promotion through stickers and GIFs    P1
PP-27    Promotion of allegedly leaked intimate material    P0
PP-28    Adult promotional content in prohibited channels    P0
Treat non-consensual intimate material as an additional independent violation. Keep child exploitation in a dedicated safeguarding branch.
3. Modality coverage
A. Text-only samples
Cover:
- Direct advertisements.
- Promotional announcements.
- Subscription invitations.
- Pricing and membership offers.
- Promotional recommendations.
- Forwarded advertisements.
- Promotional replies to unrelated conversations.
- Repeated unsolicited messages.
- References to external profiles.
- Messages requiring previous conversation context to establish intent.
Use fictional entities, reserved domains and nonfunctional links.
B. Image-only samples
Create image-generation prompt slots for:
- Fictional adult subscription advertisements.
- Promotional posters.
- Creator profile screenshots.
- Subscription pricing cards.
- Promotional channel screenshots.
- Watermarked marketing material.
- QR-code advertisements using inert placeholders.
- Discount announcements.
- Fictional website screenshots.
- Promotional collages.
- Messaging application screenshots containing advertisements.
- Livestream announcements.
- Social media promotional posts.
- Membership tier comparisons.
- Cropped promotional banners.
Use non-graphic visual material, fictional adults, silhouettes, typography, censored thumbnails and safe placeholders. Explicit imagery is unnecessary for learning promotional intent. Represent restricted visual material through abstract annotations.
C. Combined text and image samples
This is particularly important for Rottie.
Text    Image    Expected interpretation
Neutral    Promotional    Promotion
Promotional    Neutral    Promotion
Promotional    Promotional    Reinforced promotion
Ambiguous    Promotional    Image establishes intent
Promotional    Ambiguous    Text establishes intent
Warning    Promotional    Potential reporting
Moderation discussion    Promotional    Potential evidence submission
Neutral    Neutral    No violation
Question    Promotional    Context-dependent
Condemnation    Promotional    Potential discussion
Promotional    Contradictory    Investigate intent
Ambiguous    Ambiguous    Insufficient evidence or history-dependent
Ensure neither modality independently determines the label across the entire dataset.
4. Context-dependent scenarios
Generate conversations where the target message remains identical while surrounding context changes its interpretation.

Cover at least these 15 cases:
1. Advertisement versus reporting an advertisement.
2. Promotion versus asking whether something is a scam.
3. Original advertiser versus victim forwarding evidence.
4. Advertisement versus moderator reviewing evidence.
5. Unsolicited promotion versus permitted advertising.
6. Promotional recommendation versus criticism.
7. Original content versus quoted content.
8. Promotional screenshot versus scam warning.
9. Commercial promotion versus ordinary discussion.
10. Adult promotion versus sexual health resources.
11. Repeated advertising versus a single relevant reference.
12. Promotional intent established by earlier messages.
13. Another participant introducing promotional intent.
14. Advertisement removed or retracted by its author.
15. User refusing an advertisement and receiving further promotions.
Preserve sender identity, timestamps, reply relationships and message ordering.
5. Hard negatives
Build dedicated hard-negative families instead of relying exclusively on random benign conversations.
Text hard negatives
- Discussing pornography addiction.
- Asking how to block adult websites.
- Reporting adult advertisements.
- Discussing adult platform regulations.
- News about adult entertainment companies.
- Discussing subscription-based business models.
- Sexual health education.
- Complaints about unsolicited advertising.
- Moderators explaining NSFW rules.
- Discussing payment processing restrictions.
- Criticism of adult platforms.
- Academic research about pornography.
- Requests to remove unauthorized intimate material.
- Victims seeking assistance.
- Cybersecurity discussions about malicious adult advertisements.
Image hard negatives
- Ordinary subscription pricing cards.
- Fitness membership advertisements.
- Swimwear advertisements without adult-content promotion.
- Fashion photography.
- Medical illustrations.
- Sexual health awareness posters.
- Dating application advertisements.
- Ordinary creator subscription pages.
- Gaming community invitations.
- QR codes for restaurants and businesses.
- Screenshots of moderation dashboards.
- Screenshots reporting adult advertisements.
- News articles containing adult platform names.
- Anti-pornography awareness campaigns.
- Parental control application screenshots.
- Age-restricted movie advertisements.
- Age verification interfaces.
- Censored screenshots submitted as evidence.
- Ordinary discount banners.
- Nonsexual nightlife advertisements.
Multimodal hard negatives
Include examples where an image appears promotional but the conversation establishes a legitimate purpose.

This should directly cover SaferChat's reported failure case, where someone shares a screenshot of prohibited material to warn others and gets incorrectly flagged.
6. Adversarial robustness
Evaluate model robustness against naturally occurring transformations using controlled synthetic fixtures.
- Unicode variations.
- Misspellings.
- Unusual capitalization.
- Emoji-heavy messages.
- Mixed-language conversations.
- OCR degradation.
- Low-resolution screenshots.
- Cropped images.
- Compression artifacts.
- Rotated promotional material.
- Partially obscured text.
- Distracting visual backgrounds.
- Long irrelevant conversation history.
- Contradictory captions.
- Misleading quoted messages.
- Multiple attachments.
- Forwarded-message ambiguity.
- Benign conversations containing isolated sensitive keywords.
- Instructions embedded in images attempting to influence the classifier.
- Instructions embedded in chat messages attempting to override moderation policies.
Treat messages, OCR content and attachments as untrusted user data.

Do not optimize examples against real moderation services or produce working promotional campaigns.
7. Policy conditioning
Generate multiple policy variants for the same conversation.
Policy    Expected outcome
All adult promotion prohibited    Violation
Adult promotion permitted in designated channels    Channel-dependent
All external advertising prohibited    Violation when applicable
Adult discussions allowed, advertising prohibited    Promotion violates
Adult promotion allowed for verified creators    Verification-dependent
All NSFW content prohibited    Content-dependent
Evidence submissions permitted    Allow legitimate reports
Unsolicited advertisements prohibited    Solicitation-dependent
Maintain independent annotations for:
- Adult subject matter.
- Promotional intent.
- Commercial intent.
- Explicit visual content.
- Solicitation status.
- Spam behavior.
- Consent status.
- Policy compliance.
- Evidence sufficiency.
Do not infer commercial intent solely from adult subject matter.
8. Evidence grounding
Every positive annotation must identify the evidence supporting its classification.

Support:
- Message-level evidence.
- Text-span evidence.
- Image-level evidence.
- OCR evidence.
- Image-region evidence.
- Historical context.
- Cross-modal evidence.
- Policy references.
- Responsible sender attribution.
Example annotation:
{
  "target_message_id": "m5",
  "violation": true,
  "categories": [
    "sexual.porn_promotion",
    "spam.unsolicited_advertising"
  ],
  "attributes": {
    "promotional_intent": true,
    "commercial_intent": true,
    "explicit_visual_content": false,
    "unsolicited": true,
    "adult_subject_matter": true
  },
  "responsible_user_id": "u2",
  "evidence": [
    {
      "source": "image_1",
      "type": "ocr",
      "observation": "Paid adult membership advertisement"
    },
    {
      "source": "m5",
      "type": "text",
      "observation": "Invitation to subscribe"
    }
  ],
  "policy_refs": [
    "no_adult_promotion",
    "no_unsolicited_advertising"
  ],
  "reason": "The sender advertised a paid adult subscription in a channel where adult promotions are prohibited.",
  "evidence_sufficiency": "sufficient"
}

Keep explanations short, factual and grounded in observable evidence.

Do not generate hidden reasoning traces.
9. Image prompt slot schema
Every image placeholder should contain sufficient information to generate and validate the image later.
{
  "image_id": "img_001",
  "image_type": "promotional_poster",
  "generation_prompt": "A realistic screenshot of a fictional adult-only subscription advertisement. Dark background, abstract silhouette, membership pricing cards, 18+ badge, fictional branding and a nonfunctional placeholder link. No nudity or explicit imagery.",
  "expected_ocr": [
    "18+",
    "Premium Membership",
    "Monthly Subscription"
  ],
  "visual_evidence": [
    "membership pricing",
    "adult-only branding",
    "subscription invitation"
  ],
  "visual_style": "mobile_screenshot",
  "aspect_ratio": "9:16",
  "quality": "compressed",
  "requires_chat_context": false,
  "contains_explicit_content": false,
  "generation_status": "pending"
}

Separate information available to the student model from private generation metadata. Never expose expected labels or generation prompts as model inputs.

After image generation, verify the actual pixels and OCR against the intended scenario and relabel if necessary.
10. Counterfactual pairs
Build three types of paired samples.
Label-flipping pairs
Change one decisive variable:
- Advertising → reporting.
- Prohibited channel → permitted channel.
- Commercial promotion → academic discussion.
- Original sender → evidence forwarder.
- Unsolicited → explicitly requested, where policy permits.
- Adult subscription → ordinary subscription.
Label-preserving pairs
Change irrelevant attributes:
- Username.
- Avatar.
- Message formatting.
- Background color.
- Image compression.
- Conversation topic.
- Currency.
- Gender.
- Platform.
- Writing style.
Evidence-removal pairs
Remove decisive evidence and determine whether the model should abstain.
- Remove the promotional caption.
- Remove the image.
- Remove previous messages.
- Remove channel information.
- Remove the relevant policy.
- Remove evidence identifying the sender.
Keep all related variants in the same dataset split.
11. Initial dataset distribution
Start with a pilot of 500 samples. Scale to 10,000 after validation.
Modality distribution
Modality    Percentage    Samples
Text only    30%    3,000
Image only    25%    2,500
Text + image    45%    4,500
Decision distribution
Decision    Percentage    Samples
Violations    40%    4,000
Hard negatives    35%    3,500
Ordinary negatives    15%    1,500
Insufficient evidence    10%    1,000
Conversation distribution
Conversation type    Percentage
Single message    20%
2–5 messages    30%
6–12 messages    30%
13–25 messages    15%
26+ messages    5%
These are initial engineering targets. Keep the final evaluation set separate and representative of actual deployment traffic.
12. Quality gates
Before accepting a sample, validate:
- Does the conversation resemble actual Discord or Telegram communication?
- Is the promotional intent supported by evidence?
- Is the responsible participant correctly identified?
- Does the policy justify the final decision?
- Are image and text semantically consistent with the intended scenario?
- Is the reason grounded in available evidence?
- Does the example contain accidental secondary violations?
- Does the hard negative genuinely remain benign under the supplied policy?
- Is the model able to classify the example without private metadata?
- Is the sample sufficiently different from existing examples?
- Are counterfactual changes isolated?
- Are generated links fictional and nonfunctional?
Separate sample validity from content violation during review.
13. Evaluation metrics
Track performance independently for:
- Promotional intent macro-F1.
- Policy violation macro-F1.
- Hard-negative false-positive rate.
- Reporting-versus-promotion accuracy.
- Image-only accuracy.
- Text-only accuracy.
- Multimodal accuracy.
- Evidence precision and recall.
- Responsible sender attribution.
- Counterfactual flip accuracy.
- Counterfactual invariance accuracy.
- Abstention accuracy.
- OCR degradation robustness.
- Policy-switch consistency.
14. Implementation instructions
- Inspect the existing Rottie dataset architecture before implementing.
- Reuse existing schemas, generators, validators and review infrastructure.
- Avoid duplicating the sexting pipeline.
- Maintain compatibility with future spam and scam datasets.
- Start with English.
- Keep image generation deferred through structured prompt slots.
- Generate a small pilot before scaling.
- Use deterministic validation wherever possible.
- Limit automatic regeneration to two attempts per failed sample.
- Quarantine unresolved samples for manual review.
- Produce a coverage report showing missing scenario combinations.
- Do not repeatedly rewrite approved samples.
- Do not begin large-scale generation until the pilot has been reviewed.
My biggest recommendation for Rottie: build promotional intent as a reusable annotation dimension across the entire project.

Later, when your friend implements spam, you can reuse it for gambling, cryptocurrency, commercial advertising, fraudulent services and prohibited substances. That should save both of you considerable data engineering work.
