# Rahat AI — Consented Azerbaijani dialogue collection protocol v0.1

**Status:** proposed collection protocol; no contributor data collected  
**Purpose:** obtain genuine Azerbaijani dialogue examples without scraping private conversations or using unlicensed third-party datasets.

## 1. Initial collection boundary

- Start with adult volunteers (18+) only.
- Do not collect student, child, school-group, messaging-app, or private-account conversations in the first pilot.
- Do not scrape WhatsApp, Telegram, social media, email, school portals, or private forums.
- Use a dedicated opt-in contribution workflow or moderated research session.
- Keep the existing Rahat Öyrən product rule: no direct/private messaging feature is implied by this collection plan.
- A prompted role-play is not spontaneous conversation. Label it as elicited human dialogue, not as naturally occurring chat.

Any future collection involving minors requires a separate child-safeguarding, parental/guardian consent, privacy, and legal review before it starts.

## 2. Consent must be explicit and understandable

Before a volunteer submits text, show a plain-language notice that explains:
- who collects the data and the Rahat AI project purpose;
- what kinds of text are collected and what are excluded;
- that contributions may be used for language-model training, evaluation, and quality research;
- whether adaptation, model-weight distribution, and commercial-compatible reuse are included;
- the retention period, access controls, and contact route for questions;
- how withdrawal requests are handled, including the practical limitation that removing text from a trained model may not be technically guaranteed;
- that submitting is optional and has no effect on school grades, platform access, or services.

Consent is not inferred from platform use, a chat upload, a checkbox hidden in general terms, or a public post. Use a separately versioned consent record. The final wording and license grant must be reviewed by qualified Azerbaijani counsel; this document is an engineering protocol, not a legal consent form.

## 3. Rights and provenance gate

A record is not admitted merely because the contributor typed it.

Required per-session metadata:
- collection_id and session_id;
- pseudonymous contributor_id (no name, phone, email, or account ID in the corpus);
- consent_record_id, consent_version, consented_at, and consent_scope;
- contributor_age_gate: adult_confirmed;
- content_origin: elicited_human_dialogue | human_authored_example;
- language: az, script, and optional self-described dialect/region only if voluntarily supplied;
- source_rights_status, license_or_grant_id, and reviewer decision;
- withdrawal_status and withdrawal_checked_at;
- pii_review_status and content_review_status.

Do not store the consent document itself beside training text. Keep identity-to-pseudonym mapping in a separate restricted system with limited access.

## 4. Collection task design

Use neutral prompts that invite ordinary Azerbaijani phrasing without demanding personal stories. Example task categories:
- asking for help understanding a school topic;
- clarifying a confusing explanation;
- correcting a misunderstanding politely;
- asking a follow-up question after an answer;
- expressing uncertainty, disagreement, or a different opinion;
- explaining a simple everyday process;
- switching between formal and informal wording.

Ask contributors not to mention real names, schools, phone numbers, addresses, health details, family disputes, passwords, or other personal information. Do not ask for transcripts of actual private conversations.

Keep these labels distinct:
- elicited_human_dialogue: a volunteer responds naturally to a prompt or role-play;
- human_authored_example: a volunteer writes a crafted example;
- synthetic: model-generated text;
- naturally_occurring_dialogue: only use this label if the collection method genuinely captured naturally occurring dialogue with the required consent and rights.

## 5. Review and privacy controls

- Run the language audit tool for script mix, Azerbaijani letter signals, length, duplicates, conversational markers, and basic email/phone patterns.
- Treat regex flags as incomplete; require human PII review.
- Remove or quarantine personal data before any training export.
- Review Azerbaijani naturalness, spelling, dialect, code-switching, and whether the sample is actually dialogue.
- Have a separate reviewer check content quality and appropriateness.
- Keep raw submissions access-controlled; the manual-review sample is not safe to publish by default.
- Reject submissions containing third-party copyrighted passages, private chat logs, or data the contributor does not have rights to submit.

## 6. Split and leakage rules

- Group by contributor and session before splitting.
- A contributor/session must not appear across train, validation, and test splits.
- Paraphrases and repeated prompt templates must not leak across splits.
- Evaluation-only examples must never be used for tokenizer fitting, training, prompt tuning, or synthetic generation.
- Keep natural dialogue, elicited dialogue, and synthetic dialogue in separate source classes and report them separately.

## 7. Pilot acceptance criteria

The first pilot should not be called a production corpus. It may be considered for review only when:
- a legally reviewed consent and data-use grant is approved;
- adult-only consent records are complete;
- each record has pseudonymous provenance;
- PII and third-party content checks are complete;
- the deterministic audit report and stratified manual-review sample exist;
- a reviewer signs off Azerbaijani quality;
- source-group split and leakage checks pass.

Until those conditions are met, the collection remains rights_pending, content_review_pending, and training_eligible=false.