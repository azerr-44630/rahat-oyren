# Rahat AI — Real Teacher–Student Dialogue Collection Protocol

**Status:** DRAFT — DATA COLLECTION IS NOT AUTHORIZED  
**Review date:** 2026-12-28  
**Scope:** First-party, real human teacher–student text dialogues collected inside Rahat Öyrən.

This document is an internal safety and implementation specification, not legal advice, a consent form, or evidence of legal approval. No real dialogue may be collected for model training until every release gate in this document is signed off by the responsible legal/privacy reviewer and the school.

## 1. Purpose and non-negotiable rules

The corpus is intended to help Rahat AI learn authentic Azerbaijani teaching interactions: student questions, partial attempts, misconceptions, teacher hints, explanations, corrections, and follow-up understanding checks.

The following rules are mandatory:

1. **Real human data only.** Every included turn must be written by a real student or teacher. Synthetic, model-generated, translated, or reconstructed dialogue must be stored in a separate dataset and never labelled as human.
2. **First-party collection only.** Use supervised lessons, assignments, or subject-specific Q&A inside Rahat Öyrən. Do not scrape or import WhatsApp, Telegram, private email, social media DMs, or private teacher/student chats.
3. **No direct messages.** The existing product rule remains: no student-to-student or student-to-teacher private messaging.
4. **Text-only initial pilot.** Do not collect audio, video, images, voice notes, handwriting images, or biometric identifiers in the first collection. The Personal Data Law expressly treats voice fragments and acoustic parameters as biometric data (Article 9.5).
5. **Separate permissions.** Personal-data consent and copyright permission to use each speaker's authored text are different legal questions. One must not be treated as the other.
6. **No automatic training.** A dialogue is quarantined until consent, authorship/rights, de-identification, pedagogical review, and provenance checks all pass.
7. **No effect on education.** Participation is optional and must not affect grades, access to lessons, teacher treatment, or school services.
8. **No public release by default.** Internal model-training permission does not automatically permit publishing raw dialogues or a public dataset.

## 2. Legal and privacy release gates

The Azerbaijan Law on Personal Data must be reviewed by qualified local counsel against the actual controller, operator, school, cloud, and model-training setup.

The current official text includes the following requirements that materially affect this project:

- Article 8.1 generally requires written consent, including an electronic document signed with an enhanced electronic signature, unless a statutory exception applies. Do not assume an ordinary checkbox is sufficient.
- Article 8.2 requires the consent to identify the data subject and controller/operator, state the purpose, list the personal data and processing operations, specify the consent period and withdrawal terms, and describe retention/deletion or archiving conditions.
- Article 8.3 addresses consent by legal representatives/parents/guardians where the subject is a minor and is not capable of giving consent. For the initial school pilot, Rahat's internal safeguard is guardian consent for every under-18 participant plus age-appropriate student assent; counsel must confirm the legally correct capacity/representation rule.
- Article 8.4 places the burden of proving consent on the controller/operator.
- Article 8.6 provides for centralised obtaining and withdrawal of consent through the Electronic Government Information System in the relevant cases; counsel must determine applicability and whether Rahat must integrate with that process.
- Articles 7 and 12 provide rights to access, correct, restrict/prohibit, and request deletion of personal data; Article 12.4 sets a response deadline. The operational workflow must be designed before collection.
- Articles 9.1–9.4 require a clearly stated purpose, proportionate data collection, accuracy, and deletion when the purpose or need for retention ends.
- Article 9.5 treats voice fragments and acoustic parameters as biometric data. This is why audio is excluded from the first pilot.
- Article 9.7 restricts processing of special-category personal data. The corpus must not intentionally collect health, religion, family-life, political, or other sensitive disclosures.
- Articles 13 and 14 govern third-party and cross-border transfers. Do not send identifiable or pseudonymised dialogue to external model providers or overseas processors until counsel has approved the legal basis, recipient, safeguards, and required consent.
- Article 15 addresses state registration of personal-data information systems. Counsel must determine whether Rahat's actual system must be registered or qualifies for an exemption; do not assume either outcome.

The Copyright and Related Rights Law separately treats literary works, lectures, and speeches as copyright objects (Article 6). It states that the author of a service work retains authorship while exclusive economic rights may belong to the employer depending on the employment agreement (Article 13). Therefore:

- Obtain a separate, documented permission/license for the student's authored contributions, with the correct guardian/representative process where applicable.
- Obtain a separate teacher permission and review the teacher's employment/school contract and any employer rights.
- Obtain the school's written authorization to collect within its systems and classrooms.
- Explain the exact intended use: internal research, model training/fine-tuning, evaluation, model-weight distribution, and any public dataset release must be separate, explicit scopes.
- Do not promise that already-trained model weights can always be fully unlearned after withdrawal. Counsel and the model owner must decide what can be deleted, retrained, or blocked before consent is requested.

**Legal hold:** No collection until counsel confirms the consent form, copyright permissions, controller/operator roles, system registration/licensing applicability, cloud processor agreements, and cross-border transfer rules.

## 3. Consent and assent workflow

For each participant, maintain a consent ledger outside the corpus itself. The corpus stores only an opaque consent reference, never a person's name or identity document.

Required separate records:

- Student personal-data consent, using the legally approved written/electronic process.
- Parent/legal-guardian consent where required by law and, as an internal pilot safeguard, for all under-18 participants.
- Age-appropriate student assent explaining the project in plain language.
- Teacher personal-data and authored-content permission.
- School authorization and data-processing agreement.
- Separate optional permission for any public release. Public release is off by default.
- Separate optional permission for audio/video if ever proposed in a later phase.

The information sheet and consent instrument must explain, in Azerbaijani and accessible language:

- who controls and operates the data;
- which exact dialogue fields are collected;
- why the dialogue is used and which processing operations occur;
- whether external processors or overseas systems receive it;
- who can access it;
- retention period and deletion/archive rules;
- how to access, correct, object, withdraw, and request deletion;
- that participation does not affect grades or access to education;
- whether model weights will be shared, their planned license, and whether downstream commercial use is possible;
- the limits of removing data from a model after training.

Store consent version, signature/evidence reference, scope, timestamp, validity, withdrawal timestamp, and the reviewer who verified it. Keep the identity-to-consent mapping in a separate encrypted store with much narrower access than the corpus.

## 4. Collection scope

Allowed initial sources:

- teacher-supervised assignment interactions;
- teacher-led lesson Q&A in a subject-specific class area;
- teacher-reviewed student explanations and revisions;
- teacher feedback and hints authored in the platform.

Not allowed:

- private messages or imported chat exports;
- student-to-student private conversations;
- scraped social media, public forums, or messaging apps;
- disciplinary, counselling, health, family, or safeguarding conversations;
- content collected for grading unless the participant has separately opted into corpus use;
- audio/video, faces, voiceprints, or biometric features;
- content from a participant whose consent is missing, expired, withdrawn, or not verifiable.

## 5. Data minimisation and de-identification

Do not put the following into corpus records:

- names, surnames, initials, usernames, email addresses, phone numbers;
- exact birth dates, home/school addresses, precise location, student numbers;
- teacher or school names, class join codes, account IDs, IP addresses;
- images, audio, voice, signatures, identity documents;
- personal facts unrelated to the learning objective.

Use random pseudonymous speaker IDs and a random session ID. Keep any re-identification key in a separate encrypted system. Pseudonymised data is still personal data if the key exists; do not describe it as anonymous.

Processing steps:

1. quarantine the raw dialogue in a restricted staging area;
2. detect and redact direct identifiers and accidental personal disclosures;
3. send any uncertain or sensitive record to manual review;
4. reject records where safe redaction would destroy meaning or leave re-identification risk;
5. record the redaction version and reviewer;
6. only then permit pedagogical annotation and rights review.

If a student discloses sensitive personal information, stop corpus processing for that record and follow the school's safeguarding procedure; do not train on it.

## 6. Dialogue record design

Use the companion schema document. Each turn must preserve:

- the original speaker role (student/teacher), without identity;
- turn order and dialogue linkage;
- subject, grade band, topic, and learning outcome where known;
- turn type (question, attempt, hint, explanation, correction, revision, feedback);
- the exact human-authored text after approved redaction;
- consent references for both speakers;
- separate rights evidence for both speakers and the school;
- provenance, review, split, and withdrawal status.

Do not rewrite or “improve” a human turn and then label it as the original. Any normalized or corrected version must be stored as a separate derived field with its transformation recorded.

## 7. Pedagogical and quality review

Each dialogue must be reviewed by a qualified teacher or trained reviewer for:

- correct subject and grade alignment;
- curriculum/learning-outcome relevance;
- whether the student misconception is represented accurately;
- whether the teacher response is pedagogically sound;
- whether the exchange is complete enough to teach from;
- whether any personal or sensitive detail remains;
- whether the record is genuinely human-authored and not AI-generated.

Keep the original human text and the annotation separate. A teacher's review does not grant copyright permission and does not replace consent.

## 8. Retention, withdrawal, and security

Before collection, set a counsel-approved retention period. Do not reuse the active-recall module's provisional 365-day setting as a legal retention decision.

Required controls:

- encryption in transit and at rest;
- least-privilege access and school/org scoping;
- separate access for consent ledger, raw staging, and de-identified corpus;
- access audit logs;
- deletion workflow covering raw staging, derived records, exports, and downstream copies;
- withdrawal propagation to future corpus builds and training manifests;
- incident response and breach escalation procedure;
- processor agreements and a documented data-flow map.

If a participant withdraws, immediately block new processing and exports while the request is assessed. Remove the record from future corpus builds and all controllable copies under the approved policy. Any already-trained model limitation must have been clearly disclosed before consent; do not promise impossible model unlearning.

## 9. Training and release gates

A record may enter a training manifest only when all of the following are true:

- student and teacher consent evidence is verified and in scope;
- guardian consent and child assent are verified where applicable;
- school authorization is valid;
- student and teacher copyright permissions are verified;
- the record is de-identified and passed privacy review;
- pedagogical review is approved;
- provenance and source-session integrity are verified;
- no withdrawal or retention expiry applies;
- the record's split and usage are approved for training.

Test-split dialogues must remain held out and must never enter gradient training, tokenizer fitting, prompt tuning, distillation, or synthetic-example generation.

Public release requires a separate explicit permission scope from every relevant rights holder and a fresh privacy/re-identification review. No raw dialogue public release is planned for the initial pilot.

## 10. Go/no-go checklist

Collection remains blocked until every box is evidenced:

- [ ] Local legal counsel approved the data-processing and consent design.
- [ ] Controller/operator identities and responsibilities are documented.
- [ ] Personal-data system registration/licensing applicability is resolved.
- [ ] Cross-border/cloud processing and processor agreements are approved.
- [ ] Written/e-signed consent mechanism is implemented and evidence is auditable.
- [ ] Guardian consent and student assent process is approved.
- [ ] Teacher copyright and employment-contract permissions are resolved.
- [ ] School authorization and data-processing agreement are signed.
- [ ] Retention, withdrawal, access, correction, deletion, and incident workflows are tested.
- [ ] Raw staging, de-identification, review, and training-manifest gates are implemented.
- [ ] A small pilot cohort and teacher supervisor are formally approved.

**Until all items are complete, the permitted action is protocol review and system preparation only. No real student or teacher dialogue is to be collected or used for training.**

## 11. Official legal sources for counsel review

- Azerbaijan Law on Personal Data: https://frameworks.e-qanun.az/19/f_19675.html
- Azerbaijan Law on Copyright and Related Rights: https://frameworks.e-qanun.az/4/f_4167.html

Relevant provisions identified in the current official text: Personal Data Law Articles 7–15; Copyright Law Articles 6–15. Counsel must verify the current consolidated text and applicability to Rahat's actual operating model.
