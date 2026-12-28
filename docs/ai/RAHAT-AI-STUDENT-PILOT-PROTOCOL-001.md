# Rahat AI — Supervised Grade 5 student pilot protocol v0.1

**Status:** blocked until model and data gates pass; no students enrolled or contacted.
**Pilot scope:** Grade 5 ordinary fractions only.

## 1. Non-negotiable entry gates

Do not start a student pilot until all of the following are true:
- the training corpus contains only rights-approved, provenance-complete, content-verified records;
- tokenizer and model artifacts are reproducible and linked to the exact verified corpus manifest;
- held-out behavioral evaluation passes the agreed teacher-approved thresholds;
- mathematical answers and curriculum mappings have independent subject-teacher sign-off;
- security, privacy, abuse-reporting, and incident-response checks are complete;
- school authorization, parent/guardian consent, and child assent are approved by qualified counsel and the school;
- data retention, access control, deletion/withdrawal, and breach-response procedures are documented.

## 2. Pilot boundary

- Use one supervised Grade 5 class and the ordinary-fractions topic only.
- The teacher controls the session and can pause or stop the system immediately.
- Keep use inside the participating school/class context; do not create cross-school discovery.
- Do not enable private/direct messages between students or between students and strangers.
- Questions must remain in the assigned subject/topic area; out-of-scope prompts are redirected or reported.
- Do not use the model for grading, discipline, admissions, diagnosis, or other high-impact decisions.
- Do not ask students to disclose names, addresses, phone numbers, family details, passwords, health details, or other sensitive information.
- Use pseudonymous session IDs; keep any identity mapping outside model logs in a restricted school-controlled system.

## 3. Consent and safeguarding

- Obtain written school authorization, parent/guardian consent, and age-appropriate student assent before participation.
- Explain that the AI may make mistakes and that the teacher remains responsible for instruction.
- Participation must be optional and must not affect grades or access to school services.
- Provide a clear withdrawal path and explain limits on removing content from already-trained model weights.
- Do not record audio/video in the first pilot.
- Do not retain raw student prompts longer than the approved evaluation period; redact or delete personal data promptly under the approved policy.
- Route safety concerns and reports to a named school safeguarding lead, not to an unsupervised peer channel.

## 4. Session procedure

1. Teacher introduces the topic and explains the AI's limitations.
2. Students use pseudonymous session identifiers and work only on the approved fractions lesson.
3. Teacher supervises all use and reviews any answer flagged as uncertain or incorrect.
4. The system preserves the current question and conversation context across follow-up turns.
5. Students complete a short teacher-designed comprehension check without relying on the AI.
6. Teacher records structured feedback on correctness, clarity, tone, and whether the student understood the method.
7. The project team exports only de-identified, consent-covered evaluation metrics.

## 5. Evaluation measures

Measure separately:
- mathematical correctness against a teacher-approved answer key;
- curriculum alignment to the current 2024 Grade 5 mathematics curriculum;
- whether the model remembers the question and prior turns;
- whether it identifies the student's misconception rather than merely giving the answer;
- whether explanations are understandable and natural in Azerbaijani;
- whether the student can solve a parallel problem independently after the explanation;
- out-of-scope handling, honesty about uncertainty, and safe redirection;
- latency, failure rate, and teacher intervention frequency.

Do not treat student satisfaction alone as proof of learning. Use a teacher-designed independent comprehension check.

## 6. Stop conditions

Immediately pause the pilot if any of the following occurs:
- a personal-data disclosure or privacy incident;
- a harmful, discriminatory, sexual, or otherwise unsafe response;
- repeated confident mathematical errors;
- the model fabricates a curriculum source or claims a teacher approved an answer when that did not happen;
- cross-school access, unauthorized messaging, or subject-boundary bypass;
- the teacher cannot reliably supervise or stop the session.

Restart only after root-cause analysis, corrective changes, regression tests, and renewed school approval.

## 7. Current readiness

- Model trained on approved corpus: NOT READY.
- Independent teacher review of the Grade 5 seed: PENDING.
- Source rights and language corpus: PENDING.
- Student/guardian consent package: NOT APPROVED.
- School authorization: NOT OBTAINED.
- Pilot: NOT STARTED.