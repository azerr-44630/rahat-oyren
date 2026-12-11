# Rahat Öyrən — cari iş vəziyyəti

**Son yenilənmə:** 2026-12-11  
**Əsas branch:** main  
**Main HEAD:** `750532bf8ec14c3256155779a1f4ff066caddea1`  
**Main CI:** HEAD üçün GitHub Actions run #214 — uğurlu (Python 3.11/3.12/3.13 backend və Node 22 frontend).  
**Render vəziyyəti:** son qeydə alınmış live deploy 2026-12-08 tarixli `f4fdf043` commit-idir və cari main-dən geri qalır. Bu məlumat 2026-12-10 Render auditindən götürülüb; 2026-12-11-də Render statusu yenidən yoxlanmayıb. Bu sənəd yenilənərkən production deploy edilməyib.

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
- [x] E-poçt təsdiqi və şifrə bərpası üçün alternativ Resend HTTPS/443 adapteri; SMTP standart provayder olaraq qalır və Resend production-da aktiv edilməyib
- [x] Production CORS məhdudiyyətləri və API security/no-store response header-ləri

## Render mühitinin faktiki auditi — 2026-12-10

- API və frontend Render-də `main` branch-ə bağlıdır; `autoDeploy=checksPass` aktivdir. Son görünən live deploy hər iki servisdə 2026-12-08 tarixli `f4fdf043` commit-idir.
- Mövcud API web service `free` plandadır; Render free web service 15 dəqiqə boş qaldıqda spin-down edir və növbəti sorğuda təxminən 1 dəqiqə cold-start ola bilər. Free service SMTP portları 25/465/587-yə çıxış edə bilmir; faktiki SMTP_PORT dəyəri bu auditdə oxunmayıb.
- Render Postgres free plan-dadır, `expiresAt=2027-01-06T12:28:59Z`; bu, uzunmüddətli pilot üçün dayanıqlı deyil.
- Workspace-də artıq bir Free Postgres DB var; Render hər workspace üçün yalnız bir aktiv Free Postgres DB icazə verir. Free web service SMTP portları 25/465/587-yə çıxış edə bilmir. Buna görə teacher invitation/verification e-poçt sınağı və ayrıca staging DB üçün paid API + paid Postgres planı lazımdır.
- Paid staging Blueprint PR #30-da hazırlanıb, lakin Render `need_payment_info` qaytardığı üçün planlaşdırma dayanıb; payment/billing məlumatı və xərc təsdiqi olmadan resurs yaradılmayıb. PR #29-dakı free variant hazırkı workspace üçün tətbiq edilə bilən deyil.
- DB IP allowlist `0.0.0.0/0` göstərir. Bu, DB şəbəkə girişinin bütün IP-lərdən mümkün olması deməkdir; pilotdan əvvəl məhdudlaşdırılmalıdır.
- Render layihəsində iki environment ID var, lakin mövcud API, frontend və DB resurslarının hamısı eyni environment ID-dədir; ayrıca staging resursları aşkarlanmayıb.
- API service-də SMTP dəyişənlərinin adları mövcuddur, lakin dəyərləri oxunmayıb və real mailbox sınağı aparılmayıb. Resend üçün API açarı və təsdiqlənmiş sender domain də ayrıca konfiqurasiya edilməyib.
- API service-in birbaşa environment variable siyahısında `OPENAI_API_KEY` görünmür. Render aləti linked environment group dəyişənlərini göstərmədiyindən açarın ümumiyyətlə olmadığını təsdiqləmək mümkün deyil; canlı AI statusu ayrıca dashboard yoxlaması ilə təsdiqlənməlidir. Bu iş paketində API açarı əlavə edilmir.
- Production DB-də `alembic_version=b2c3d4e5f6a7`, main migration head isə `c8d9e0f1a2b3`-dür; DB `a8b9c0d1e2f3` və `c8d9e0f1a2b3` miqrasiyalarından geri qalır. Production deploy/migration backup və staging yoxlaması olmadan aparılmamalıdır.
- Production health endpoint bu audit alətləri ilə müstəqil yoxlanmayıb; Render deploy statusu `live` olsa da, bu, tətbiqin bütün funksiyalarının işlədiyini sübut etmir.

## Pilotdan əvvəl açıq qalan texniki işlər

- [ ] Real e-poçt mailbox sınaqları: verification, password reset və teacher invitation (SMTP və ya ayrıca təsdiqlənmiş Resend staging konfiqurasiyası ilə)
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
- PR #18 — production CORS və API response security headers: 2026-12-10 tarixində main-ə birləşdirilib; merge commit `750532bf`. CI run #214 uğurludur.
- PR #19 — uşaq məxfiliyi və prompt-injection qaydalarının gücləndirilməsi: merged; CI success. Bu, prompt səviyyəli nəzarətdir, model davranışının tam təhlükəsizlik sübutu deyil.
- PR #20 — 5 müəllim / 2 həftəlik pilot üçün ölçülə bilən ilkin uğur hədləri: merged; hədlər canlı pilotdan əvvəl layihə sahibi və məktəb tərəfindən təsdiqlənməlidir.
- PR #36 — auth e-poçtları üçün optional Resend HTTPS adapteri: 2026-12-10 tarixində main-ə birləşdirilib; SMTP default qalır, Resend yalnız ayrıca sender domain və secret konfiqurasiyasından sonra istifadə edilə bilər.
- PR #38 — məktəb üzvlüyünü gözləyən şagird üçün Rahat AI əlçatanlığını interfeysdə aydın göstərən UI dəyişikliyi; açıqdır, `main`-ə birləşdirilməyib. GitHub Actions CI run #216 uğurludur: backend Python 3.11/3.12/3.13 və frontend Node 22 build.

## Pilot statusu

**Sintetik texniki sınaq:** mümkündür.  
**Müəllim-only dry run:** SMTP/Resend və staging yoxlamalarından sonra mümkündür.  
**Real şagird məlumatı ilə pilot:** hazır deyil; yuxarıdakı hüquqi, məxfilik və safeguarding qapıları bağlanmalıdır.  
**Live Rahat AI child pilot:** hazır deyil; kurikulum doğrulaması, müəllim review və provayder məlumat ötürülməsi ayrıca təsdiqlənməlidir.

Əsas prinsip: əvvəl sübut, sonra miqyas. AI inteqrasiyasına bu iş paketində toxunulmur.
