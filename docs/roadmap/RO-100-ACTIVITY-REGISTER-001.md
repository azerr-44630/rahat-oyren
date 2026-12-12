# Rahat Öyrən — 100 fəaliyyət üzrə icra reyestri

**Mənbə:** Rahat_Oyren_5_illik_Tamamlanmis_Plan_2026-11-03.pptx, slaydlar 36–45. Fəaliyyət, gözlənilən çıxış, məsul rol və plan vaxtı mənbədəki kimi saxlanılıb.

**Audit bazası:** GitHub main branch-inə 12.12.2026 tarixli baxış. “Tamamlandı” konkret kod/test/sənəd sübutu olan bənddir. “Qismən” qismən qurulmuş, lakin çıxışı və ya real sınağı natamam olan bənddir. “Başlanmayıb / sübut yoxdur” bu auditdə təsdiqləyici sübut tapılmayan bənddir; bu, işin heç vaxt görülmədiyinin qəti iddiası deyil.

| Status | Say |
|---|---:|
| Tamamlandı | 16 |
| Qismən | 23 |
| Başlanmayıb / sübut yoxdur | 61 |
| **Cəmi** | **100** |

## Problem və bazar araşdırması

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 1 | Layihənin əsas problemini bir cümlə ilə müəyyən et. | Təsdiqlənmiş problem bəyanatı | Layihə rəhbəri | M1 | Tamamlandı | README.md; docs/STATUS.md — problemin məqsədi və mövqeləndirməsi yazılıb. |
| 2 | Kürdəmir və yaxın ərazilərdən 10 riyaziyyat müəllimi seç. | Müsahibə siyahısı | Layihə rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 3 | İlk 5 müəllimlə yarı-strukturlaşdırılmış müsahibə keçir. | 5 müsahibə qeydi | Layihə rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 4 | Növbəti 5 müəllimlə eyni sual çərçivəsində danış. | 10 müsahibəlik ilkin baza | Layihə rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 5 | Bir müəllimin tapşırıq vermə prosesini müşahidə et. | İş axını xəritəsi | Məhsul rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 6 | Bir müəllimin yoxlama vaxtını real tapşırıqla ölç. | Başlanğıc vaxt ölçüsü | Məhsul rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 7 | İstifadə edilən kitab, test və rəqəmsal vasitələri siyahıya al. | Mənbə və vasitə siyahısı | Məzmun məsulu | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 8 | Müəllimlərdən ən çox vaxt aparan üç işi sıralamağı istə. | Prioritetləşdirilmiş problem siyahısı | Layihə rəhbəri | M1–M2 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 9 | Şagirdlərin tapşırığı gecikdirmə səbəblərini araşdır. | Şagird maneələri qeydi | Məhsul rəhbəri | M2 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 10 | Müsahibə nəticələrindən hədəf müəllim profilini yaz. | İlkin istifadəçi profili | Layihə rəhbəri | M2 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Məhsul və istifadəçi təcrübəsi

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 11 | Müəllim qeydiyyatının addımlarını müəyyən et. | Müəllim qeydiyyat sxemi | Məhsul rəhbəri | M2 | Tamamlandı | AuthView və teacher invitation axını mövcuddur; tam istifadəçi sınağı yoxdur. |
| 12 | Şagird qeydiyyatının addımlarını müəyyən et. | Şagird qeydiyyat sxemi | Məhsul rəhbəri | M2 | Tamamlandı | AuthView və auth registration endpoint/testləri. |
| 13 | Müəllim otağı yaratma ekranını çək. | Otaq yaratma prototipi | Məhsul rəhbəri | M2 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 14 | Dəvət kodu ilə qoşulma ekranını hazırla. | Qoşulma prototipi | Məhsul rəhbəri | M2 | Tamamlandı | PR: student class join code — şagird UI-si, e-poçt təsdiqi, 16 simvolluq kod, 10/10 dəqiqə rate-limit, təşkilat/sinif üzvlüyü və RBAC testləri; kod şagird cavablarında gizlədilir. |
| 15 | Tapşırıq seçmə ekranında mövzu filtrlərini qur. | Tapşırıq seçmə prototipi | Məhsul rəhbəri | M2 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 16 | Tapşırıq üçün son tarix və təlimat sahələrini müəyyən et. | Tapşırıq forması | Məhsul rəhbəri | M2–M3 | Tamamlandı | PR: assignment due date — müəllim forması son tarix və təlimatı göndərir; API UTC tarixini saxlayır və test edir. |
| 17 | Şagird cavab təqdim etmə ekranını sına. | Cavab ekranı prototipi | Məhsul rəhbəri | M3 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 18 | Müəllim üçün fərdi şagird hesabatını çək. | Fərdi hesabat prototipi | Məhsul rəhbəri | M3 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 19 | Sinif üzrə mövzu xülasəsinin görünüşünü hazırla. | Sinif hesabatı prototipi | Məhsul rəhbəri | M3 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 20 | 5 müəllimlə prototipin istifadəsini yoxla və dəyişiklikləri qeyd et. | Prototip sınaq hesabatı | Məhsul rəhbəri | M3 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Texniki baza və hesablar

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 21 | İstifadəçi hissəsi, server və məlumat bazası texnologiyalarını seç. | Texnologiya qərar sənədi | Tərtibatçı | M3 | Tamamlandı | README.md — FastAPI, PostgreSQL, React/Vite seçimi. |
| 22 | İstifadəçi və rol məlumat sxemini yarat. | İstifadəçi cədvəli | Tərtibatçı | M3 | Tamamlandı | User modeli və auth/RBAC testləri. |
| 23 | Müəllim otağı və dəvət kodu məlumat sxemini yarat. | Otaq məlumat modeli | Tərtibatçı | M3–M4 | Tamamlandı | Organization/class modelləri və miqrasiyalar. |
| 24 | Tapşırıq, sual və cavab məlumat sxemini yarat. | Tapşırıq məlumat modeli | Tərtibatçı | M4 | Qismən | PR: teacher question bank — təşkilat scope-lu sual modeli əlavə olunur; sualın tapşırığa bağlanması və şagird cavablarının sual səviyyəsində saxlanması hələ yoxdur. |
| 25 | Nəticə və səhv tarixçəsi üçün məlumat sxemini yarat. | Nəticə məlumat modeli | Tərtibatçı | M4 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 26 | Şifrə saxlanması üçün təhlükəsiz heşləmə tətbiq et. | Təhlükəsiz giriş modulu | Tərtibatçı | M4 | Tamamlandı | Argon2id tətbiqi və password testləri. |
| 27 | Müəllim və şagird rolları üzrə giriş qaydalarını yaz. | İcazə matrisi | Tərtibatçı | M4 | Tamamlandı | RBAC testləri və server-side icazə yoxlamaları. |
| 28 | Hər otağın məlumatını digər otaqlardan ayıran yoxlamalar əlavə et. | Otaqlararası ayrılıq sınağı | Tərtibatçı | M4–M5 | Tamamlandı | Organization-scoped RBAC testləri. |
| 29 | API sorğuları üçün giriş yoxlaması və sürət məhdudiyyəti qur. | Sorğu mühafizəsi | Tərtibatçı | M5 | Tamamlandı | Rate-limit testləri. |
| 30 | Ehtiyat nüsxə və bərpa prosedurunu sına. | Bərpa sınağı protokolu | Tərtibatçı | M5 | Qismən | PR #43: CI-də PostgreSQL 16 sintetik backup/restore smoke testi uğurludur; production/staging backup, retention və real bərpa məşqi hələ sübut edilməyib. |

## Məzmun və sual bankı

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 31 | İlk riyaziyyat mövzularını pilot müəllimlərlə seç. | Mövzu siyahısı | Fənn müəllimi | M3 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 32 | Hər mövzu üçün ölçüləcək öyrənmə nəticəsini yaz. | Mövzu–nəticə xəritəsi | Fənn müəllimi | M3–M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 33 | İstifadə hüququ aydın olan 30 ilkin sual hazırla və ya əldə et. | 30 suallıq sınaq bankı | Məzmun məsulu | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 34 | Hər sualın düzgün cavabını ikinci müəllimə yoxlat. | Yoxlanmış cavab açarı | Fənn müəllimi | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 35 | Suallara çətinlik səviyyəsi əlavə et. | Çətinlik etiketləri | Məzmun məsulu | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 36 | Hər sualı mövzu və alt mövzu ilə əlaqələndir. | Mövzu etiketləri | Məzmun məsulu | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 37 | Alternativ düzgün cavabları və yazılış qaydasını qeyd et. | Alternativ cavab cədvəli | Fənn müəllimi | M4–M5 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 38 | Ölçü vahidləri və yuvarlaqlaşdırma qaydasını müəyyən et. | Rəqəm cavabı standartı | Fənn müəllimi | M5 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 39 | Hər sualın mənbə və lisenziya məlumatını saxla. | Məzmun hüquqları reyestri | Məzmun məsulu | M4–M5 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 40 | Müəllimin öz sualını əlavə etməsi üçün sadə forma yarat. | Sual əlavə etmə forması | Tərtibatçı | M5 | Tamamlandı | PR: teacher question bank — müəllim forması və təşkilat-scoped API; suallar draft və rights_review_required qalır, şagird endpoint-i yoxdur. |

## Cavabların yoxlanması

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 41 | Çoxseçimli cavabların avtomatik yoxlanmasını yaz. | Çoxseçimli yoxlama modulu | Tərtibatçı | M5 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 42 | Doğru/səhv cavablarının yoxlanmasını yaz. | Doğru/səhv yoxlaması | Tərtibatçı | M5 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 43 | Dəqiq rəqəm cavablarının yoxlanmasını yaz. | Rəqəm yoxlaması | Tərtibatçı | M5–M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 44 | Vergül və nöqtə kimi yazılış fərqlərini idarə et. | Yazılış normallaşdırması | Tərtibatçı | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 45 | Alternativ cavab siyahısına əsaslanan yoxlama əlavə et. | Alternativ cavab yoxlaması | Tərtibatçı | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 46 | Qeyri-müəyyən cavabları müəllim yoxlamasına ötür. | Müəllimə ötürmə qaydası | Tərtibatçı | M6 | Tamamlandı | Müəllim qiymətləndirmə endpoint-i mövcuddur; audit və UI tamlığı ayrıca yoxlanmalıdır. |
| 47 | Müəllimin nəticəni əl ilə dəyişməsinə imkan yarat. | Nəticə düzəliş funksiyası | Tərtibatçı | M6 | Tamamlandı | PR: audited grade corrections — müəllim qiymətləndirilmiş təhvilin balını yenidən dəyişə bilər; yalnız sinif müəllimi icazəsi ilə. |
| 48 | Əl ilə düzəlişin səbəbini və vaxtını saxla. | Düzəliş jurnalı | Tərtibatçı | M6 | Tamamlandı | PR: audited grade corrections — düzəliş səbəbi, əvvəlki/yeni bal və UTC vaxtı append-only audit jurnalında saxlanır; səbəb mətninin uzunluğu 500 simvolla məhdudlaşdırılır. |
| 49 | Dəstəklənən sual növləri üçün avtomatik sınaq dəsti qur. | Yoxlama sınaq dəsti | Tərtibatçı | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 50 | Sınaq nəticələrini fənn müəllimi ilə tutuşdur. | Yoxlama dəqiqliyi protokolu | Fənn müəllimi | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Fərdi və sinif analitikası

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 51 | Şagirdin tapşırıq tarixçəsini göstər. | Şagird tarixçəsi ekranı | Tərtibatçı | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 52 | Şagird nəticələrini mövzuya görə qruplaşdır. | Mövzu nəticəsi cədvəli | Tərtibatçı | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 53 | Şagirdin təkrar səhvlərini ayrıca işarələ. | Təkrar səhv göstəricisi | Tərtibatçı | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 54 | Sinif üzrə ən çox səhv edilən mövzuları hesabla. | Sinif mövzu xülasəsi | Tərtibatçı | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 55 | Müəllimə cavabları fərdi şagird üzrə açmağa imkan ver. | Fərdi baxış | Tərtibatçı | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 56 | Müəllimə səhv suallardan yeni tapşırıq yaratma imkanı ver. | Təkrar tapşırıq axını | Tərtibatçı | M8 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 57 | Şagirdin əvvəlki nəticəsi ilə son nəticəsini müqayisə et. | İrəliləyiş görünüşü | Tərtibatçı | M8 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 58 | Müəllim hesabatını cədvələ ixrac et. | Nəticə ixracı | Tərtibatçı | M8 | Tamamlandı | Gradebook CSV export endpoint-i və testi. |
| 59 | Hesabatda az məlumatlı nəticələri ayrıca işarələ. | Məlumat keyfiyyəti işarəsi | Məhsul rəhbəri | M8 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 60 | Hesabatın müəllimin qərarına kömək edib-etmədiyini yoxla. | Müəllim rəy protokolu | Məhsul rəhbəri | M8 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Pilot, keyfiyyət və təhlükəsizlik

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 61 | Ən azı 50 nümunə cavabdan ibarət sınaq dəsti hazırla. | 50 cavablıq sınaq bazası | Fənn müəllimi | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 62 | Yanlış cavabın düzgün kimi qəbul edilmədiyini yoxla. | Mənfi sınaq nəticəsi | Tərtibatçı | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 63 | Düzgün alternativ cavabın rədd edilmədiyini yoxla. | Alternativ cavab sınağı | Tərtibatçı | M6 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 64 | Mobil telefonda əsas ekranların işləməsini yoxla. | Mobil uyğunluq siyahısı | Məhsul rəhbəri | M7 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 65 | Yavaş internetdə cavab göndərilməsini sına. | Zəif şəbəkə sınağı | Tərtibatçı | M7 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 66 | İki müəllimin məlumatlarının qarışmadığını yoxla. | Məlumat ayrılığı sınağı | Tərtibatçı | M7 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 67 | Şagirdin başqa otağın tapşırığını görə bilmədiyini yoxla. | İcazə sınağı | Tərtibatçı | M7 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 68 | 5 müəllimlə nəzarətli pilot başlat. | Pilot başlanğıc protokolu | Layihə rəhbəri | M9 | Başlanmayıb / sübut yoxdur | Real 5 müəllimlik pilotun başlandığını təsdiqləyən sübut yoxdur. |
| 69 | Pilot ərzində həftəlik vaxt və istifadə ölçmələrini apar. | Həftəlik pilot hesabatı | Məhsul rəhbəri | M9–M10 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 70 | Pilotun sonunda müəllim və şagird rəylərini topla. | Pilot yekun hesabatı | Layihə rəhbəri | M10 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Satış və müştəri dəstəyi

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 71 | İlk müəllim seqmentini və əlaqə kanallarını seç. | Hədəf seqment sənədi | Layihə rəhbəri | M1–M2 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 72 | Müəllim üçün bir səhifəlik məhsul izahı hazırla. | Təqdimat vərəqi | Məhsul rəhbəri | M8 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 73 | 10 müəllimə fərdi məhsul nümayişi et. | Nümayiş qeydləri | Layihə rəhbəri | M8–M9 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 74 | 5 müəllimə məhdud pilot təklif et. | Pilot razılaşmaları | Layihə rəhbəri | M9 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 75 | Pilotun məqsədini, müddətini və ölçülərini yazılı təsdiqlə. | Pilot şərtləri | Layihə rəhbəri | M9 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 76 | Pulsuz sınağın müddətini və məhdudiyyətlərini müəyyən et. | Sınaq qaydası | Layihə rəhbəri | M10 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 77 | Üç qiymət variantını müəllimlərlə yoxla. | Qiymət sınağı qeydi | Layihə rəhbəri | M11 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 78 | Bir hazırlıq mərkəzi ilə ehtiyac görüşü keçir. | Mərkəz ehtiyacları | Layihə rəhbəri | M11 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 79 | İmtina edən müəllimlərin səbəblərini qruplaşdır. | İmtina səbəbləri | Müştəri dəstəyi | M10–M12 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 80 | Müştəri müraciətləri üçün cavab müddəti qaydası yaz. | Dəstək qaydası | Müştəri dəstəyi | M10 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Maliyyə və idarəetmə

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 81 | Layihə üçün ayrıca gəlir-xərc cədvəli yarat. | Maliyyə reyestri | Layihə rəhbəri | M1 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 82 | Server, domen və proqram xərclərinin qiymət təkliflərini topla. | Texniki xərc siyahısı | Layihə rəhbəri | M2 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 83 | Aylıq xərc tavanı və təsdiq qaydasını müəyyən et. | Büdcə limiti sənədi | Layihə rəhbəri | M2 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 84 | Layihəyə sərf olunan iş saatlarını qeyd et. | Əmək vaxtı jurnalı | Bütün icraçılar | M1-dən etibarən | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 85 | Hər xərc üçün qəbz və məqsəd saxla. | Xərc sübutları qovluğu | Layihə rəhbəri | Davamlı | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 86 | Aylıq plan və fakt gəliri müqayisə et. | Gəlir fərqi hesabatı | Layihə rəhbəri | Aylıq | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 87 | Aylıq plan və fakt xərcləri müqayisə et. | Xərc fərqi hesabatı | Layihə rəhbəri | Aylıq | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 88 | Böyük büdcə fərqinə səbəb və tədbir yaz. | Düzəldici tədbir qeydi | Layihə rəhbəri | Aylıq | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 89 | Müştəri əldəetmə xərcini kanal üzrə hesabla. | Satış kanalı hesabatı | Layihə rəhbəri | Rüblük | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 90 | İlin sonunda davam et/dəyiş/dayandır qərarı hazırla. | İllik idarəetmə qərarı | Layihə rəhbəri | İllik | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## Hüquq, məxfilik və böyümə

| # | Konkret fəaliyyət | Gözlənilən çıxış | Məsul rol | Vaxt | Status | Sübut / qeyd |
|---:|---|---|---|---|---|---|
| 91 | Fərdi məlumatların hansı məqsədlə toplandığını xəritələndir. | Məlumat xəritəsi | Hüquqşünas + rəhbər | M2 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 92 | Məlumatların mülkiyyətçisi və operator rollarını hüquqi baxımdan müəyyən et. | Rol və məsuliyyət rəyi | Hüquqşünas | M2–M3 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 93 | Razılıq mətnini və geri götürmə prosesini hüquqşünasla yoxla. | Razılıq sənədi | Hüquqşünas | M3 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 94 | Yetkinlik yaşına çatmayan istifadəçilər üçün qanuni nümayəndə prosesini yoxla. | Valideyn/qanuni nümayəndə axını | Hüquqşünas | M3 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 95 | Fərdi məlumat sistemi üçün qeydiyyat və xüsusi icazə tələbinin tətbiqini hüquqi rəyə çıxar. | Yazılı uyğunluq rəyi | Hüquqşünas | M3 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 96 | Məlumatların saxlanma, silinmə və ehtiyat nüsxə qaydasını təsdiqlə. | Məlumat həyat dövrü qaydası | Tərtibatçı + hüquqşünas | M4 | Qismən | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 97 | Xarici server və xidmətlərdən istifadə zamanı transsərhəd ötürmə riskini yoxla. | Təchizatçı və ötürmə yoxlaması | Hüquqşünas + tərtibatçı | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 98 | Məzmun üçün müəllif və nəşriyyat lisenziya şablonunu hazırla. | Lisenziya müqaviləsi layihəsi | Hüquqşünas | M4 | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 99 | Fizika üzrə ikinci fənn tələbatını ayrıca araşdır. | Fizika tələb hesabatı | Layihə rəhbəri | 2-ci il | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |
| 100 | Kimya üzrə ikinci fənn tələbatını ayrıca araşdır. | Kimya tələb hesabatı | Layihə rəhbəri | 2–3-cü il | Başlanmayıb / sübut yoxdur | Bu auditdə konkret təsdiqləyici sübut tapılmayıb. |

## İcra qaydası

- Status dəyişəndə PR/commit, test nəticəsi, sənəd və ya real pilot qeydi sübut kimi əlavə edilməlidir.
- Kodun yazılması production deploy, real istifadə və ya pilot nəticəsi ilə eyniləşdirilmir.
- Hüquqi təsdiq, valideyn razılığı, məzmun lisenziyası, ödəniş və production dəyişiklikləri insan təsdiqlərindən sonra tamamlanmış sayıla bilər.
- Növbəti auditdə hər sətrin statusu yenidən yoxlanmalı, audit tarixi və sübut yenilənməlidir.

## Dəqiqləşdirmə

Əvvəlki söhbətdə deyilən 22/100 rəqəmi ilkin kobud qiymətləndirmə idi. Bu reyestrdə yalnız ayrıca yoxlanıla bilən sübutlara əsaslanan say verilir; əvvəlki rəqəm təsdiqlənmiş yekun göstərici sayılmamalıdır.
