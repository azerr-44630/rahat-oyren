# RO-INCIDENT-RESPONSE-001 — Pilot insidentlərinə cavab

**Versiya:** 0.1  
**Status:** Pilot öncəsi əməliyyat proseduru; məsul şəxslər və əlaqə məlumatları doldurulmalıdır

## 1. Məqsəd

Şagirdin təhlükəsizliyinə, məlumat məxfiliyinə, hesab səlahiyyətlərinə və tədris prosesinə təsir edən hadisələrdə sürətli, ölçülü və sənədləşdirilmiş cavab vermək. Bu prosedur texniki təhlükəsizlik mexanizmlərini əvəz etmir.

## 2. Hadisə səviyyələri

- **P0 — Kritik:** uşağın təhlükəsizliyinə real risk; icazəsiz hesab girişi; təşkilatlararası məlumat sızması; geniş miqyaslı şəxsi məlumat ifşası; təhlükəli AI davranışının təkrarlanması.
- **P1 — Yüksək:** səhv rol icazəsi; bir neçə istifadəçiyə təsir edən xidmət dayanması; yanlış qiymət və ya cavabın müəllim yoxlaması olmadan istifadə olunması; təhlükəsizlik filtrinin təkrarlanan uğursuzluğu.
- **P2 — Orta:** tək istifadəçi üçün funksional xəta; gecikmə; mobil interfeys və ya əlçatanlıq problemi.
- **P3 — Aşağı:** kosmetik qüsur və istifadəçi rahatlığı təklifi.

## 3. İlk cavab

1. Hadisəni qəbul edən şəxs vaxtı, təsirlənən sistem hissəsini və qısa faktiki təsviri qeyd edir.
2. Uşağa zərər riski və ya məlumat sızması şübhəsi varsa, hadisə dərhal P0/P1 kimi eskalasiya edilir.
3. Təsir dairəsi müəyyənləşdirilənədək əlaqəli funksiyanın istifadəsi dayandırılır.
4. Mövcud texniki kill switch yoxdursa, hosting administratoru xidmət/feature-i dayandırır; bu əməliyyat yalnız səlahiyyətli insan tərəfindən aparılır.
5. Şübhəli tokenlər və sessiyalar ləğv edilir; sirlər komprometasiya olunubsa, səlahiyyətli operator rotasiya edir.
6. Sübut üçün yalnız zəruri texniki metadata qorunur; şagird cavabları və şəxsi məzmun əlavə surət kimi yayılmır.
7. Məktəb rəhbərliyi, layihə sahibi və lazım olduqda hüquq/məxfilik məsul şəxsi məlumatlandırılır.

## 4. AI cavabı ilə bağlı hadisə

- Müəllim AI cavabını qiymət, intizam tədbiri və ya uşağın psixoloji vəziyyəti barədə qərar üçün təkbaşına istifadə etmir.
- Təhlükəli və ya yanlış cavab müəllim tərəfindən işarələnir, mümkün olduqda sintetik reproduksiya hazırlanır.
- Söhbət mətninin tətbiq bazasında saxlanmaması prinsipini pozmadan araşdırma aparılır; reproduksiya üçün real şagird mətni paylaşılmır.
- Eyni risk təkrarlanarsa, AI funksiyası pilotda dayandırılır və müəllim nəzarəti olmadan yenidən aktivləşdirilmir.
- OpenAI API inteqrasiyası bu prosedur çərçivəsində özbaşına dəyişdirilmir; provayder səviyyəli məsələ ayrıca eskalasiya edilir.

## 5. Məlumat sızması və giriş pozuntusu

- Təsirlənən təşkilat, istifadəçi rolları, endpoint və məlumat sahələri müəyyən edilir.
- Cross-tenant giriş şübhəsi varsa, bütün əlaqəli istifadəçilər üçün müvafiq girişlər bloklanır.
- Audit jurnalı və server logları qorunur, lakin şifrələr/tokenlər və artıq şəxsi məlumat toplanmır.
- Hadisənin bildiriş vaxtı və ünvanatları hüquqi məsləhətçi ilə müəyyən edilir; qanunvericilikdəki müddətlər barədə bu sənəd fərziyyə irəli sürmür.
- Səbəb aradan qaldırıldıqdan sonra testlər və müstəqil yoxlama olmadan pilot bərpa edilmir.

## 6. Bərpa və bağlanma

Hadisə yalnız:
- kök səbəb müəyyən edildikdə;
- təsir dairəsi və zərər qiymətləndirildikdə;
- düzəliş və rollback planı yoxlandıqda;
- müvafiq testlər uğurla keçdikdə;
- məsul şəxs bərpanı təsdiqlədikdə;
- məktəb və ailələrə bildiriş tələb olunursa, uyğun bildiriş verildikdə bağlanmış sayılır.

## 7. Hadisə qeydiyyatı şablonu

- Hadisə ID-si:
- Aşkarlanma vaxtı:
- Səviyyə:
- Təsirlənən xidmət/funksiya:
- Təsir dairəsi:
- Şagird təhlükəsizliyi riski:
- Məlumat kateqoriyası:
- İlkin məhdudlaşdırma:
- Kök səbəb:
- Düzəliş:
- Test sübutu:
- Bildiriş qərarı və təsdiq:
- Bərpa təsdiqi:
- Sonrakı profilaktik tədbir:

## 8. Pilotdan əvvəl doldurulmalı

- Layihə sahibi / qərar verən:
- Texniki insident məsulu:
- Məktəb əlaqələndiricisi:
- Uşaq təhlükəsizliyi / safeguarding əlaqələndiricisi:
- Məxfilik/hüquq əlaqələndiricisi:
- Hosting administratoru:
- İş saatları xaricində eskalasiya yolu:

Bu əlaqə məlumatları və real dayandırma səlahiyyəti təsdiqlənmədən uşaqlarla canlı pilot başlamamalıdır.
