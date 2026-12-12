# RO-DATA-LIFECYCLE-001 — Məlumat xəritəsi və həyat dövrü

**Versiya:** 0.1  
**Tarix:** 2026-12-10  
**Status:** Texniki inventar; hüquqi təsdiq və retention qərarı açıqdır  
**Əhatə:** Rahat Öyrənin mövcud məlumatları və pilot öncəsi tələb olunan nəzarətlər

## 1. Məqsəd

Pilotdan əvvəl hansı məlumatın toplandığını, niyə lazım olduğunu, harada saxlandığını, kimlərin görə bildiyini, necə silindiyini və hansı məlumatın üçüncü tərəfə ötürüldüyünü görünən etmək. Bu sənəd hüquqi rəy və ya razılıq sənədi deyil.

## 2. Mövcud məlumat inventarı

| Məlumat qrupu | Mövcud sahələr / nümunə | Mövcud nəzarət | Açıq məsələ |
|---|---|---|---|
| Hesab | e-poçt, ad, rol, aktivlik, e-poçt təsdiqi, Argon2id şifrə hash-i | autentifikasiya, rol yoxlaması, şifrə hash-i | hesab ixracı və hesab silinməsi endpoint-i yoxdur |
| Məktəb üzvlüyü | təşkilat, istifadəçi, rol, qoşulma/bitmə tarixi | təşkilat scope-u, RBAC, audit | təşkilat məlumatının saxlanma müddəti müəyyən edilməyib |
| Sinif | sinif adı, təsvir, join code, müəllim | təşkilat/sinif səlahiyyəti | join code rotasiyası və arxiv siyasəti |
| Tapşırıq | başlıq, təlimat, maksimum bal, tarix, dərc statusu | sinif müəllimi icazəsi | tapşırıq və qiymətləndirmə retention müddəti |
| Müəllim sual bankı qaralamaları | sual mətni, variantlar, cavab açarı, sinif səviyyəsi, mövzu kodu, mənbə/lisenziya istinadı | yalnız təşkilat üzvü olan müəllim/rəhbərlik; draft və rights_status=review_required; şagird endpoint-i yoxdur | müəlliflik hüququ yoxlaması, müəllim review və retention qaydası açıqdır; qaralama avtomatik dərc edilmir |
| Təhvil və qiymət | cavab mətni, status, bal, müəllim rəyi, tarixlər | şagird yalnız öz təhvilini görür; müəllim sinif üzrə baxır | cavab məzmunu uşağın təhsil məlumatıdır; silinmə və ixrac prosesi |
| Təşkilat sənədləri | başlıq, mətn, növ, auditoriya | təşkilat rolu və auditoriya qaydaları | pilotda həssas sənədlər saxlanmamalıdır |
| İclaslar | başlıq, təsvir, görüş URL-i, iştirakçı | təşkilat üzvlüyü | üçüncü tərəf görüş linklərinin emalı ayrıca qiymətləndirilməlidir |
| Audit jurnalı | icraçı, əməliyyat, obyekt, məhdud struktur detallar | təşkilat scope-u, append-only yazılış | retention, ixrac və insident zamanı giriş qaydası |
| Auth token | token hash-i, məqsəd, bitmə/istifadə vaxtı | xam token saxlanmır; birdəfəlik token | müddəti bitmiş tokenlərin avtomatik təmizlənməsi |
| Rate-limit | SHA-256 bucket key, sayğac, zaman | xam e-poçt/token saxlanmır; köhnə bucket-lər opportunistic silinir | cleanup job və monitorinq |
| Rahat AI yaddaşı | mövzu vəziyyəti, faydalı izah üslubu, şagirdin bildirdiyi maraq, yumor seçimi | şagirdin nəzarəti; ayrıca silmə endpoint-i; psixoloji profil yaradılmır | retention müddəti və account-level export |
| Rahat AI siqnalları | mövzu ID-si, şagirdin açıq hərəkət siqnalı, tarix | söhbət mətni və mood label saxlanmır | hadisə retention müddəti |
| AI keyfiyyət qeydi | daxili bal, hadisə kodu, safety flag | şagird reytinqi deyil | retention və insidentə bağlama qaydası |
| AI istifadə sayğacı | şagird ID-si, gün, sorğu sayı | gündəlik limit | müddət bitdikdən sonra avtomatik silinmə |

## 3. AI məlumat axını — hazırkı koddan təsdiqlənənlər

- Rahat AI söhbət mətni tətbiqin verilənlər bazasında saxlanmır.
- Tətbiqdə strukturlaşdırılmış öyrənmə siqnalları və minimal öyrənmə yaddaşı saxlanılır.
- Şagird yaddaşı üçün GET/PATCH/DELETE endpoint-ləri mövcuddur; DELETE yaddaşı, öyrənmə hadisələrini, keyfiyyət qeydlərini və gündəlik sayğacları silir.
- OpenAI Responses çağırışında store=false istifadə olunur. Bu, provayderin bütün abuse-monitoring retention mexanizmlərinin söndürüldüyünə dair zəmanət deyil.
- OpenAI API inteqrasiyası bu iş paketinin əhatəsindən kənardadır və dəyişdirilmir.
- Main branch-də SMTP vasitəsilə hesab təsdiqi, şifrə bərpası və müəllim dəvəti məktubları göndərilə bilər (PR #15 birləşdirilib). Müəllim dəvəti tokeni yalnız e-poçt linki qəbul ediləndə hesabı təsdiqləyir. Məktubda tədris cavabı və şagird məlumatı daşınmamalıdır.

## 4. Mövcud çatışmazlıqlar

1. Hesab səviyyəsində məlumat ixracı endpoint-i yoxdur.
2. Hesabın tam silinməsi və silinmənin auditləşdirilmiş iş axını yoxdur.
3. AI yaddaşının silinməsi var, lakin təhvil, qiymət, təşkilat üzvlüyü və audit qeydləri üçün istifadəçi/valideyn sorğusu prosesi yoxdur.
4. Bütün məlumat qrupları üçün təsdiqlənmiş retention cədvəli yoxdur.
5. Ehtiyat nüsxələrin retention müddəti və silinmiş məlumatın backup-dan nə vaxt çıxması müəyyən edilməyib.
6. Backend loglarının həssas məlumat redaksiyası və hosting provayderinin log retention qaydaları təsdiqlənməyib.
9. Frontend bearer access token hazırda localStorage-də saxlanılır. Bu, özlüyündə təsdiqlənmiş XSS boşluğu demək deyil, lakin eyni mənşəli script komprometasiya olunarsa token oğurluğu riskini artırır. Pilotdan əvvəl XSS threat-model, Content-Security-Policy (CSP), üçüncü tərəf scriptlərinin qadağan edilməsi və HttpOnly/Secure/SameSite cookie arxitekturasının üstünlükləri ayrıca qiymətləndirilməlidir. Bu dəyişiklik auth arxitekturasını və CSRF modelini dəyişə biləcəyindən təsdiqsiz tətbiq edilmir.
7. Valideyn razılığı, məktəb razılığı və məlumat emalı razılaşmasının texniki reyestri mövcud deyil.
8. Provayderə ötürülən məlumat, region, alt-emalçılar və müqavilə şərtləri hüquqi baxışdan keçməyib.

## 5. Məcburi məlumat minimallaşdırılması

- FİN, yaşayış ünvanı, sağlamlıq məlumatı, biometrik məlumat və artıq identifikatorlar toplanmır.
- Şagirdlər üçün ictimai reytinq, davranış profili və psixoloji diaqnoz yaradılmır.
- Analitika yalnız tədris məqsədi üçün zəruri, mümkün olduqda ümumiləşdirilmiş göstəricilərlə aparılır.
- Audit qeydlərinə şifrə, token, tam cavab mətni və lazımsız şəxsi məlumat daxil edilmir.
- Mövcud CSV gradebook ixracı yalnız sinif müəlliminə, sinif scope-u daxilində, minimal qiymət kitabçası sahələrini verir; raw cavab mətni, e-poçt və hesab ID-si ixrac edilmir. İxrac audit olunur və no-store qaydası ilə qaytarılır.

## 6. Retention qərarı — insan/hüquqi qapı

Bu mərhələdə heç bir retention müddəti uydurulmur və avtomatik silinmə müddəti özbaşına tətbiq edilmir. Layihə sahibi və hüquq məsləhətçisi aşağıdakı qruplar üçün müddətləri yazılı təsdiqləməlidir:
- hesab və təşkilat üzvlüyü;
- tapşırıq, təhvil, qiymət və müəllim rəyi;
- AI yaddaşı, siqnalları, keyfiyyət qeydləri və sayğaclar;
- audit və təhlükəsizlik insidentləri;
- auth tokenləri və rate-limit bucket-ləri;
- backup və hosting logları.

Təsdiqdən sonra hər qrup üçün retention job, silinmə audit qeydi, backup expiry və bərpa zamanı silinmə qaydası hazırlanmalıdır.

## 7. Real şagird məlumatı üçün buraxılış qapısı

Real şagird məlumatı yalnız aşağıdakılar tamamlandıqdan sonra istifadə oluna bilər:
1. hüquqi əsas və məktəb razılığı;
2. valideyn/qanuni nümayəndə razılığı və şagirdə yaşa uyğun izah;
3. məlumat xəritəsi və retention cədvəlinin təsdiqi;
4. provayder və SMTP məlumat ötürülməsi baxışı;
5. access/export/correction/deletion proseduru;
6. insident cavabı və əlaqələndirmə planı;
7. müəllim nəzarəti və pilotun dayandırılması mexanizmi.

**Hazırkı status:** real uşaq məlumatı ilə pilot üçün bloklanıb; sintetik məlumatla texniki sınaq mümkündür.
