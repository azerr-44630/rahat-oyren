# Rahat Öyrən — cari iş vəziyyəti

**Son yenilənmə:** 2026-12-10  
**Əsas branch:** main  
**Main CI:** Python 3.11/3.12/3.13 backend və Node 22 frontend — uğurlu  
**Render vəziyyəti:** mövcud API/frontend/DB resursları var; son görünən live deploy 2026-12-08 commit `f4fdf043`-dür və hazırkı `main`-dən geri qalır. Bu iş paketində yeni production deploy edilməyib.

## Hazır olan və main-ə birləşdirilənlər

- [x] FastAPI backend, React/Vite frontend və PostgreSQL infrastrukturu
- [x] SQLAlchemy modelləri və Alembic miqrasiyaları
- [x] GitHub Actions CI
- [x] Argon2id şifrə hash-i və HMAC bearer token autentifikasiyası
- [x] Şagird-only public registration və e-poçt təsdiqi
- [x] Şifrə bərpası və rate limit
- [x] İlk platform admini üçün birdəfəlik server-side bootstrap CLI
- [x] Təşkilat-scoped RBAC və audit logları
- [x] Direktor/admin tərəfindən müəllim dəvəti; birdəfəlik token və müəllimin öz şifrəsini təyin etməsi
- [x] Sinif, üzvlük, tapşırıq, təhvil və müəllim qiymətləndirməsi
- [x] Müəllim üçün sinif scope-lu, audit olunan CSV gradebook ixracı
- [x] Məktəb üzvlüyünü gözləyən şagird üçün AI yaddaşı və provider-siz gündəlik plan funksiyalarına çıxışın regresiya testi
- [x] Məktəb üzvlüyünü gözləyən şagirdin autentifikasiya olunmuş AI chat route-una çatmasını yoxlayan provider-stub inteqrasiya testi
- [x] Rahat AI v0.2 yaddaş, siqnal, qərar xəritəsi və keyfiyyət təməli
- [x] Uşaq məlumatı və sirrlərin açıqlanmaması, prompt injection kontekstinin etibarsız sayılması üçün əlavə prompt qaydaları və provider-siz testlər

## Render mühitinin faktiki auditi — 2026-12-10

- API və frontend Render-də `main` branch-ə bağlıdır; `autoDeploy=checksPass` aktivdir. Son görünən live deploy hər iki servisdə 2026-12-08 tarixli `f4fdf043` commit-idir.
- Mövcud API web service `free` plandadır; Render free web service 15 dəqiqə boş qaldıqda spin-down edir və növbəti sorğuda təxminən 1 dəqiqə cold-start ola bilər. Free service SMTP portları 25/465/587-yə çıxış edə bilmir; faktiki SMTP_PORT dəyəri bu auditdə oxunmayıb.
- Render Postgres free plan-dadır, `expiresAt=2027-01-06T12:28:59Z`; bu, uzunmüddətli pilot üçün dayanıqlı deyil.
- Workspace-də artıq bir Free Postgres DB var; Render hər workspace üçün yalnız bir aktiv Free Postgres DB icazə verir. Free web service SMTP portları 25/465/587-yə çıxış edə bilmir. Buna görə teacher invitation/verification e-poçt sınağı və ayrıca staging DB üçün paid API + paid Postgres planı lazımdır.
- Paid staging Blueprint PR #30-da hazırlanıb, lakin Render `need_payment_info` qaytardığı üçün planlaşdırma dayanıb; payment/billing məlumatı və xərc təsdiqi olmadan resurs yaradılmayıb. PR #29-dakı free variant hazırkı workspace üçün tətbiq edilə bilən deyil.
- DB IP allowlist `0.0.0.0/0` göstərir. Bu, DB şəbəkə girişinin bütün IP-lərdən mümkün olması deməkdir; pilotdan əvvəl məhdudlaşdırılmalıdır.
- Render layihəsində iki environment ID var, lakin mövcud API, frontend və DB resurslarının hamısı eyni environment ID-dədir; ayrıca staging resursları aşkarlanmayıb.
- API service-də SMTP dəyişənlərinin adları mövcuddur, lakin dəyərləri oxunmayıb və real mailbox sınağı aparılmayıb.
- API service-in birbaşa environment variable siyahısında `OPENAI_API_KEY` görünmür. Render aləti linked environment group dəyişənlərini göstərmədiyindən açarın ümumiyyətlə olmadığını təsdiqləmək mümkün deyil; canlı AI statusu ayrıca dashboard yoxlaması ilə təsdiqlənməlidir. Bu iş paketində API açarı əlavə edilmir.
- Production DB-də `alembic_version=b2c3d4e5f6a7`, main migration head isə `c8d9e0f1a2b3`-dür; DB `a8b9c0d1e2f3` və `c8d9e0f1a2b3` miqrasiyalarından geri qalır. Production deploy/migration backup və staging yoxlaması olmadan aparılmamalıdır.
- Production health endpoint bu audit alətləri ilə müstəqil yoxlanmayıb; Render deploy statusu `live` olsa da, bu, tətbiqin bütün funksiyalarının işlədiyini sübut etmir.

## Pilotdan əvvəl açıq qalan texniki işlər

- [ ] Real SMTP mailbox sınaqları: verification, password reset və teacher invitation
- [ ] Staging mühiti və ayrıca staging DB (Render free-tier məhdudiyyətlərinə görə paid staging tələb olunur)
- [ ] Backup/restore məşqi və təsdiqlənmiş retention müddəti
- [ ] Məlumat ixracı, hesab silinməsi və istifadəçi/valideyn sorğularının tam lifecycle prosesi
- [ ] Log redaksiyası, monitorinq və real dayandırma/rollback məşqi
- [ ] Frontend bearer token-in localStorage-də saxlanması üçün XSS threat-model baxışı; CSP və HttpOnly cookie alternativinin qərarlaşdırılması
- [ ] Rahat AI üçün kurikulum-grounded qızıl test dəsti və müəllim review/eskalasiya workflow-u
- [ ] Sintetik təhlükəsizlik test matrisinin tam icrası və model davranışının ayrıca qiymətləndirilməsi (prompt composition testləri təkbaşına davranış sübutu deyil)
- [ ] 20 müəllim müsahibəsi və vaxt ölçməsi (RO-TEACHER-INTERVIEW-001 aləti hazırdır; müsahibələr hələ keçirilməyib)
- [ ] 5 müəllim / 2 həftəlik pilot protokolunun icrası

## İnsan və hüquqi təsdiq tələb edən qapılar

- [ ] Hüquqi baxış və məlumat emalı əsasının təsdiqi
- [ ] Məktəb rəhbərliyinin yazılı icazəsi
- [ ] Valideyn/qanuni nümayəndə razılığı və şagirdə yaşa uyğun məlumatlandırma
- [ ] OpenAI və digər provayderlərə məlumat ötürülməsi, retention və müqavilə baxışı
- [ ] Məlumat retention cədvəli və backup retention müddəti
- [ ] Pilot məsulları, uşaq təhlükəsizliyi əlaqələndiricisi və insident eskalasiya kontaktları
- [ ] Production deploy, production migration və secret konfiqurasiyası üçün açıq təsdiq

## Açıq PR və kontent hüquqları

- PR #11 — `datasets/curriculum/`: 327 kitab kartı, 314 TOC çıxarışı və 18 orijinal draft nümunə; Draft, rights status review_required. Kütləvi TOC/mətn istifadəsi və training təsdiqlənməyib.
- PR #12 — `data/curriculum_catalog/`: 327 kitab kartı, 25 TOC qeydi, 626 başlıq; Draft, rights status review_required. Kütləvi TOC/mətn istifadəsi və training təsdiqlənməyib.
- PR #11 və #12 eyni e-Dərslik kataloqu mövzusunda iki fərqli data strukturu və TOC əhatəsi təqdim edir. Kanonik kataloq yolu və hüquq qərarı seçilmədən heç biri main-ə birləşdirilməməlidir.
- PR #18 — production CORS və API response security headers: CI success; security policy dəyişikliyi olduğu üçün Draft saxlanılıb və layihə sahibinin açıq təsdiqini gözləyir.
- PR #19 — uşaq məxfiliyi və prompt-injection qaydalarının gücləndirilməsi: merged; CI success. Bu, prompt səviyyəli nəzarətdir, model davranışının tam təhlükəsizlik sübutu deyil.
- PR #20 — 5 müəllim / 2 həftəlik pilot üçün ölçülə bilən ilkin uğur hədləri: merged; hədlər canlı pilotdan əvvəl layihə sahibi və məktəb tərəfindən təsdiqlənməlidir.

## Pilot statusu

**Sintetik texniki sınaq:** mümkündür.  
**Müəllim-only dry run:** SMTP və staging yoxlamalarından sonra mümkündür.  
**Real şagird məlumatı ilə pilot:** hazır deyil; yuxarıdakı hüquqi, məxfilik və safeguarding qapıları bağlanmalıdır.  
**Live Rahat AI child pilot:** hazır deyil; kurikulum doğrulaması, müəllim review və provayder məlumat ötürülməsi ayrıca təsdiqlənməlidir.

Əsas prinsip: əvvəl sübut, sonra miqyas. AI inteqrasiyasına bu iş paketində toxunulmur.


## Strateji qərarı — ictimai əhəmiyyət və əlçatanlıq (2026-12-23)

Layihə sahibinin təsdiqlədiyi strateji mövqe:

- **Platformanın mövqeyi:** ictimai əhəmiyyətli təhsil platforması.
- **İlk prioritet:** keyfiyyətli təhsili əlçatan etmək.
- **Şagird üçün qiymət prinsipi:** platformanın əsas öyrənmə imkanları hər şagird üçün pulsuz olmalıdır; şagirdlərdən ödəniş alınması və əsas öyrənmə funksiyalarının ödəniş divarı arxasına keçirilməsi bu strategiyaya uyğun deyil.
- **Maliyyə davamlılığı:** əsas fərziyyə dövlət maliyyəsindən asılılıq deyil. İnstitusional tərəfdaşlıq, özəl məktəblər və təhsil şəbəkələri, şirkətlərin sosial təsir proqramları, yerli və beynəlxalq fondlar kimi alternativ mənbələr araşdırıla bilər. Heç bir maliyyələşdirici şagirdin pulsuz çıxışını və pedaqoji müstəqilliyi məhdudlaşdıra bilməz.
- **Məxfilik:** şagird məlumatları satılmır və uşaqlara hədəflənmiş reklam üçün istifadə edilmir.
- **Uğur ölçüsü:** ekran vaxtı və qeydiyyat sayı deyil; real bilik artımı, əlçatanlıq, müəllimə fayda, təhlükəsizlik və etibar.

### Üç mərhələnin sərhədləri

1. **I mərhələ — etibarlı və işlək təməl/MVP:** mövcud əsas məhsulun təhlükəsizlik, hüquqi hazırlıq, məlumat həyat dövrü, kurikulum doğruluğu və əsas istifadə axınları üzrə tamamlanması. Yeni imkanlar yalnız MVP-nin zəruri boşluğunu bağlayırsa daxil edilir.
2. **II mərhələ — öyrənmə keyfiyyəti və fərdi dəstək:** diaqnostika, mövzu boşluqlarının müəyyənləşdirilməsi, fərdi məşq, müəllimə izah edilə bilən hesabatlar və valideyn üçün aydın nəticələr. Bu mərhələ I mərhələnin qapıları bağlandıqdan sonra başlayır.
3. **III mərhələ — ictimai təsir və məsuliyyətli genişlənmə:** regionlara və daha çox məktəbə çıxış, əlçatanlıq proqramları, tərəfdaşlıqlar, müstəqil keyfiyyət qiymətləndirilməsi və ictimai təsir hesabatları. Miqyaslandırma pilot sübutundan sonra aparılır.

Ətraflı qərar meyarları və mərhələ keçid qapıları: [RO-STRATEGY-001](strategy/RO-STRATEGY-001.md).

### Cari vəziyyətə təsiri

Bu strateji qərar mövcud texniki işlərin tamamlandığını, pilotun təsdiqləndiyini və ya production-a buraxılış icazəsini **bildirmir**. Bu sənəd prioritetləşdirmə və məhsul qərarları üçün çərçivədir. Mövcud pilot blokları və açıq texniki/hüquqi qapılar qüvvədə qalır. Əvvəl sübut, sonra pilot, daha sonra miqyas.


## Provider resilience and onboarding work — 2026-12-30

- [x] Add an optional secondary OpenAI-compatible provider configuration, with complete-setting validation and HTTPS requirement in production.
- [x] Try the secondary provider after a primary provider retryable transport, rate-limit, or server-side failure; do not retry permanent request/authentication failures.
- [x] Keep input/output moderation on the same provider attempt; safety refusals do not trigger a second model attempt.
- [x] Refund the consumed daily AI quota when provider configuration or provider availability prevents an answer.
- [x] Clarify student registration and school-invitation-based teacher onboarding in the frontend.
- [x] CI passed: 387 backend tests on each of Python 3.11/3.12/3.13; frontend build, PostgreSQL backup/restore smoke test, tokenizer tests, Compose validation, and security scans succeeded.
- [ ] Configure a real secondary provider and verify Responses + Moderations compatibility, latency, rate limits, error semantics, data location, retention, and contractual terms. No provider credential has been added to the repository.
- [ ] Add provider-specific operational monitoring, health/circuit-breaker policy, and operator runbook after a real provider is selected.
- [ ] Validate the new onboarding flow with actual student/teacher task walkthroughs, including invitation expired/revoked, wrong account, mobile viewport, and no-school teacher cases.

**Limitations that remain:** the secondary endpoint is an optional adapter, not a verified production integration. It must support the OpenAI-compatible Responses and Moderations APIs. The current flow does not perform proactive provider health checks, and shared upstream dependencies can still cause correlated outages. Teacher self-registration remains intentionally unavailable; a school administrator invitation is still required. These changes do not remove the separate legal, child-consent, data lifecycle, curriculum-validation, teacher-review, staging, backup, and incident-response pilot blockers listed above.


### Post-change real-user risk audit — open items

- [ ] **No offline answer path:** if no provider is configured or all configured providers fail, the chat still returns 503/502. The app deliberately does not invent an answer, but the learner cannot continue that chat turn.
- [ ] **Latency and correlated outages:** failover is sequential; each provider can make multiple moderation/generation calls under the per-request timeout. A slow primary can make the user wait before secondary starts. No total request deadline, proactive health check, or circuit breaker is implemented.
- [ ] **Potential duplicate provider cost:** an ambiguous timeout can happen after a provider has processed a request; a secondary attempt may then create a second billable request. Provider idempotency is not guaranteed.
- [ ] **Failed-turn recovery:** the frontend keeps the failed learner message visible but does not yet provide a dedicated retry action or restore it to the compose field. A learner may need to re-enter the question.
- [ ] **Teacher access remains organization-bound:** a teacher without a school invitation cannot self-onboard. This is safer for current RBAC but does not yet serve independent teachers or small schools without an administrator workflow.
- [ ] **Email verification is still an operational dependency:** student signup can stall if SMTP/Resend credentials, sender verification, deliverability, or production DNS are not configured and tested.
- [ ] **Existing product constraints remain:** daily AI quota 25, 30-second per-request provider timeout, limited verified curriculum scope, and no default persistent chat history were not changed by this PR.
- [ ] **Real-world validation remains outstanding:** no actual secondary provider was configured and tested; no real student/teacher usability walkthrough was performed. GitHub CI is not a substitute for those checks.


## Reliability work breakdown and release gates — 2026-12-30

The following follow-up issues are authoritative trackers; the checkboxes below are open until implementation and evidence are reviewed:

| Priority | Workstream | Tracker | Merge/pilot gate |
|---|---|---|---|
| P0 | Local RAG moderation independence or explicit fail-closed boundary | [#130](https://github.com/azerr-44630/rahat-oyren/issues/130) | No local answer may be served when the approved moderator is unavailable or returns an invalid result. |
| P0 | Per-provider budgets, circuit breaker, idempotency and quota concurrency | [#131](https://github.com/azerr-44630/rahat-oyren/issues/131) | Bounded end-to-end latency, PostgreSQL race tests and real provider contract tests required. |
| P1 | Failed learner draft preservation and one-click retry | [#132](https://github.com/azerr-44630/rahat-oyren/issues/132) | Timeout/network/5xx/quota/auth/moderation flows covered by frontend integration tests. |
| P1 | Independent teacher verification and durable outbound email | [#133](https://github.com/azerr-44630/rahat-oyren/issues/133) | Pending accounts must have no organization/student access; token and mail retry tests required. |
| P2 | Privacy-safe metrics, alerting and operations runbook | [#134](https://github.com/azerr-44630/rahat-oyren/issues/134) | p95 latency, provider/fallback, 5xx/429, moderation and quota signals visible without student content. |
| Release | Issue-linked merge gates and pilot evidence | [#135](https://github.com/azerr-44630/rahat-oyren/issues/135) | P0 gates before main merge; P1 and legal/consent/staging gates before real learner pilot; P2 before operational pilot. |

### Explicit current-state correction

- [ ] **Local moderation independence is not implemented.** `routing.py` creates an external provider client and calls provider moderation before local generation and again for the local candidate. If that moderation service is unavailable, the local route abstains and attempts the provider fallback; when all providers are down, the learner receives an error. The phrase-only `check_message` helper is not a substitute for full moderation and must not be treated as one.
- [ ] **Circuit breaker and total request deadline are not implemented.** The current provider attempts are sequential. The existing SDK timeout/retry setting is not a strict total request budget across moderation, generation and multiple providers.
- [ ] **Provider-side exactly-once execution is not guaranteed.** Request IDs can correlate attempts, but duplicate provider processing/cost after ambiguous timeouts can only be reduced where provider idempotency is supported.
- [ ] **Real secondary-provider contract validation is outstanding.** Mocked CI passing does not establish compatibility or safe behavior with a real endpoint.
- [ ] **Release gates are documented here but repository branch protection/ruleset has not been verified or changed.** The owner must verify required status checks and review rules in GitHub settings; documentation alone does not enforce a merge block.

Do not mark these items complete based on documentation or mocks alone. Each issue requires code, automated tests, CI evidence and a reviewed closeout note.


## P0 implementation checkpoint — 2026-12-30

Code work is in progress on branch `feat/p0-local-safety-provider-budget` (stacked on the release-gate documentation branch).

### Implemented in this branch; awaiting full CI and review
- [x] Local RAG input moderation remains required; if it is unavailable and all moderated provider fallback attempts fail, return a deterministic blocked response with teacher referral. No unmoderated local answer is returned.
- [x] Local candidate output moderation is a separate gate. If output moderation is unavailable, discard the candidate and return a deterministic blocked response.
- [x] Audit codes distinguish `moderation_mode:provider_verified` from `moderation_mode:fail_closed`. There is intentionally no `degraded_local_moderation` mode because the existing phrase filter is not an approved semantic moderator.
- [x] Provider generation attempts share an end-to-end deadline; input moderation, response generation and output moderation each receive the remaining timeout. Hidden SDK retries are disabled so they cannot silently exceed the attempt budget.
- [x] Add per-tenant/per-provider circuit state with closed/open/half-open single-probe behavior. Non-retryable client/configuration errors do not increase outage counts.
- [x] Add tests for input/output moderation outage, deadline enforcement, circuit opening and tenant isolation.

### Still open — do not close P0
- [ ] Circuit state is process-local, not shared across workers/instances. Production multi-worker use requires shared atomic state (e.g. PostgreSQL/Redis) or an explicitly enforced single-worker deployment; current in-memory implementation is not a distributed guarantee.
- [ ] Total provider budget does not yet include local model inference time or the local route's initial external moderation call. A single request-level deadline must be propagated across the entire router/local/provider chain.
- [ ] Quota reservation is an atomic PostgreSQL upsert, but refund is not idempotent per request. Add a request-keyed ledger and concurrency tests before declaring quota correctness complete.
- [ ] Provider request IDs are correlation identifiers only; provider-side exactly-once execution and duplicate-charge prevention are not guaranteed.
- [ ] Real secondary-provider Responses/Moderations contract test and timeout → circuit-open → quota-refund → audit-log integration test remain outstanding. No real secondary credentials were used in CI.
- [ ] Obfuscation, Base64, mixed-language, role-change and long-context-tail prompt-injection adversarial suite remains outstanding. Current provider moderation is not a proof of zero bypass.
- [ ] No deployed metrics/alerts or verified branch-protection merge block is claimed.

**Release rule:** this checkpoint is partial implementation evidence only. Issue #130 and #131 remain open until every acceptance criterion, including distributed circuit behavior, idempotent quota refund, adversarial tests and real provider contract/integration evidence, is satisfied.


## P0 quota-ledger checkpoint — 2026-12-30

### Implemented on the P0 branch; pending CI/review
- [x] Added `rahat_ai_quota_ledger` with unique `(learner_id, idempotency_key)` and unique `request_id`.
- [x] Added checked states `reserved → committed` or `reserved → refunded`; terminal states cannot transition again.
- [x] Reservation inserts the ledger row and increments the UTC-day aggregate counter in one transaction. PostgreSQL upsert enforces the daily limit atomically.
- [x] Commit/refund use conditional UPDATE ... WHERE status='reserved' RETURNING; refund decrements the aggregate counter in the same transaction and cannot double-refund.
- [x] Added PostgreSQL transaction-local `lock_timeout=1500ms` and `statement_timeout=5000ms`.
- [x] Chat API accepts `Idempotency-Key`; duplicate keys return HTTP 409 and never call the provider a second time.
- [x] Frontend sends a stable key for same-message retries during the current component lifetime.
- [x] Added PostgreSQL tests for 40 concurrent reservations against limit 25, 12 concurrent same-key submissions, concurrent commit/refund, and lock timeout.

### Still open — do not close P0
- [ ] Frontend stores the idempotency key plus a SHA-256 fingerprint (not message text) in sessionStorage when Web Crypto/storage are available; otherwise protection is limited to the mounted component. Tab/session loss can still lose the key.
- [ ] Duplicate completed requests return 409, not the original answer. A lost HTTP response after a committed provider call can therefore leave the learner without the answer. A privacy-compatible replay/recovery design is required, especially when transcript persistence was not opted into.
- [ ] A process crash after reservation can leave a `reserved` row and consume quota until the UTC quota window resets. Add a bounded lease/recovery job; coordinate its expiry with the whole-request deadline.
- [ ] No ledger retention/partitioning policy is defined. Unique idempotency keys are retained indefinitely; growth and deletion/legal-retention rules need a decision.
- [ ] The ledger is per learner, not organization-shared. This matches the existing learner daily quota policy; if the commercial quota later becomes tenant-wide, a separate tenant budget is required.
- [ ] PostgreSQL tests must pass in CI on the final branch head; no live production migration or deployment has been run.
- [ ] Provider exactly-once execution is still not guaranteed; the ledger prevents duplicate app-side execution only when the same Idempotency-Key is reused.

**Release rule:** this checkpoint is partial evidence. Do not mark quota idempotency complete until CI, frontend recovery, stale-reservation recovery, and response-loss behavior are addressed.


P0 quota-ledger verification checkpoint: CI is being run against the main integration base for the current branch head; the stacked review base will be restored after checks complete. No merge or deployment is authorized by this validation step.


### Latest quota-ledger CI evidence — 2026-12-30
- Final tested commit: `5628724da5fbaa8b12c6c23866ed375268ce607d`.
- Backend: **399 passed** on each of Python 3.11, 3.12 and 3.13 (10 warnings each).
- Frontend Node 22 build: passed.
- Tokenizer tooling: passed.
- PostgreSQL backup/restore smoke test: passed.
- Security scans: passed.
- Compose configuration: passed.
- Intermediate CI failures were not hidden: the first attempt exposed obsolete quota mocks and a local-moderation test fixture that did not provide valid learner memory. Those tests/fixtures were corrected; the final tested commit passed. The 399-test result is the actual count for this branch's current suite and is not being represented as the earlier 512-test result.
- No production migration, deployment, real secondary-provider contract test or child pilot was performed.
