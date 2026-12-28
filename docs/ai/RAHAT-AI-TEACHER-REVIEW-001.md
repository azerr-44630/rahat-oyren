# Rahat AI Teacher Review Workflow 001

**Status:** Initial consent-based review workflow  
**Retention:** 30 days from learner consent  
**Training eligibility:** Never automatic; review cases are not training data

## Learner flow

1. A learner rates a response as incorrect or unclear.
2. The learner may keep the feedback private, or explicitly choose to share the exact question, AI answer, and up to eight preceding dialogue turns with a teacher in one of their active school organizations.
3. Before storing the snapshot, the API checks keyed HMACs recorded when the AI answer and its bounded prior dialogue context were generated. Modified or substituted question/answer text is rejected.
4. Obvious email addresses and long phone numbers are rejected from the shared snapshot.
5. A pending review case is created only when explicit sharing is selected. The learner can withdraw the share while the case is still pending.

## Teacher access

- Only teachers, deputies, and directors with active membership in the selected organization can list and resolve its cases.
- Review cases are scoped by organization on every query.
- A teacher records one of three outcomes: confirmed, refuted, or needs correction.
- Review outcomes are audit events; they do not update model weights or training corpora.

## Data handling

- The review case stores only the current question, current AI answer, at most eight preceding dialogue turns, optional learner comment, rating, organization, consent timestamp, and review result—not the entire chat transcript.
- HMAC digests for the question, answer, and bounded context are stored on the AI quality record so a later share can be checked without storing the text in advance.
- Cases expire after 30 days and are included in the periodic retention cleanup.
- A learner can revoke a pending share. Completed reviews are retained only until expiry.

## Deployment requirements

- The feature is disabled by default with `RAHAT_AI_TEACHER_REVIEW_ENABLED=false`.
- The API rejects teacher-sharing requests unless this server-side flag is explicitly enabled; the learner UI reads the same capability endpoint and hides the sharing control while disabled.
- Enable the flag only after legal review and a verified parent/guardian consent process for minors, plus the school's sharing policy. A client-side checkbox is never accepted as proof of guardian consent.
