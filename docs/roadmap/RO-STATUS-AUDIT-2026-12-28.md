# Rahat Öyrən — status auditi (2026-12-28)

**Audit tarixi:** 28 dekabr 2026  
**Əsas mənbə:** `main` branch, son yoxlanmış commit `d7910189ae62b4543eb96d1fc269df4b478a0851`  
**Əhatə:** 3 mərhələli texniki icra qərarı, 5 illik yol xəritəsi və `RO-100-ACTIVITY-REGISTER-001`.

## 1. İcra qərarı

Yeni yol xəritəsi yaratmaq lazım deyil. Əvvəl təsdiqlənmiş üçmərhələli plan və 3 noyabr 2026 tarixli beşillik plan qüvvədə saxlanılır. Bu sənəd onların əvəzi deyil; mövcud sübutların tarixli vəziyyət qeydidir.

Birinci mərhələnin son texniki işi kimi razılaşdırılmış PR-lər (#68, #71, #83, #84, #98–#103) main-ə birləşdirilib. 28 dekabr tarixli main CI və Security Scans uğurludur. Bu, həmin commit üçün avtomatlaşdırılmış yoxlamaların keçdiyini göstərir; real müəllim pilotu, hüquqi təsdiq və ya production buraxılışı demək deyil.

## 2. Tamamlanmış texniki nəticələr — sübut mövcuddur

- Rahat AI üçün sinif üzvlüyündən server tərəfində təsdiqlənən sinif və sinif səviyyəsi konteksti əlavə edilib.
- Kurikulum sübutu ayrıca təsdiqlənmədikdə sistem onu təsdiqlənmiş kimi təqdim etmir; yerli RAG mövzu, sinif, fənn və dil üzrə süzgəcdən keçir.
- Müəllim sual bankı 1–11-ci sinifləri dəstəkləyir; yeni suallar hüquq və məzmun yoxlaması tamamlanana qədər qaralama/review vəziyyətində qalır.
- Azərbaycan dili korpusu üçün məxfilik nəzərə alınan audit aləti əlavə edilib. Alət özü təlim hüququ vermir və nümunələr avtomatik olaraq təlimə buraxılmır.
- Korpus ixracında hüquq mənşəyi yoxlaması sərtləşdirilib; natamam və qeyri-müəyyən hüquq sübutu olan material buraxılmır.
- Rahat AI üçün prompt təhlükəsizliyi, dialoq kontekstinin təhlükəsiz saxlanması, e-poçt təsdiqi və login limitləri üzrə düzəlişlər main-ə daxil edilib.

## 3. Açıq texniki iş

### PR #70 — aktiv xatırlama cəhdlərinin saxlanması

- Vəziyyət: açıq, Draft; Phase 2 kimi işarələnib.
- Mövcud: append-only cəhd modeli, DB məhdudiyyətləri, miqrasiya və ilkin testlər.
- Son branch CI: uğurlu.
- Miqrasiya əvvəlki köhnə revision-dan cari migration head-ə düzəldilib.
- Lakin branch hazırkı `main`-dən 32 commit geridədir və 11 commit irəlidədir; compare nəticəsi `diverged`-dir.
- Hələ yoxdur: şagirdə məxsus autentifikasiya olunmuş API, due-list, müəllim üçün sinif/təşkilat scope-u, retention, ixrac/silmə siyasəti, audit və rate-limit, server tərəfindən yoxlanmış cavab sübutu.
- Qərar: bu PR production funksiyası kimi birləşdirilməməlidir. Əvvəl cari main üzərinə təhlükəsiz rebase və ayrıca API/RBAC/məxfilik işləri, sonra tam test.

### Digər texniki işlər

- Sual bankının draft suallarını yalnız hüquq və müəllim yoxlamasından keçmiş məzmuna çevirmək.
- Çoxseçimli, doğru/səhv və rəqəm cavabları üçün etibarlı qiymətləndirmə axınını tamamlamaq və müəllim tərəfindən təsdiqlənmiş sınaq dəsti qurmaq.
- Fərdi və sinif analitikasında tapşırıq tarixçəsi, mövzu üzrə nəticə, təkrar səhv və irəliləyiş görünüşünü sübutla tamamlamaq.
- Rahat AI üçün real, hüquqları yoxlanmış Azərbaycan dili müəllim–şagird dialoqları toplamaq; sintetik nümunələri real korpus kimi təqdim etməmək.
- Real korpusla müstəqil müəllim qiymətləndirməsi və held-out keyfiyyət sınaqlarını aparmaq.
- Audio və uzunmüddətli bilik əlaqələndirməsini yalnız məxfilik, lisenziya və keyfiyyət qapıları müəyyən edildikdən sonra planlaşdırmaq.
- Rust prototipi və performans müqayisəsi ayrıca eksperimentdir; əsas məhsulun hazır olmasının şərti deyil.

## 4. Real insan iştirakı tələb edən açıq işlər

Aşağıdakı nəticələri kod yazmaqla və ya sənəd hazırlamaqla tamamlanmış saymaq olmaz:

1. Müəllimlərlə problem müsahibələri və real iş axınının müşahidəsi.
2. Müəllimin hazırkı yoxlama vaxtının ölçülməsi və prototipin 5 müəllimlə istifadəyə yararlılıq sınağı.
3. Nəzarətli 5–10 müəllim pilotunun başlanması, həftəlik ölçmələr və yekun rəy.
4. Real məzmunun müəlliflik/lisenziya icazələrinin yazılı təsdiqi.
5. Yetkinlik yaşına çatmayanlar, valideyn razılığı, fərdi məlumatlar, qeydiyyat/icazə və transsərhəd ötürmə üzrə hüquqşünas rəyi.
6. Production/staging backup, retention və faktiki bərpa məşqi.
7. Büdcə tavanı, xərclərin uçotu, qiymət sınağı və real ödəniş istəyinin ölçülməsi.

Bu bəndlər üzrə istifadəçi, müəllim, hüquqşünas və ya xidmət sahibi tərəfindən verilmiş real sübut olmadan status “tamamlandı” edilə bilməz.

## 5. İcra ardıcıllığı

1. **Əvvəl məhsulun I mərhələ qapıları:** sual bankı və cavab yoxlaması üçün hüquqi mənşəli, müəllim yoxlamalı kiçik riyaziyyat sınaq dəsti; yanlış və alternativ cavab testləri.
2. **Sonra ölçülə bilən pilot hazırlığı:** əsas müəllim axınları, fərdi/sinif hesabatı, mobil və zəif şəbəkə sınaqları, backup/restore sübutu.
3. **Rahat AI məlumat bazası:** hüquqları təsdiqlənmiş mənbələr, razılıqlı dialoq toplama, real müəllim qiymətləndirməsi və müstəqil keyfiyyət hesabatı.
4. **Phase 2:** PR #70 yalnız rebase, API/RBAC, audit, retention/export/deletion və server-verified learning evidence tamamlandıqdan sonra.
5. **Pilot və kommersiya qərarı:** hüquqi yoxlama və valideyn razılığı tamamlandıqdan sonra, 5–10 müəllimlə nəzarətli pilot və real vaxt/ödəniş ölçmələri.

## 6. Reyestr barədə qeyd

`RO-100-ACTIVITY-REGISTER-001.md` sənədindəki 16 tamamlandı / 23 qismən / 61 sübut yoxdur bölgüsü 12 dekabr 2026 tarixli auditə aiddir. Bu rəqəmlər 28 dekabr üçün yenilənmiş say kimi istifadə edilməməlidir. Bu sənəd yeni sübutları qeyd edir, lakin 100 bəndin hamısı yenidən ayrıca yoxlanmadan yeni yekun say elan etmir.

## 7. Buraxılış prinsipi

Kodun yazılması, CI-nin keçməsi, PR-in birləşdirilməsi, production deploy və real pilot ayrı-ayrı mərhələlərdir. Heç biri digərinin sübutu kimi qəbul edilmir. Şagird məlumatı, uşaq təhlükəsizliyi, lisenziya və kurikulum təsdiqi üzrə “fail closed” prinsipi saxlanılır.
