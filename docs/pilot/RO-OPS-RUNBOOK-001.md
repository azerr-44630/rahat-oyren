# RO-OPS-RUNBOOK-001 — Pilot mühiti, buraxılış və bərpa

**Versiya:** 0.1  
**Status:** Əməliyyat hazırlığı; staging və production əməliyyatları icra edilməyib

## 1. Hazırkı infrastruktur vəziyyəti

- Backend: FastAPI, PostgreSQL, SQLAlchemy, Alembic.
- Frontend: React + Vite.
- Render Blueprint production web service, static frontend və PostgreSQL bazasını təsvir edir.
- Backend start əmri Alembic miqrasiyasını tətbiq etdikdən sonra Uvicorn-u başladır.
- Health check: /health.
- GitHub Actions: Python 3.11/3.12/3.13 backend testləri PostgreSQL 16 ilə; Node 22 frontend build.
- Render-də API, frontend və PostgreSQL resursları mövcuddur. Son görünən live deploy 2026-12-08 tarixli `f4fdf043` commit-idir; hazırkı `main` daha yenidir. Bu hazırlıq işi çərçivəsində production deploy aparılmayıb.
- Mövcud resursların hamısı eyni Render environment ID-dədir; ayrıca staging API/frontend/DB aşkarlanmayıb.
- Render Postgres free plan-dadır və 2027-01-06 tarixində bitmə/expiry göstərir. DB IP allowlist `0.0.0.0/0`-dır; real pilotdan əvvəl məhdudlaşdırılmalı və plan/expiry qərarı verilməlidir.
- Mövcud API web service `free` plandadır; Render free web service 15 dəqiqə inbound trafik olmayanda spin-down edir və növbəti sorğuda təxminən 1 dəqiqə cold-start ola bilər. Free web service SMTP portları 25, 465 və 587-yə outbound bağlantı qura bilmir. SMTP_PORT dəyəri oxunmadığından real mail göndərişinin bloklandığı qəti iddia edilmir.
- Free Postgres üçün managed backup/PITR yoxdur; database 30 gün sonra expire olur. Mövcud production DB-nin expiry tarixi Render-dən `2027-01-06T12:28:59Z` kimi oxunub.
- Render workspace-də artıq bir Free Postgres DB var; Render bir workspace üçün yalnız bir aktiv Free Postgres DB-yə icazə verir. Free web service-lər SMTP portları 25, 465 və 587-yə outbound bağlantı qura bilmir; Free Postgres 30 gündən sonra expire olur və managed backup dəstəyi yoxdur. Buna görə teacher mail workflow-u və restore sınağı üçün free staging uyğun deyil.
- PR #29-da private-only DB və auto-deploy-off ilə free staging blueprint planlaşdırılıb, lakin workspace DB limiti və SMTP məhdudiyyəti səbəbindən tətbiq edilməməlidir. Blueprint autoSync=false-dir; heç bir resurs yaradılmayıb.
- PR #30-da paid API (`0.5c-512mb`) və paid Postgres (`0.1c-256mb`), private-only DB və auto-deploy-off ilə staging blueprint hazırlanıb. Render planı hər iki paid resurs üçün `need_payment_info` qaytardı; heç bir resurs yaradılmayıb. Payment method/billing və xərclər üçün layihə sahibinin təsdiqi tələb olunur.
- Rəsmi Render məhdudiyyətləri: https://render.com/docs/free
- API environment variable adları arasında SMTP konfiqurasiya sahələri mövcuddur, lakin onların dəyərləri və real e-poçt göndərişi yoxlanılmayıb. Birbaşa service variable siyahısında `OPENAI_API_KEY` görünmür; linked environment group dəyişənləri bu auditdə görünmədiyindən canlı AI statusu təsdiqlənməyib.

## 2. Mühitlərin ayrılması

Pilot üçün ən azı aşağıdakı ayrılıq olmalıdır:
- **Local/test:** sintetik hesablar və test bazası.
- **Staging:** ayrıca xidmət, ayrıca DB, ayrıca secrets; yalnız sintetik məlumat.
- **Production/pilot:** yalnız insan təsdiqi, hüquqi qapılar və qəbul testlərindən sonra.

Staging və production eyni verilənlər bazasını və ya eyni API secret-lərini paylaşmamalıdır.

## 3. Secret və konfiqurasiya checklist

Secret-lər yalnız hosting platformasının secret manager/environment settings bölməsində saxlanmalıdır:
- JWT_SECRET_KEY — güclü, unikal, yalnız serverdə.
- DATABASE_URL — hədəf mühitin DB bağlantısı.
- CORS_ORIGINS — yalnız konkret HTTPS frontend origin-ləri.
- SMTP_HOST, SMTP_PORT, SMTP_FROM_EMAIL, SMTP_USERNAME, SMTP_PASSWORD, SMTP_STARTTLS.
- FRONTEND_BASE_URL — həmin mühitin dəqiq frontend URL-i.
- OPENAI_API_KEY — mövcud inteqrasiya üçün ayrıca, serverdə saxlanılan secret; bu iş paketi onu dəyişmir.

Secret-lər repozitoriyaya, issue/PR mətninə, ekran görüntüsünə, terminal tarixçəsinə və loglara yazılmamalıdır. Test secret-ləri production-da istifadə edilməməlidir.

## 4. Buraxılış öncəsi yoxlama

1. Dəyişiklik ayrıca branch və PR-dədir.
2. PR CI bütün Python versiyalarında və frontend build-də uğurludur.
3. Alembic graph tək head göstərir.
4. Miqrasiya əvvəl staging DB backup-dan sonra staging-də sınaqdan keçirilib.
5. API health endpoint cavab verir.
6. CORS yalnız gözlənilən frontend origin-ə icazə verir.
7. SMTP verification, password reset və teacher invitation axınları yalnız test mailbox-larında yoxlanıb.
8. Admin bootstrap yalnız ilkin quraşdırma üçün və bir dəfə icra olunub.
9. RBAC və cross-tenant mənfi testlər uğurludur.
10. Audit, log redaksiyası, rate limit və rollback planı yoxlanıb.
11. Real şagird məlumatı üçün hüquqi və valideyn razılığı qapıları yazılı təsdiqlənib.

## 5. Backup qaydası

Production backup-ı yalnız səlahiyyətli operator aparır. Əvvəlcə DB bağlantısının düzgün mühitə aid olduğunu yoxlayın. Backup faylı şifrəli, giriş məhdudiyyətli və təsdiqlənmiş retention qaydasına uyğun saxlanmalıdır.

Nümunə (secret-i komanda sətrinə yazmadan, əvvəlcədən qorunan mühitdə DATABASE_URL təyin edildikdən sonra):

```sh
pg_dump --format=custom --no-owner --file=rahat-oyren-backup.dump "$DATABASE_URL"
```

Backup uğurlu çıxış kodu və fayl ölçüsü ilə yoxlanmalı, checksum hesablanmalı və backup metadata-sı qeyd edilməlidir. Backup-ın özündə şəxsi məlumat ola bilər; onu açıq link və ya adi e-poçtla paylaşmayın.

## 6. Restore məşqi

Restore birbaşa production üzərinə edilməməlidir. Əvvəlcə ayrıca boş test/staging bazasına bərpa edin:

```sh
createdb rahat_oyren_restore_check
pg_restore --no-owner --dbname=rahat_oyren_restore_check rahat-oyren-backup.dump
```

Sonra:
- cədvəllərin mövcudluğunu yoxlayın;
- Alembic version-u yoxlayın;
- sintetik hesabla giriş və əsas tədris dövrəsini yoxlayın;
- məlumatların tamlığına baxın;
- nəticəni və restore müddətini qeyd edin.

Bu nümunə əmrlər real mühitdə icra edilməyib. Production restore, overwrite və ya DB silinməsi ayrıca insan təsdiqi tələb edir.

### CI-də sintetik backup/restore yoxlaması

GitHub Actions workflow-u PostgreSQL 16 konteynerində yalnız sintetik sətirdən ibarət ayrıca mənbə bazası yaradır, pg_dump --format=custom ilə backup alır, onu başqa boş test bazasına pg_restore ilə bərpa edir və bərpa olunmuş dəyəri yoxlayır. Bu yoxlama CI-də avtomatik işləyir.

**Bu yoxlamanın sübut etmədikləri:** production backup-ın mövcudluğu, hosting provayderinin backup siyasəti, şifrələmə, retention, real məlumatın bütövlüyü, RPO/RTO və production bərpası. Bunlar ayrıca staging/backup məşqi və səlahiyyətli operator təsdiqi tələb edir. CI sınağı heç bir production bağlantısı və ya production məlumatı istifadə etmir.

## 7. Miqrasiya və rollback

- Production miqrasiyasından əvvəl backup və staging sınağı məcburidir.
- Migration graph tək head olmalıdır; çoxsaylı head ilə deployment dayandırılır.
- Kod rollback-i DB migration rollback-i ilə eyni deyil.
- Məlumat itirə bilən downgrade avtomatik icra edilməməlidir.
- Problem olduqda əvvəlcə tətbiq trafiki dayandırılır, səbəb araşdırılır və mümkün olduqda forward-fix seçilir.
- Backup-dan production restore yalnız layihə sahibinin açıq təsdiqi ilə aparılır.

## 8. Monitorinq və insident

Minimum monitorinq:
- /health availability;
- 5xx və 429 nisbəti;
- login və invitation rate-limit hadisələri;
- DB connection və storage;
- miqrasiya nəticəsi;
- e-poçt göndəriş xətaları;
- RBAC 403/404 anomaliyaları;
- AI safety blokları (mövcud API axını üzrə, inteqrasiya dəyişdirilmədən).

Loglarda şifrə, token, tam şagird cavabı və lazımsız şəxsi məlumat olmamalıdır.

## 9. Render auditindən aşkarlanan konkret qapılar

1. Production DB IP allowlist `0.0.0.0/0`-dan yalnız backend üçün tələb olunan etibarlı mənbələrə daraldılmalıdır; bu, hosting şəbəkə təhlükəsizliyi dəyişikliyidir və səlahiyyətli operator təsdiqi tələb edir.
2. Production DB `alembic_version` dəyəri `b2c3d4e5f6a7`, main head isə `c8d9e0f1a2b3`-dür. Tətbiq start command-i `alembic upgrade head` icra etdiyindən növbəti deploy bu iki migration-u tətbiq edəcək. Əvvəl backup və ayrıca staging migration/restore məşqi aparılmalı, sonra production migration ayrıca təsdiqlənməlidir.
2. Free Postgres `expiresAt=2027-01-06T12:28:59Z` göstərir. Davamlı pilot üçün DB planı və xərc təsdiqi verilməlidir.
3. Ayrı staging API, frontend və DB yaradılmalıdır; staging yalnız sintetik məlumatla işləməlidir.
4. Main branch-in hazırkı kodu ilə Render-də son live deploy arasındakı fərq nəzərdən keçirilməli, production deploy ayrıca təsdiqlənməlidir.
5. SMTP secret dəyərləri dashboard-da yoxlanmalı və yalnız test mailbox-ları ilə sınaqdan keçirilməlidir.
6. `OPENAI_API_KEY` yoxdur; bu, mövcud inteqrasiya sərhədinə görə bu iş paketində dəyişdirilmir.

## 10. Açıq qərarlar

- Staging host və DB yaradılması;
- backup schedule və retention müddəti;
- RPO/RTO hədəfləri;
- monitorinq xəbərdarlığının ünvanatları;
- hosting və SMTP provayderinin data-processing şərtləri;
- production deploy və restore üçün səlahiyyətli şəxslər.

Bu qərarlar təsdiqlənmədən real şagird məlumatı ilə pilot başlamamalıdır.


## 11. AI provider observability — required before operational pilot

**Current status:** the following is a target specification, not a claim that dashboards or alerts are already deployed. Tracking: [Issue #134](https://github.com/azerr-44630/rahat-oyren/issues/134).

Required low-cardinality metrics (never labels containing learner IDs, email, prompts, answers, tokens or provider request bodies):

- `rahat_ai_requests_total{route,result}`
- `rahat_ai_provider_attempts_total{provider,outcome,error_class}`
- `rahat_ai_fallback_total{from_provider,to_provider,outcome}`
- `rahat_ai_request_duration_seconds{route,outcome}` with p50/p95/p99 views
- `rahat_ai_http_responses_total{status_code}`
- `rahat_ai_moderation_decisions_total{stage,decision,provider}`
- `rahat_ai_quota_events_total{event}` where event is reserved/consumed/refunded/rejected
- `rahat_ai_circuit_state{provider,state}` once a circuit breaker is implemented

Structured logs may include a random request correlation ID, route, provider alias, elapsed duration, retry count, safe error class and deployment version. They must not include raw user text, generated text, auth tokens, API keys, email addresses, database URLs or provider request/response bodies. Error messages from upstream providers must be normalized before logging.

Initial alert candidates (thresholds must be tuned against staging baseline before activation):

- sustained AI 5xx/503 rate above 5% for 5 minutes;
- p95 AI latency above the documented end-to-end request budget for 10 minutes;
- provider fallback rate above 20% for 10 minutes;
- any circuit remaining open beyond the agreed recovery window;
- quota refund/reservation invariant failures above zero;
- moderation provider errors above 1% for 5 minutes;
- email dead-letter queue non-empty or oldest message beyond the agreed delivery SLO.

Incident response must identify the affected provider, confirm whether the local route is safe to use, avoid disabling moderation to restore availability, preserve correlation IDs, and communicate an honest learner-facing status. Never switch to an unmoderated model as an emergency workaround.


## 12. P0 provider breaker operational limitation

The current P0 code branch implements a **process-local** circuit breaker keyed by tenant and provider. It has closed/open/half-open states and allows one half-open probe per process. Non-retryable client errors (for example invalid request/authentication classes) do not increment outage counters.

This state is not shared between application workers, containers or regions. With multiple workers, each process can continue probing a failed provider independently. Do not describe this as a distributed tenant/provider circuit breaker and do not use it as a production-wide outage control until a shared atomic backend is implemented and tested. A single-worker deployment restriction would itself need an enforced deployment setting and operational verification; documentation alone is not enforcement.

The provider-attempt deadline covers the provider adapter's moderation, generation and output-moderation calls. It does not yet cover the entire route from initial local moderation through local inference and any provider fallback. The complete request-wide deadline remains a release blocker.

Quota reservation currently uses an atomic PostgreSQL upsert, but refund has no request-keyed idempotency ledger. Repeated refund execution can decrement more than once. Until a request-scoped ledger and PostgreSQL concurrency tests exist, quota correctness must not be declared complete.


## 13. Request-idempotent AI quota ledger

The P0 branch adds a request ledger separate from the aggregate daily counter.

- Table: `rahat_ai_quota_ledger`.
- Uniqueness: one row per `(learner_id, idempotency_key)`; `request_id` is also unique.
- State machine: `reserved → committed` or `reserved → refunded`; no terminal-state reversal.
- Reservation and aggregate counter increment occur in one transaction. Daily limit enforcement is a conditional PostgreSQL upsert.
- Refund uses conditional `UPDATE ... WHERE status='reserved' RETURNING`, then decrements the counter in the same transaction. Repeated refund calls are no-ops.
- PostgreSQL quota transactions set `lock_timeout=1500ms` and `statement_timeout=5000ms`.
- The chat route accepts `Idempotency-Key`; duplicates return HTTP 409 and are not sent to a provider again.

### Required operational caveats

1. A 409 duplicate does not replay the original answer. If the original response was lost after provider success, the learner may not recover that answer from this endpoint yet.
2. Frontend stores the idempotency key and a SHA-256 fingerprint (not learner message text) in sessionStorage when available. If Web Crypto or sessionStorage is unavailable, protection is limited to the mounted component; tab/session loss can still lose the key.
3. A worker crash after reservation can leave a reserved row until UTC day rollover; a lease/reaper coordinated with the full request deadline is still required.
4. Ledger retention/partitioning is not yet defined. Keys are currently retained indefinitely.
5. These quotas remain per learner, not shared across a school tenant.

### PostgreSQL race-test gate

CI must run the actual PostgreSQL tests, not SQLite substitutes:
- 40 parallel unique requests against a limit of 25 → exactly 25 reservations and 15 limit rejections.
- 12 simultaneous requests with the same key → one reservation, one counter increment.
- Concurrent commit/refund → exactly one terminal transition; counter is 1 for committed or 0 for refunded, never negative.
- A held counter row lock → waiting worker receives a bounded lock timeout; after lock release the same key can be retried because the failed transaction rolled back.

Do not mark quota work complete until these tests pass on the latest branch head and the recovery/retention caveats are resolved.


### Latest verification evidence — 2026-12-30

Final tested commit: `5628724da5fbaa8b12c6c23866ed375268ce607d`.

- Backend: 399 passed on Python 3.11, 3.12 and 3.13 (10 warnings per run).
- Frontend Node 22 build, tokenizer tests, PostgreSQL backup/restore, security scans and Compose configuration all passed.
- Earlier CI attempts exposed old quota mocks and a local-output moderation test fixture using invalid learner memory; both were corrected before the final green run.
- This evidence is for the exact branch commit only. No production migration, production deployment, live provider contract test or child pilot was performed.
