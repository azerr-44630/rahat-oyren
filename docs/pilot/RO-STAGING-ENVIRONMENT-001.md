# RO-STAGING-ENVIRONMENT-001 — Pulsuz staging mühiti

**Tarix:** 2026-12-10  
**Status:** Neon DB, Render staging frontend və API resursları yaradılıb. Frontend deploy-u live-dır. API build keçib, lakin deploy Alembic mərhələsində `DATABASE_URL` olmadığı üçün uğursuz olub. Secret konfiqurasiyası gözlənilir.  
**Əhatə:** Yalnız sintetik məlumatlarla texniki staging hazırlığı

## 1. Məqsəd

Rahat Öyrən üçün ödənişsiz staging variantını production-dan ayrı saxlamaq. Bu mühit production məlumatlarını daşımır və real şagird məlumatı üçün təsdiq sayılmır.

## 2. Yaradılmış resurslar

### Neon Free
- Layihə: `rahat-oyren-staging` (ID: `muddy-haze-67541432`).
- Region: AWS Europe Central 1 (Frankfurt).
- PostgreSQL: 16.16.
- Branch: `staging` (ID: `br-lively-voice-bhre4slh`).
- Database: `rahat_oyren_staging`.
- Ayrı rol: `rahat_staging`.
- Compute: 0.25 CU; sınaqdan sonra dayandırılıb.
- Branch logical-size limiti: 1 GiB; history retention: 6 saat.
- Read-only SQL bağlantısı uğurla yoxlanıldı: database adı, rol və PostgreSQL versiyası təsdiqləndi; tətbiq cədvəllərinin sayı 0-dır.
- İlk SQL cəhdində müvəqqəti 401 alındı; Neon operation siyahısında compute start əməliyyatı uğurlu göründükdən sonra təkrar yoxlama keçdi. Compute yenidən dayandırıldı.
- Snapshot siyahısı boşdur, avtomatik snapshot schedule yoxdur.

### Render Free — My Workspace
- Workspace: `My Workspace` (ID: `tea-dafec3fqj5pc73f23na0`).
- Ayrı Git branch: `staging/free-tier` (main kodunun əsasında; auto-deploy off).
- API: `rahat-oyren-staging-api` — https://rahat-oyren-staging-api.onrender.com
  - Service ID: `srv-dcddetnlot8c73ajvl60`.
  - Free plan, Frankfurt, auto-deploy off.
  - Build uğurlu oldu.
  - İlk deploy `DATABASE_URL is not set` xətası ilə dayandı; Alembic heç bir migration tətbiq etmədi.
  - Qeyri-məxfi dəyişənlər: `APP_ENV`, `LOG_LEVEL`, `PYTHON_VERSION`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`, `FRONTEND_BASE_URL`.
  - `DATABASE_URL` və `JWT_SECRET_KEY` hələ əlavə edilməyib; API hazır deyil.
- Frontend: `rahat-oyren-staging-frontend` — https://rahat-oyren-staging-frontend.onrender.com
  - Service ID: `srv-dcddevrncjis73ahpp3g`.
  - Static Site, pulsuz, auto-deploy off.
  - İlk deploy `live` statusu ilə tamamlandı.
  - `VITE_API_BASE_URL` staging API ünvanına yönəlib.

## 3. Təhlükəsizlik və məlumat sərhədləri

- Production API, frontend və Render PostgreSQL resurslarına dəyişiklik edilməyib.
- Production DB-yə heç bir miqrasiya və ya yazma əməliyyatı aparılmayıb.
- Production məlumatı staging-ə köçürülməyib.
- Connection string və digər sirlər Git-ə və sənədə yazılmır.
- Staging API-yə Neon `DATABASE_URL` və ayrıca `JWT_SECRET_KEY` hələ əlavə edilməyib. Məxfi dəyərlər agent vasitəsilə Render-ə ötürülməyib; onları birbaşa Render Dashboard-da əlavə etmək lazımdır.
- `CORS_ORIGINS` və `FRONTEND_BASE_URL` staging frontend URL-i ilə konfiqurasiya edilib.
- OpenAI API inteqrasiyasına toxunulmayıb; OpenAI açarı staging-ə köçürülməyib.
- Real şagird məlumatı, real məktəb hesabları və canlı pilot bu mərhələdə qadağandır.

## 4. Texniki maneələr və məhdudiyyətlər

1. Neon SQL alətində ilk bağlantı cəhdi 401 qaytardı; compute əməliyyatı təsdiqləndikdən sonra read-only sorğu uğurla keçdi.
2. Render API-yə Neon connection string-i ötürmək cəhdi təhlükəsizlik yoxlaması tərəfindən bloklandı. Məxfi dəyər söhbətə və ya Git-ə çıxarılmadı. DATABASE_URL birbaşa Render Dashboard-da konfiqurasiya edilməlidir.
3. Render Free hər workspace üçün ayda 750 free instance saatı verir; bu saatlar production API ilə staging API arasında ortaqdır. Free API 15 dəqiqə fəaliyyətsizlikdən sonra dayanır. Staging API yalnız qısa sınaqlarda işlədilməli, daimi ping edilməməlidir.
4. Render Free web service SMTP portları 25, 465 və 587 üzərindən çıxış edə bilmir. Mövcud `email_service.py` əvvəl yalnız SMTP STARTTLS istifadə edirdi.
5. PR #36-da Resend HTTPS API (443) üçün opsional adapter və mock testlər hazırlanıb. Dəyişiklik staging branch-ə də köçürülüb, lakin PR Draft olaraq qalır. GitHub CI-də Python 3.11/3.12/3.13 və frontend build testlərinin hamısı uğurludur. Heç bir real e-poçt göndərilməyib.
6. Resend rəsmi Free planı hazırda ayda 3,000 e-poçt və gündə 100 e-poçt limiti göstərir. API key və verified sender domain hələ konfiqurasiya edilməyib.
7. Neon Free layihəsində snapshot yoxdur və avtomatik snapshot schedule qurulmayıb; real pilot üçün backup/restore kifayət qədər təsdiqlənməyib.

## 5. Tamamlanmamış işlər

1. Render Dashboard-da staging API üçün `DATABASE_URL` (Neon connection string) əlavə etmək.
2. Render Dashboard-da ayrıca təsadüfi `JWT_SECRET_KEY` yaratmaq və əlavə etmək.
3. API deploy-unun uğurlu tamamlanmasını və `/health` endpoint-ini yoxlamaq.
4. Alembic migration-ları yalnız staging DB-də tətbiq etmək və schema-nı təsdiqləmək.
5. PR #36-nı production-a deploy etmədən ayrıca saxlamaq; dəyişiklik staging branch-də mövcuddur.
6. E-poçt üçün Resend sender domain/API key-i ayrıca təsdiqləmək və yalnız staging-də test etmək.
7. Sintetik məlumatlarla auth/RBAC/class/assignment/submission/gradebook testlərini aparmaq.
8. Neon backup/restore imkanlarını yoxlamaq və riskini sənədləşdirmək.

## 6. Qəbul meyarları

- Staging URL-ləri production URL-lərindən ayrıdır.
- Staging backend yalnız staging database-ə qoşulur.
- Alembic upgrade və əsas sintetik auth/RBAC/class/assignment/submission/gradebook testləri keçir.
- E-poçt təsdiqi və şifrə bərpası test mailbox ilə yoxlanır.
- Production deploy, production migration və production secret dəyişiklikləri edilmir.
- Real şagird pilotu məktəb, hüquqi və valideyn razılıqları olmadan başlamır.

## 7. İcra qeydi

Neon layihəsi, staging branch/database/rol, Render staging API və frontend yaradılıb. Frontend deploy-u live-dır. Neon read-only bağlantısı yoxlanılıb və compute dayandırılıb. API build keçib, lakin DATABASE_URL olmadığından Alembic başlanğıcında deploy uğursuz olub; DB-də heç bir migration aparılmayıb. Resend adapteri və mock testləri staging branch-də hazırdır, GitHub CI uğurludur. Staging hazır və pilot üçün təsdiqlənmiş sayılmır.
