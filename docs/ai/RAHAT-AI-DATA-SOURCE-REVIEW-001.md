# Rahat AI — Tədris məlumat mənbələrinin hüquq yoxlaması v1

**Tarix:** 2026-12-28  
**Əhatə:** İlk Azərbaycan dili tədris korpusu üçün mənbələrin kommersiya istifadəsinə uyğunluğunun ilkin yoxlanması.  
**Qərar növü:** İlkin texniki/hüquqi risk təsnifatı; hüquqi rəy deyil.

## Məqsəd və qəbul qaydası

Rahat AI-nin əsas təlim korpusuna yalnız aşağıdakı şərtləri sübut edilən material daxil edilə bilər:

1. Konkret materialın mənbəyi və hüquq sahibi müəyyən edilir.
2. Lisenziya və ya yazılı icazə kommersiya istifadəsinə, dəyişdirilməyə və model təliminə mane olmur.
3. Lisenziyanın şərtləri (müəllif göstərilməsi, eyni lisenziya ilə paylaşma, bildiriş və s.) yerinə yetirilə bilir.
4. Mənbə faylı, versiya, əldəetmə tarixi, URL, lisenziya sübutu və mümkün istisnalar qeyd olunur.
5. Tədris keyfiyyəti ayrıca insan yoxlamasından keçir.

Platformada pulsuz oxuna bilməsi, açıq yüklənməsi və ya dataset kartında ümumi lisenziya yazılması təkbaşına hər bir daxil edilmiş sualın hüquqlarını sübut etmir.

## Mənbə qərarları

| Mənbə | Aşkarlanmış məlumat | Hüquq riski | Hazırkı qərar |
|---|---|---|---|
| [allmalab/az-multiple-choice-questions](https://huggingface.co/datasets/allmalab/az-multiple-choice-questions) | Hugging Face kartında Apache-2.0 göstərilir; 22 fənn qeyd olunur. Fayllara giriş üçün Hugging Face şərtlərini qəbul etmək və hesab məlumatlarını paylaşmaq tələb edilir. | Tədqiqat məqaləsi CB-MCQ suallarının müxtəlif saytlardan toplandığını bildirir. Açıq məqalədə sual-sual ilkin sayt, hüquq sahibi və lisenziya sübutu göstərilmir. Dataset kartındakı Apache-2.0 bəyanatı üçüncü tərəf saytlarından götürülmüş bütün mətnlərin hüquqlarını avtomatik sübut etmir. | **HOLD — əsas korpusa daxil etmə.** Yaradıcıdan mənbə siyahısı, hüquq/razılıq sübutu və gated giriş şərtlərinin tam mətni alınana qədər yükləmə və təlim yoxdur. |
| [allmalab/DOLLMA](https://huggingface.co/datasets/allmalab/DOLLMA) | Dataset kartında CC-BY-NC-SA-4.0 göstərilir. Elmi məqalə Wikipedia, xəbərlər, bloglar, kitablar və qanunlar kimi müxtəlif mənbələri sadalayır. | NC şərti kommersiya istifadəsi ilə uyğun deyil. Qarışıq mənbələrin hüquqları da ayrıca araşdırılmalıdır. | **EXCLUDE — əsas kommersiya korpusundan çıxarılır.** |
| [allmalab/azwiki](https://huggingface.co/datasets/allmalab/azwiki) | Dataset kartında CC-BY-SA-3.0 göstərilir və gated girişlidir. | ShareAlike öhdəliyi və model çəkilərinə tətbiqi barədə hüquqi/komplayens qərarı yoxdur. | **HOLD — hüquqi qərar olmadan təlimə daxil edilmir.** |
| [Məktəblər.az — 5-ci sinif riyaziyyat dərsliyi, I hissə](https://mektebler.az/en/ai/kitabxana/tr-1638) | Kataloqda hüquq sahibi Azərbaycan Respublikası Elm və Təhsil Nazirliyi, lisenziya CC BY-NC-SA 4.0 göstərilir. | NC şərti kommersiya istifadəsinə uyğun deyil. | **EXCLUDE — əsas kommersiya korpusundan çıxarılır.** |
| [Məktəblər.az — 5-ci sinif riyaziyyat dərsliyi, II hissə](https://mektebler.az/en/ai/kitabxana/tr-1704) | Kataloqda hüquq sahibi Azərbaycan Respublikası Elm və Təhsil Nazirliyi, lisenziya CC BY-NC-SA 4.0 göstərilir. | NC şərti kommersiya istifadəsinə uyğun deyil. | **EXCLUDE — əsas kommersiya korpusundan çıxarılır.** |

## Az-MCQ üzrə ayrıca nəticə

Az-MCQ hazırda ən perspektivli namizəddir, amma **təsdiqlənmiş mənbə deyil**.

- Dataset kartı Apache-2.0 və kommersiya məqsədli istifadə niyyətini bəyan edir.
- Kart 22 fənn, mətn və şəkil formatlı suallar, həmçinin subject, main_category, sub_category metadatasını təsvir edir.
- Kart fayllara giriş üçün ayrıca razılaşma/gated addımı tələb edir.
- Məqalənin CB-MCQ bölməsi sualların müxtəlif veb-saytlardan toplandığını bildirir. Bu, hər sualın mənbə lisenziyasının ayrıca sübut edildiyini göstərmir.
- Məqalə həmçinin datasetin əsasən orta və yuxarı sinif mövzularından ibarət olduğunu, sürücülük və dövlət qulluğu imtahanı mövzularının da olduğunu bildirir. Buna görə yalnız tədris proqramına uyğun hissə seçilməlidir.

**Qərar:** datasetin öz Apache-2.0 bəyanatını qeydiyyata alırıq, lakin ilkin mənbə hüquqları aydınlaşana qədər sualları əsas təlim korpusuna ixrac etmirik. Gated şərtləri qəbul etmək hüquqi yoxlamanı əvəz etmir.

## Tələb olunan sübut paketi

Az-MCQ yaradıcılarından aşağıdakılar alınmalıdır:

- hər sual və ya sual qrupları üçün ilkin URL/mənbə;
- həmin ilkin mənbənin lisenziyası və ya hüquq sahibinin yazılı icazəsi;
- üçüncü tərəf materiallarının datasetə daxil edilməsinə dair hüquqi əsas;
- Apache-2.0 lisenziyasının hansı qatlara tətbiq olunduğunun izahı (toplama kodu, metadata, orijinal sual mətni, şəkillər);
- Hugging Face gated şərtlərinin tam mətni və istifadəçinin qəbul etməli olduğu öhdəliklər;
- şəkillər üçün ayrıca hüquq və istifadə şərtləri.

Sübutlar əldə edilərsə, ayrıca hüquq yoxlaması və fənn/sinif filtrasiyası aparılacaq. Sübutlar təqdim edilməzsə, dataset əsas korpusdan kənarda qalacaq.

## Növbəti icra addımı

1. Mənbə yaradıcılarına hüquq və ilkin mənbə siyahısı üçün sorğu göndərmək.
2. Paralel olaraq kommersiya istifadəsinə açıq lisenziyalı, Azərbaycan dilində tədris materialları axtarmaq.
3. Hüququ təsdiqlənmiş materialdan kiçik bir dərs bloku seçmək.
4. Həmin blok üçün insan tərəfindən yoxlanmış prompt/izah/cavab nümunələri hazırlamaq.
5. Korpus validatoru, audit manifesti və verified-only export vasitəsilə ilk real sınaq ixracını aparmaq.

Heç bir nümunə bu mərhələlər tamamlanmadan verified kimi işarələnməməlidir.

## İstinadlar

- Hugging Face dataset card: https://huggingface.co/datasets/allmalab/az-multiple-choice-questions
- Isbarov et al., *Open foundation models for Azerbaijani language*, CB-MCQ bölməsi: https://arxiv.org/html/2407.02337v2
- DOLLMA dataset card: https://huggingface.co/datasets/allmalab/DOLLMA
- aLLMA Lab azwiki dataset card: https://huggingface.co/datasets/allmalab/azwiki
- Məktəblər.az, 5-ci sinif Riyaziyyat I hissə: https://mektebler.az/en/ai/kitabxana/tr-1638
- Məktəblər.az, 5-ci sinif Riyaziyyat II hissə: https://mektebler.az/en/ai/kitabxana/tr-1704
