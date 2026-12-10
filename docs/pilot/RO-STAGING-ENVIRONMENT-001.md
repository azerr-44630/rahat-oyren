# RO-STAGING-ENVIRONMENT-001 — Pulsuz staging mühiti

**Tarix:** 2026-12-10  
**Status:** Neon verilənlər bazası yaradılıb; Render bağlantısı və tətbiq deploy-u gözləyir  
**Əhatə:** Yalnız sintetik məlumatlarla texniki staging hazırlığı

## 1. Məqsəd

Rahat Öyrən üçün ödənişsiz staging variantını production-dan ayrı saxlamaq. Bu mühit production məlumatlarını daşımır və real şagird məlumatı üçün təsdiq sayılmır.

## 2. Yaradılmış resurs

- Provayder: Neon Free.
- Layihə: `rahat-oyren-staging`.
- Region: AWS Europe Central 1 (Frankfurt).
- PostgreSQL: 16.
- Ayrı database: `rahat_oyren_staging`.
- Ayrı rol: `rahat_staging`.
- İlkin compute: 0.25 CU minimum / maksimum.
- Layihənin göstərilən branch logical-size limiti: 1 GiB.
- History retention: 6 saat.
- Compute suspend intervalını hesabın icazə siyasəti ilə dəyişmək mümkün olmadı; provayderin tətbiq etdiyi standart parametr saxlanıldı.
- Database bağlantısı Neon SQL aləti ilə yoxlanıldı: database adı, PostgreSQL versiyası və rol düzgün qaytarıldı.
- Yeni database boşdur: tətbiq cədvəlləri və Alembic migration hələ tətbiq edilməyib.

## 3. Təhlükəsizlik və məlumat sərhədləri

- Production Render database-ə toxunulmayıb.
- Mövcud Neon layihələri və archived production branch-ləri dəyişdirilməyib.
- Staging üçün ayrıca database və rol yaradılıb.
- Heç bir production məlumatı kopyalanmayıb.
- Connection string, parol, JWT secret və digər sirlər bu sənədə və Git-ə yazılmır.
- Real şagird məlumatı, real məktəb hesabları və canlı pilot bu mərhələdə qadağandır.
- Neon layihəsinin public connection siyasəti tətbiq backend-i üçün ayrıca yoxlanmalı; Render service-in şəbəkə imkanları təsdiqlənmədən bağlantı açılmamalıdır.

## 4. Hələ tamamlanmamış işlər

1. Render workspace açıq şəkildə təsdiqlənməlidir; cari icra sessiyasında workspace seçilməyib.
2. Staging API və frontend servisləri production-dan ayrı yaradılmalıdır; production servisləri dəyişdirilməməlidir.
3. Neon DATABASE_URL Render staging API-yə sirr kimi daxil edilməlidir. Dəyər GitHub-a və söhbətə yazılmamalıdır.
4. SMTP üçün HTTPS əsaslı transactional email xidməti araşdırılmalı və ayrıca test edilməlidir. OpenAI API inteqrasiyasına toxunulmur.
5. Alembic migration staging database-də tətbiq edilməli, sonra schema və əsas workflow testləri aparılmalıdır.
6. Backup/restore imkanları və pulsuz plan limitləri yoxlanmalıdır.

## 5. Qəbul meyarları

- Staging URL-ləri production URL-lərindən ayrıdır.
- Staging backend yalnız staging database-ə qoşulur.
- Alembic upgrade və əsas sintetik auth/RBAC/class/assignment/submission/gradebook testləri keçir.
- E-poçt təsdiqi və şifrə bərpası real test mailbox ilə yoxlanır.
- Production deploy, production migration, production secret dəyişiklikləri edilməyib.
- Pilotun real şagird mərhələsi ayrıca hüquqi, məktəb və valideyn razılığı olmadan başlamır.

## 6. İcra qeydi

Neon staging database yaradılıb və read-only SQL yoxlaması uğurludur. Render workspace seçimi tələb olunduğuna görə Render resursları hələ yaradılmayıb. Bu sənəd staging-in tam hazır olduğunu iddia etmir.
