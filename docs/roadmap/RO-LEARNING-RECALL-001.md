# RO-LEARNING-RECALL-001 — Aktiv xatırlama və aralıqlı təkrar

**Status:** server-sübutlu backend prototipi — UI və müəllim paneli hələ yoxdur  
**Mənbə ideyası:** istifadəçinin paylaşdığı yaddaş və öyrənmə videosu  
**Mərhələ:** Rahat Öyrən planının 1-ci mərhələsində mövcud qiymətləndirmə ilə uyğunluğun yoxlanması; tam inteqrasiya sonrakı mərhələdə

## Məqsəd

Şagirdin mətni yenidən oxuyanda tanımasını öyrənmə sübutu hesab etməmək. Şagird mövzunu materiala baxmadan xatırlamağa, izah etməyə və yeni tapşırıqda tətbiq etməyə dəvət olunmalıdır. Təkrar vaxtı əvvəlki xatırlama nəticəsinə uyğun tənzimlənə bilər.

## Bu prototipdə olan

- `RecallRating`: `again`, `hard`, `good`, `easy` qiymətləndirmələri.
- Əvvəlki intervala əsaslanan deterministik növbəti təkrar vaxtı.
- Uğursuz xatırlamada uğur ardıcıllığının sıfırlanması.
- Saat qurşağı olmayan tarixlərin və etibarsız interval/ardıcıllıq dəyərlərinin rəddi.
- Təkrar intervalının maksimum 3650 günlə məhdudlaşdırılması; uğur sayğacının 10000-də doyurulması.
- Provider-dən və AI modelindən asılı olmayan saf domen funksiyası.

## İlkin interval qaydası

| Nəticə | İlk interval | Sonrakı interval |
|---|---:|---:|
| Again | 1 gün | 1 gün; uğur ardıcıllığı sıfırlanır |
| Hard | 1 gün | əvvəlki interval × 1.2 |
| Good | 2 gün | əvvəlki interval × 2 |
| Easy | 4 gün | əvvəlki interval × 2.5 |

Bunlar elmi cəhətdən universal optimal intervallar deyil; sınaq üçün başlanğıc heuristikadır. Pilot nəticələrinə əsasən müəllim rəyi və real xatırlama göstəriciləri ilə kalibrasiya edilməlidir. 3650 günlük limit texniki qoruyucu həddir, pedaqoji tövsiyə deyil.

## Qəti məhdudiyyətlər

Bu dəyişiklik hələ tam təkrar modulu deyil:

1. Təkrar cəhdləri verilənlər bazasında saxlanmır.
2. Şagird üçün təkrar siyahısı və bildiriş/API endpoint-i yoxdur.
3. Aktiv xatırlama sualları avtomatik yaradılmır.
4. Cavabın düzgünlüyünü yoxlayan qiymətləndirmə axınına qoşulmayıb.
5. Şagirdin özünü `easy` seçməsi mənimsəmə sübutu sayılmır və yaddaşda `MASTERED` statusu yaratmır.
6. Müəllim paneli, valideyn nəzarəti, RBAC və məlumatın saxlanma müddəti inteqrasiya olunmayıb.

## Növbəti inteqrasiya mərhələsi

- Mövcud tapşırıq/təhvil və qiymətləndirmə axınını araşdırmaq.
- Hər təkrar cəhdini şagird, mövzu, mənbə tapşırıq və nəticə ilə server tərəfində əlaqələndirmək.
- Təşkilat/sinif scope-lu RBAC və audit tətbiq etmək.
- Şagirdin aktiv xatırlama cavabını yoxlamaq; yalnız müstəqil, təsdiqlənmiş nəticələri öyrənmə sübutu kimi istifadə etmək.
- Müəllimə təkrar vaxtını dəyişmək və səhv sualı düzəltmək imkanı vermək.
- Şagird məlumatı üçün retention, ixrac və silinmə qaydalarını mövcud məxfilik siyasəti ilə uyğunlaşdırmaq.

## Qəbul meyarları tam modul üçün

- Təkrar planı eyni girişlə həmişə eyni nəticəni verir.
- Vaxt hesablaması timezone-aware olur.
- Interval və ardıcıllıq dəyərləri müəyyən edilmiş sərhədlər daxilində qalır.
- Şagird yalnız öz təkrar qeydlərinə çıxış əldə edir; müəllim yalnız səlahiyyətli sinif/təşkilat məlumatını görür.
- Özünüqiymətləndirmə mənimsəmə statusunu təkbaşına dəyişmir.
- Testlər uğurlu, uğursuz, gecikmiş və təkrar cəhd ssenarilərini əhatə edir.
- Müəllim yoxlaması və pilot ölçmələri olmadan interval alqoritmi pedaqoji nəticə kimi təqdim edilmir.


## 2026-12-28 — backend inteqrasiyası

Yeni backend axını mövcud, server tərəfindən qiymətləndirilmiş cavab cəhdinə bağlanır:

- Şagird yalnız özünün həmin sual üzrə **son** cavab cəhdinə əsasən təkrar planı yarada bilər.
- Eyni cavab sübutu ikinci dəfə istifadə edilə bilməz.
- Səhv cavabda şagird özünü `easy` seçsə belə, sistem tətbiq edilən qiyməti `again` edir və intervalı 1 günə qaytarır.
- Düzgün cavabda şagirdin `again/hard/good/easy` özünüqiymətləndirməsi interval hesablamasına təsir edir, lakin ayrıca mənimsəmə/mastery statusu yaratmır.
- `manual_review` nəticəsi təkrar intervalını dəyişə bilməz.
- Şagird yalnız öz təkrar siyahısını görə və öz təkrar tarixçəsini silə bilər.
- Təkrar hadisələri xam cavab və chat mətni saxlamır; yalnız cavab cəhdi ID-si, server nəticəsi və interval metadatası saxlanılır.
- Təkrar qeydləri hazırda texniki ilkin parametr kimi 365 gün sonra avtomatik təmizlənir; istifadəçi öz qeydlərini daha tez silə bilər. Bu müddət hüquqi/məxfilik təsdiqi deyil və pilotdan əvvəl siyasət üzrə təsdiqlənməlidir.
- Yazma endpoint-i şagird başına 20 sorğu / 60 saniyə limitinə tabedir.

### API
- `POST /api/v1/students/me/recall/reviews`
- `POST /api/v1/students/me/recall/{review_id}/complete` — vaxtı çatmış sualı cavablandırır və növbəti təkrar hadisəsini yaradır.
- `GET /api/v1/students/me/recall`
- `GET /api/v1/classes/{class_id}/recall-analytics` — yalnız həmin sinfin müəllimi üçün son təkrar vəziyyəti və due/scheduled sayları.
- `DELETE /api/v1/students/me/recall`

### Hələ tamamlanmayan hissələr
- Təkrar vaxtı barədə avtomatik bildiriş və xatırlatma.
- Fərqli sual formaları (izah, sərbəst yazı, tətbiq) və müəllim yoxlamalı cavablar üçün recall sübut axını.
- Pilot nəticələri ilə interval heuristikasının kalibrasiyası.

Bu modul özünüqiymətləndirməni öyrənmə sübutu kimi təqdim etmir. Hazırda yalnız mövcud deterministik cavab yoxlayıcısının nəticəsi ilə əlaqələndirilmiş təkrar planı yaradır.


Müəllim analitikası yalnız səlahiyyətli sinifdəki aktiv şagirdlərin son, müddəti bitməmiş təkrar planını göstərir. Xam cavablar və cavab açarları müəllim analitika cavabına daxil edilmir.


## İstifadəçi interfeysi

- Şagird panelində **Təkrar məşqləri** bölməsi vaxtı çatmış sualları, sual tipinə uyğun cavab sahəsini, özünüqiymətləndirməni və növbəti təkrar tarixlərini göstərir.
- Müəllim panelində **Təkrar analitikası** bölməsi sinif seçimi, şagirdlər üzrə due/scheduled sayları və son təkrar suallarını göstərir.
- Bu interfeyslər mövcud API icazələrinə tabedir; UI özü əlavə səlahiyyət yaratmır.
