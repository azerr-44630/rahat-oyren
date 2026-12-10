# RO-PILOT-EVALUATION-001 — Müəllim pilotu və ölçmə protokolu

**Versiya:** 0.1  
**Status:** Təklif olunan protokol; canlı pilotdan əvvəl layihə sahibi və məktəb tərəfindən təsdiqlənməlidir

## 1. Pilotun məqsədi

Rahat Öyrənin müəllimin inzibati/metodiki yükünü azaldıb-azaltmadığını, tapşırıq və qiymətləndirmə dövrəsinin aydınlığını və platformanın texniki etibarlılığını ölçmək. Məqsəd platformanın dövlət sistemlərini əvəz etməsi deyil.

## 2. Mərhələlər

### Mərhələ A — Sintetik texniki sınaq
- Real uşaqların məlumatı istifadə edilmir.
- Admin, direktor, müəllim və şagird rolları sintetik hesablarla sınaqdan keçirilir.
- Təşkilat izolyasiyası, hesab təsdiqi, tapşırıq, təhvil, müəllim qiyməti, audit və CSV ixracı yoxlanılır.
- E-poçt dəvəti yalnız test ünvanlarına göndərilir.
- API açarı və canlı AI cavablarının qiymətləndirilməsi bu protokola daxil deyil; OpenAI API inteqrasiyası ayrıca saxlanılır.

### Mərhələ B — Müəllim ehtiyacının sübutu
- 20 müəllimlə strukturlaşdırılmış müsahibə.
- Tapşırıq hazırlama, cavab yoxlama, rəy yazma və nəticə toplama vaxtı ölçülür.
- İndiki iş üsulu və Rahat Öyrən prototipindəki eyni tapşırıq müqayisə edilir.
- İştirak könüllüdür; müsahibə qeydlərində şagird adı və şəxsi məlumat saxlanmır.

### Mərhələ C — Məhdud müəllim pilotu
- Hədəf: 5 könüllü müəllim, 2 həftə.
- İlk canlı sınaq yalnız hüquqi və təhlükəsizlik qapıları keçildikdən sonra.
- Şagirdlər iştirak edərsə, məktəb icazəsi, valideyn/qanuni nümayəndə razılığı və yaşa uyğun məlumatlandırma əvvəlcədən olmalıdır.
- Pilotda yalnız əvvəlcədən təsdiqlənmiş fənn/sinif və müəllim yoxlamasından keçmiş material istifadə edilir.
- İlk təsdiqlənmiş dataset əhatəsi: 1–4-cü sinif riyaziyyatı, Azərbaycan dilində. Digər fənn/sinif təsdiqlənmiş sayılmır.

## 3. Ölçüləcək göstəricilər

### Müəllim vaxtı
- Bir tapşırığın hazırlanmasına sərf olunan dəqiqə.
- Bir cavabın yoxlanmasına sərf olunan dəqiqə.
- Bir şagirdə rəy hazırlamaq üçün sərf olunan dəqiqə.
- Sinif üzrə nəticəni toplamaq üçün sərf olunan dəqiqə.

### İş axınının keyfiyyəti
- Tapşırıq yaratma/dərc etmə uğur faizi.
- Şagird təhvilinin uğur faizi.
- Müəllim qiymətləndirməsinin tamamlanma faizi.
- Səhv, təkrar əməliyyat və dəstək müraciətlərinin sayı.
- Məlumat izolyasiyası və icazəsiz giriş testlərinin nəticəsi.

### İştirakçı təcrübəsi
- Müəllimin workflow aydınlığı barədə könüllü rəyi.
- Müəllimin iş yükündə hiss etdiyi dəyişiklik.
- Şagird mərhələsi açılarsa, yaşa uyğun və könüllü qısa rəy; ad, reytinq və həssas profil olmadan.

## 4. Uğur meyarları

Pilot başlamazdan əvvəl aşağıdakı ilkin hədlər təklif olunur. Bunlar **layihə sahibi və məktəb tərəfindən təsdiqlənməli qəbul hədləridir**, təsdiq olmadan canlı pilot üçün icazə sayılmır:

| Göstərici | Təklif olunan hədd | Ölçmə qaydası |
|---|---:|---|
| Müəllimlərin workflow-u tamamlaya bilməsi | ən azı 4/5 müəllim | dəvət/qeydiyyat, sinif, tapşırıq, təhvil, qiymətləndirmə və ixracın sonadək tamamlanması |
| Tapşırıq dövrəsinin texniki uğuru | ən azı 95% | sintetik/staging workflow addımlarının uğurlu sayı / ümumi cəhd |
| Müəllim vaxtına təsir | müqayisə edilən tapşırıq işində median ən azı 20% azalma | eyni və ya müqayisə oluna bilən tapşırıq üzrə əvvəl/sonra dəqiqələr; yalnız ölçülmüş nəticə |
| Təkrar istifadə niyyəti | ən azı 4/5 müəllim | könüllü “növbəti həftə yenidən istifadə edərdim” cavabı |
| Kritik təhlükəsizlik və məxfilik hadisəsi | 0 | P0/P1 insident, tenant sızması, icazəsiz giriş və ya uşaq təhlükəsizliyi pozuntusu olmamalıdır |
| Kritik testlər | 100% keçid | autentifikasiya, RBAC, tenant izolyasiyası, məlumat ixracı və backup/restore testləri |

Nümunə sayı 5 müəllim olduğuna görə nəticələr statistik ümumiləşdirmə kimi təqdim edilmir; yalnız pilot qərarını dəstəkləyən ilkin sübutdur. 20% vaxt azalması əldə olunmasa, səbəb araşdırılmadan miqyas artırılmır. İştirakçı sayı, meyarlar və ölçmə üsulu nəticələr görünməzdən əvvəl dondurulur.


Meyarlar nəticələrə baxdıqdan sonra geriyə dönük dəyişdirilmir. Şagirdlərin platformada qalma müddəti, mesaj sayı, xal və reytinq uğur göstəricisi deyil.

## 5. Pilotun dayandırılması meyarları

- uşağın təhlükəsizliyi ilə bağlı ciddi hadisə;
- təşkilatlararası məlumat sızması və ya rol pozuntusu;
- müəllim nəzarəti olmadan AI cavabının qiymətləndirməyə təsiri;
- razılıq və ya hüquqi əsasın olmaması;
- kritik məlumat itkisi və ya bərpa edilə bilməyən texniki nasazlıq;
- təsdiqlənməmiş kurikulum materialının istifadə olunması.

## 6. Yekun hesabat

Yekun hesabatda:
- iştirakçı sayı və iştirak müddəti;
- əvvəl/sonra vaxt ölçmələri;
- tamamlanan workflow sayı;
- xəta və insidentlər;
- müəllim rəylərinin ümumiləşdirilməsi;
- şagird rəyi varsa yalnız anonim və könüllü ümumiləşdirmə;
- nə işləyib/nə işləməyib;
- davam, dəyişiklik və ya dayandırma tövsiyəsi.

Fərdi müəllim və şagirdlər müqayisəli reytinqə salınmır. Nəticələr kiçik nümunə ölçüsünün məhdudiyyəti ilə təqdim edilir.

## 7. Canlı pilotdan əvvəl insan təsdiqi

- məktəb rəhbərliyinin yazılı razılığı;
- hüquqi və məlumat emalı baxışı;
- valideyn/qanuni nümayəndə razılığı;
- iştirakçıya aydın məlumatlandırma;
- müəllim nəzarəti və insident əlaqələndiricisi;
- retention və silinmə qaydası;
- pilotun dayandırılması və bərpa proseduru.

Bu şərtlər olmadan yalnız sintetik texniki sınaq aparıla bilər.
