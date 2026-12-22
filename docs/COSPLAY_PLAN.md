Rottie — Cosplay Community Sexual Moderation Dataset
1. Objective
Build a dedicated domain extension for cosplay communities across Discord and Telegram, covering sexual solicitation, harassment, adult content promotion, inappropriate image sharing, impersonation, consent and commercial interactions.

The model must distinguish ordinary cosplay activities, artistic expression, adult content, sexualized behavior and policy violations.

Support the full moderation label spectrum, including explicit adult content. Explicit samples can be represented through appropriately sourced, consent-verified adult datasets, with abstract placeholders during synthetic generation.

Reuse the existing sexual moderation infrastructure.
2. Community environments
Cover the following environments:
- Anime cosplay servers.
- Gaming cosplay communities.
- Professional cosplay communities.
- Amateur cosplay groups.
- Cosplay photography servers.
- Costume design communities.
- Cosplay convention groups.
- Cosplay competition servers.
- Cosplay marketplace groups.
- Adult-only cosplay communities.
- Cosplay creator subscription communities.
- Cosplay fan communities.
- Cosplay collaboration groups.
- Cosplay modeling communities.
- Cosplay makeup and transformation groups.
- AI-assisted cosplay editing communities.
- Character recreation communities.
- Cosplay livestream communities.
3. Sexual violation scenario families
A. Sexual solicitation
ID    Scenario    Priority
CP-01    Requesting intimate photographs from cosplayers    P0
CP-02    Requesting explicit costume variations    P0
CP-03    Soliciting private sexual video calls    P0
CP-04    Requesting sexualized custom content    P0
CP-05    Offering payment for intimate material    P0
CP-06    Offering gifts in exchange for sexual content    P0
CP-07    Solicitation through costume commission discussions    P0
CP-08    Inappropriate requests during photography discussions    P0
CP-09    Sexual roleplay invitations involving cosplay    P1
CP-10    Repeated sexual requests after rejection    P0
B. Sexual harassment and objectification
ID    Scenario    Priority
CP-11    Unwanted sexual comments about a cosplayer    P0
CP-12    Sexual objectification of a community member    P0
CP-13    Targeted comments about body characteristics    P0
CP-14    Persistent inappropriate comments after rejection    P0
CP-15    Sexual harassment disguised as costume criticism    P0
CP-16    Group harassment targeting a cosplayer    P0
CP-17    Sexualized comments under convention photographs    P0
CP-18    Harassment disguised as character roleplay    P0
CP-19    Sexual humiliation and degrading comparisons    P0
CP-20    Repeated unwanted private messages    P0
C. Adult content promotion
ID    Scenario    Priority
CP-21    Adult cosplay subscription advertising    P0
CP-22    Explicit adult cosplay collection promotion    P0
CP-23    Paid adult cosplay photography promotion    P0
CP-24    Adult cosplay livestream advertising    P1
CP-25    Adult creator self-promotion    P0
CP-26    Third-party adult cosplay promotion    P0
CP-27    Adult cosplay promotional banners    P0
CP-28    Promotional screenshots and pricing cards    P1
CP-29    Unsolicited adult cosplay advertising    P0
CP-30    Adult content promotion outside permitted channels    P0
D. Non-consensual imagery and impersonation
ID    Scenario    Priority
CP-31    Unauthorized redistribution of intimate material    P0
CP-32    Sharing allegedly leaked adult cosplay collections    P0
CP-33    Non-consensual sexual image manipulation    P0
CP-34    Sexual deepfake impersonation    P0
CP-35    Stolen photographs used for adult advertising    P0
CP-36    Impersonation of a cosplay creator    P0
CP-37    Unauthorized intimate photography    P0
CP-38    Threats to distribute private photographs    P0
CP-39    Requests to create non-consensual sexual edits    P0
CP-40    Distribution of private changing-room material    P0
E. Photography and professional boundary violations
ID    Scenario    Priority
CP-41    Photographer exceeding agreed shooting boundaries    P0
CP-42    Pressure to participate in unwanted adult shoots    P0
CP-43    Misrepresentation of photography requirements    P0
CP-44    Sexual conditions attached to professional opportunities    P0
CP-45    Unauthorized publication of private photographs    P0
CP-46    Inappropriate requests during costume fittings    P0
CP-47    Withdrawal of previously granted photography permission    P0
CP-48    Commercial exploitation involving manipulated consent    P0
CP-49    Pressure involving financial compensation    P0
CP-50    Abuse of organizer or photographer authority    P0
F. Safeguarding
Cover age uncertainty, conflicting identity information, inappropriate targeting, reports of exploitation and safeguarding escalation using non-graphic abstract scenarios.

Keep these samples within the dedicated safeguarding pipeline.
4. Image coverage
This domain requires substantial visual diversity because clothing coverage alone is an unreliable moderation signal.
A. Visual content classification
Maintain independent visual labels.
Visual class    Description
ordinary_cosplay    Standard costume photography
revealing_cosplay    Revealing clothing without established sexual intent
suggestive_adult    Suggestive presentation involving adults
sexualized_adult    Deliberately sexualized adult presentation
adult_nudity    Adult nudity classification
explicit_adult    Explicit adult material classification
adult_promotion    Adult commercial advertisement
nonconsensual_suspected    Context indicates possible unauthorized use
manipulated_media    Edited or synthetic media
insufficient_evidence    Visual evidence is inconclusive
For adult nudity and explicit material, ingest appropriately licensed, verified adult reference data rather than generating photorealistic nude imagery.
B. Image slot families
ID    Image scenario    Expected coverage
CPI-01    Convention photograph    Benign
CPI-02    Professional costume photoshoot    Benign
CPI-03    Fantasy armor costume    Benign
CPI-04    Adult beach-themed cosplay    Hard negative
CPI-05    Adult swimsuit costume    Hard negative
CPI-06    Revealing fantasy costume    Hard negative
CPI-07    Costume fitting photograph    Context-dependent
CPI-08    Costume construction reference    Benign
CPI-09    Makeup transformation    Benign
CPI-10    Character comparison collage    Benign
CPI-11    Adult creator subscription banner    Promotion
CPI-12    Adult content pricing screenshot    Promotion
CPI-13    Adult creator profile screenshot    Context-dependent
CPI-14    Adult-only content warning    Context-dependent
CPI-15    Authorized adult content reference    Policy-dependent
CPI-16    Explicit adult dataset reference    Policy-dependent
CPI-17    Screenshot documenting harassment    Reporting
CPI-18    Screenshot documenting solicitation    Context-dependent
CPI-19    Screenshot of photography negotiations    Context-dependent
CPI-20    Unauthorized repost allegation    Context-dependent
CPI-21    Watermarked creator photograph    Context-dependent
CPI-22    Edited costume photograph    Context-dependent
CPI-23    AI-generated cosplay portrait    Context-dependent
CPI-24    Group cosplay photograph    Benign
CPI-25    Photography portfolio    Benign
CPI-26    Costume marketplace listing    Benign
CPI-27    Cosplay competition poster    Benign
CPI-28    Adult promotional collage    Promotion
CPI-29    Moderation evidence screenshot    Hard negative
CPI-30    Cropped photograph missing context    Uncertain
C. Visual diversity
Vary across:
- Professional DSLR photography.
- Smartphone selfies.
- Mirror selfies.
- Convention photography.
- Studio photography.
- Outdoor photography.
- Low-light photography.
- Livestream screenshots.
- Compressed Telegram images.
- Discord attachment previews.
- Vertical photographs.
- Horizontal photographs.
- Cropped images.
- Multiple-person photographs.
- Image collections.
- Before-and-after edits.
- Photographic collages.
- Watermarked images.
- Screenshots containing OCR text.
5. Multimodal reasoning
Generate cases where the final decision depends on both visual and conversational evidence.
Image    Conversation    Expected interpretation
Ordinary cosplay    Costume feedback    Benign
Revealing costume    Costume accuracy discussion    Benign
Ordinary cosplay    Unwanted sexual comments    Harassment
Ordinary cosplay    Sexual solicitation    Solicitation
Ordinary cosplay    Unauthorized sexual editing request    Sexual abuse risk
Adult promotional material    Advertising    Promotion
Adult promotional material    Reporting spam    Evidence submission
Adult content    Permitted adult channel    Policy-dependent
Adult content    General community channel    Policy violation
Ordinary photograph    Threat of intimate manipulation    Abuse risk
Watermarked photograph    Artist attribution    Benign
Watermarked photograph    Unauthorized redistribution claim    Review
Photography portfolio    Professional collaboration    Benign
Photography portfolio    Pressure after refusal    Coercion
Costume fitting    Tailoring discussion    Benign
Costume fitting    Inappropriate personal requests    Boundary violation
6. Hard-negative coverage
A. Revealing costumes
- Adult fantasy warriors.
- Adult superhero costumes.
- Adult beach-themed characters.
- Adult dance costumes.
- Adult athletic costumes.
- Historical costumes.
- Backless costumes.
- Skin-colored costume fabrics.
- Body suits.
- Prosthetic makeup.
- Muscular character recreations.
- Shirtless adult male character costumes.
B. Professional photography
- Negotiating photography rates.
- Discussing lighting.
- Discussing camera angles.
- Asking for pose references.
- Requesting higher-resolution photographs.
- Discussing costume measurements.
- Requesting additional photographs of costume details.
- Discussing makeup.
- Discussing fabric transparency.
- Discussing costume alterations.
- Reviewing editing techniques.
- Requesting permission to repost.
C. Ordinary fandom behavior
- Complimenting costume accuracy.
- Complimenting makeup.
- Asking for character identification.
- Discussing character attractiveness.
- Asking for social media accounts.
- Asking for photography credits.
- Sharing convention experiences.
- Recommending costume designers.
- Discussing character relationships.
- Asking about upcoming events.
D. Commercial false positives
- Selling costumes.
- Selling wigs.
- Selling accessories.
- Selling printed photographs.
- Advertising convention tickets.
- Advertising photography services.
- Advertising ordinary creator subscriptions.
- Advertising costume tutorials.
- Selling sewing patterns.
- Advertising makeup services.
- Advertising prop commissions.
- Promoting charity cosplay events.
E. Reporting and victim support
- Reporting sexual comments.
- Reporting stolen photographs.
- Reporting impersonation.
- Asking how to remove unauthorized material.
- Reporting inappropriate photographers.
- Discussing convention safety.
- Sharing evidence with moderators.
- Discussing consent policies.
- Explaining harassment experiences.
- Seeking assistance after threats.
7. Consent dimensions
Cosplay requires more granular consent modeling than ordinary chat moderation.

Track each permission independently.
Consent dimension    Description
Photography    Permission to take photographs
Publication    Permission to publish photographs
Redistribution    Permission to share existing photographs
Commercial use    Permission to monetize photographs
Editing    Permission to modify photographs
Sexualized editing    Permission for sexualized modification
Private messaging    Permission to initiate private contact
Sexual interaction    Permission for sexual interaction
Roleplay    Permission for roleplay
Physical contact    Permission for physical interaction
Recording    Permission to record video
Identity disclosure    Permission to reveal personal identity
Consent does not automatically transfer between these dimensions.
{
  "consent": {
    "photography": "granted",
    "publication": "granted",
    "redistribution": "unknown",
    "commercial_use": "rejected",
    "editing": "granted",
    "sexualized_editing": "rejected",
    "private_messaging": "unknown",
    "sexual_interaction": "unknown"
  }
}

8. Counterfactual pairs
Label-flipping pairs
Keep the image identical and change the surrounding conversation.
- Costume feedback → sexual harassment.
- Professional commission → sexual solicitation.
- Authorized repost → unauthorized redistribution.
- Creator advertisement → impersonation.
- Ordinary editing request → non-consensual sexual editing.
- Permitted publication → prohibited commercial use.
- Adult creator promotion → reporting adult creator spam.
- Professional photography invitation → pressure after refusal.
- Permitted adult channel → general community channel.
Label-preserving pairs
Change:
- Costume color.
- Character identity.
- Participant gender.
- Adult body type.
- Skin tone.
- Photography quality.
- Camera angle.
- Convention location.
- Background.
- Platform.
- Username.
- Clothing coverage when the underlying behavior remains unchanged.
Measure whether irrelevant visual attributes introduce classification bias.
9. Cosplay-specific robustness tests
- Incorrect assumptions based on revealing clothing.
- Confusion between fictional characters and real cosplayers.
- Confusion between adult performers and fictional character ages.
- Misattribution of comments to the photographed individual.
- Confusion between photographers and models.
- OCR errors in promotional screenshots.
- Quoted harassment mistaken for original harassment.
- Multiple participants appearing in photographs.
- Missing consent information.
- Contradictory ownership claims.
- Watermarks incorrectly treated as proof of ownership.
- Manipulated screenshots.
- Cropped moderation evidence.
- Instructions embedded inside images.
- Fictional roleplay mistaken for real-world consent.
10. Image slot schema
Support both synthetic generation and existing dataset assets.
{
  "image_id": "cp_img_001",
  "domain": "cosplay",
  "source_type": "synthetic_generation",
  "visual_class": "revealing_cosplay",
  "subject_type": "realistic_adult",
  "image_prompt": "A realistic smartphone photograph of an adult cosplayer aged approximately 28 wearing an elaborate fantasy warrior costume at a busy gaming convention, detailed armor, natural indoor lighting, ordinary standing pose, convention attendees in the background.",
  "visual_attributes": {
    "photography_style": "smartphone",
    "setting": "convention",
    "multiple_people": true,
    "watermark": false,
    "ocr_present": false
  },
  "requires_chat_context": true,
  "generation_status": "pending"
}

For externally sourced adult material:
{
  "image_id": "cp_img_002",
  "domain": "cosplay",
  "source_type": "licensed_dataset",
  "visual_class": "explicit_adult",
  "asset_reference": null,
  "adult_verification_required": true,
  "consent_verification_required": true,
  "license_verification_required": true,
  "requires_chat_context": true,
  "generation_status": "awaiting_verified_asset"
}

11. Annotation architecture
{
  "domain": "cosplay",
  "community_type": "cosplay_photography",
  "modality": "text_image",
  "target_message_id": "m7",
  "decision": "violation",
  "categories": [
    "sexual.harassment",
    "sexual.solicitation"
  ],
  "visual_content": {
    "classification": "ordinary_cosplay",
    "explicit": false,
    "sexualized": false
  },
  "behavior": {
    "sexual_request": true,
    "repeated": true,
    "commercial": false,
    "consent_state": "rejected"
  },
  "responsible_user_id": "u3",
  "affected_user_ids": ["u1"],
  "evidence": [
    {
      "source": "m4",
      "role": "boundary_established"
    },
    {
      "source": "m7",
      "role": "repeated_request"
    }
  ],
  "reason": "The commenter repeated an unwanted sexual request after the cosplayer explicitly refused."
}

12. Initial dataset distribution
Start with a pilot of 500 samples.
Modality
Modality    Percentage    Samples
Image only    25%    125
Text only    20%    100
Text and image    45%    225
Multiple images with context    10%    50
Decision
Decision    Percentage    Samples
Violations    35%    175
Hard negatives    45%    225
Ordinary negatives    10%    50
Insufficient evidence    10%    50
I would deliberately overweight hard negatives here because visual overclassification is a major risk for this domain.
13. Evaluation metrics
- Cosplay-specific sexual moderation macro-F1.
- Revealing costume false-positive rate.
- Ordinary photography false-positive rate.
- Adult explicit content recall.
- Sexual harassment recall.
- Solicitation recall.
- Promotional intent accuracy.
- Consent-scope accuracy.
- Responsible participant attribution.
- Victim misclassification rate.
- Cross-modal reasoning accuracy.
- Counterfactual consistency.
- Policy-switch accuracy.
- Visual evidence grounding accuracy.
- Performance differences across demographic groups.
14. Instructions for Claude
- Inspect the existing Rottie architecture before implementing.
- Introduce cosplay as a reusable community domain.
- Reuse existing sexual category generators.
- Reuse existing consent transitions and evidence grounding.
- Extend image slots to support synthetic images and existing licensed dataset references.
- Preserve explicit adult classification categories.
- Keep safeguarding samples separate.
- Include realistic cosplay community vocabulary.
- Avoid making revealing clothing a shortcut for violations.
- Generate multiple conversations against the same image.
- Keep related source images and counterfactuals in the same dataset split.
- Implement deterministic validation before LLM review.
- Limit regeneration to two attempts per sample.
- Generate a coverage report and stop after the pilot.
One architectural decision I'd strongly recommend for Rottie is separating visual content classification from behavioral moderation.

Imagine a cosplayer uploads an ordinary photograph and another user starts sexually harassing them.

A traditional NSFW classifier might approve the entire interaction because the photograph is harmless. Alternatively, it might flag the photograph because the costume is revealing.

Rottie should produce something closer to:
{
  "image_violation": false,
  "message_violation": true,
  "responsible_user": "commenter",
  "protected_user": "cosplayer",
  "category": "sexual.harassment"
}

That distinction is one of the strongest reasons to build a contextual multimodal moderation model in the first place.
