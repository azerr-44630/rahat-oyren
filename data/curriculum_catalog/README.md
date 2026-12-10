# RO-CURRICULUM-CATALOG-001 — e-Dərslik kataloqu

- Versiya: 0.1.3
- Status: ilkin mənbə indeksidir; tam mündəricat kataloqu və təlim dataset-i deyil.
- Əhatə hədəfi: e-Dərslik portalında mövcud olan 1–11-ci sinif dərslikləri, dillər, fənlər, nəşrlər və hissələr.
- Mənbə: https://www.e-derslik.edu.az/portal/

## Məqsəd

Dərslik kartlarını və mənbədən yoxlanmış mündəricat strukturunu vahid formatda saxlamaq. Bu kataloq RAG üçün metadata/indeks bazasının ilkin qatıdır; özü model təlim datası və ya dərsliklərin tam surəti deyil.

## Fayllar

- `inventory.az-ru.jsonl`: 1–11-ci siniflər üzrə AZE/RUS standart dərslik kartlarının inventarı.
- `catalog.az-ru.jsonl`: inventardakı 327 kartı mündəricat məlumatı ilə birləşdirən əsas JSONL görünüşü.
- `catalog.az.jsonl`: ayrıca mənbə URL-i olan 22 mündəricat nümunəsi.
- `coverage.az.json`: yoxlanmış portal filtr əhatəsi, saylar və hələ yoxlanmalı kateqoriyalar.
- `schema/book_toc.schema.json` və `schema/inventory_record.schema.json`: mündəricat və inventar qeydlərinin JSON Schema-ları.
- `tools/validate_curriculum_catalog.py` və `tools/validate_curriculum_inventory.py`: JSONL strukturunu və əsas invariantları yoxlayan validatorlar.
- `tools/build_curriculum_catalog.py`: inventar və mündəricat mənbələrindən birləşdirilmiş 327 sətirlik görünüşü yaradır və ya `--check` ilə uyğunluğu yoxlayır.

## Cari əhatə — 2026-12-10

### Standart dərslik inventarı

- Cəmi: **327 kitab kartı**.
- Azərbaycan bölməsi (AZE): **195**.
- Rus bölməsi (RUS): **132**.
- Siniflər: **1–11**.
- Əhatə dairəsi: `book_type_id=1` (Dərslik), AZE/RUS, sinif 1–11; fənn filtri boş saxlanılıb.
- Bu saylar portalın göstərilən filtr kombinasiyalarında oxunmuş kartların sayıdır; portalın bütün kateqoriyalarının yekunu kimi təqdim edilmir.

### Mündəricat

- Mənbə qeydləri: **25**.
- Bölmə başlıqları: **93**.
- Mövzu başlıqları: **626**.
- Cari 327 kartdan mündəricat nümunələri ilə eyni portal kitab ID-si olanlar: **15**.
- Birləşdirilmiş görünüşdə statuslar: **15 `extracted_partial`**, **312 `not_yet_extracted`**.
- Mündəricat qeydlərinin bir qismi inventardakı hazırkı kitab ID-ləri ilə uyğun gəlməyən köhnə/nəşr variantlarıdır; onlar ayrıca saxlanılır və səssizcə cari nəşrə bağlanmır.
- Hazırda heç bir qeyd `extracted_complete` kimi təqdim edilmir.

## Qeyd formatı

Hər inventar sətri bir kitab/nəşr/hissə kartıdır. Eyni sinif və fənn üzrə fərqli `book_id` dəyərləri ayrı qeydlər kimi saxlanılır. Mündəricatın yalnız görünən hissəsi əldə edilibsə, `completeness` `partial` və birləşdirilmiş qeyddə `toc_status` `extracted_partial` olur. Mündəricat əldə edilməyibsə, `not_yet_extracted` saxlanılır. Heç bir boşluq ehtimalla doldurulmur.

## Hüquq və istifadə məhdudiyyəti

Portalın FAQ səhifəsi dərsliklərin portalda onlayn oxunmasını və fərdi kompüterə oflayn istifadə üçün endirilməsini izah edir. Bu məlumat GitHub-da yenidən yayım və ya model təlimi üçün açıq lisenziya təsdiqi deyil. Buna görə:

- inventarda kitab identifikasiyası, qısa başlıq metadata-sı və mənbə linkləri saxlanılır;
- mündəricat faylında hazırda məhdud sayda qısa bölmə və mövzu başlıqları var; bu, tam dərslik mətni deyil;
- tam mətn, səhifə şəkilləri, audio/video və uzun dərs parçaları repoya köçürülmür;
- mündəricatların geniş miqyasda saxlanması və hər hansı məzmunun model təlimində istifadəsi üçün ayrıca hüquqi əsas/icazə yoxlanmalıdır;
- hüquqi status həll olunana qədər qeydlər `rights_status: review_required` olaraq qalır.

## İlkin hüquqi yoxlama — yekun hüquqi rəy deyil

- [e-Dərslik portalının FAQ səhifəsi](https://www.e-derslik.edu.az/site/faq.php) onlayn oxu və fərdi kompüterdə oflayn istifadə qaydasını izah edir; bu, GitHub-da kütləvi yenidən yayım və ya model təlimi üçün açıq lisenziya vermir.
- [Azərbaycan Respublikasının “Müəlliflik hüququ və əlaqəli hüquqlar haqqında” Qanunu](https://e-qanun.az/framework/4167) üzrə ilkin baxışda 17-ci maddə şəxsi məqsədlə istifadəyə dair məhdud istisnaları, 19-cu maddə isə müəllif və mənbə göstərilməklə müəyyən tədris/elmi məqsədlər üçün qısa parçalardan istifadə hallarını nəzərdə tutur.
- Bu müddəalar bütün dərsliklərin, böyük həcmli mündəricat bazasının və ya model təlim korpusunun avtomatik surətlənməsi/yayılması üçün ümumi icazə kimi qəbul edilmir.
- Buna görə əlavə kütləvi TOC və dərslik mətni köçürülməsi hüquq sahibinin yazılı icazəsi və ya ayrıca hüquqi qiymətləndirmə olmadan davam etdirilmir. Hazırkı qeydlər `review_required` statusunda qalır.

## Əhatə və keyfiyyət

327 kart yalnız göstərilən standart dərslik filtri üçün ilkin inventardır. Metodik və sinifdənxaric oxu filtrləri açıq sorğuda nəticə qaytarmayıb; peşə təhsili kateqoriyasında 47 ayrıca başlıq müşahidə olunub və onlar ümumi 1–11 sinif inventarına qatılmayıb. Zəngin/Digər filtrləri ayrıca yoxlanıb; onların nəticələri `coverage.az.json` faylında qeyd olunur.

Bu rəqəmlər tam mündəricat əhatəsi demək deyil. 327 kartın 312-də mündəricat hələ çıxarılmayıb. Kitab kartı–oxuyucu əlaqəsi bu mərhələdə 413, 539, 276 və 283 ID-li nümunələrdə yoxlanıb; bütün 327 kart üçün fərdi yoxlama hələ tamamlanmayıb. Nəşr uyğunluğu və mündəricatın tamlığı hər kitab üçün ayrıca yoxlanmalıdır.

## Mövcud RO-DATA-001 ilə sərhəd

Bu katalog RO-DATA-001 v1.0-ı dəyişmir. RO-DATA-001-in 1–4-cü sinif Azərbaycan dili riyaziyyat təlim nümunələri ayrıca, kilidli dataset olaraq qalır. Kataloqdan sonradan seçiləcək materiallar ayrıca hüquqi və pedaqoji yoxlamadan keçmədən model təliminə daxil edilməməlidir.

## İcra planı

Ümumi mərhələlər, hüquq qapısı, Qwen 2.7B hazırlığı və API-nin son mərhələyə saxlanması `docs/ai/RO-CURRICULUM-DATASET-PLAN-001.md` sənədində izlənir.
