# RO-CURRICULUM-CATALOG-001 — e-Dərslik kataloqu

- Versiya: 0.1.0
- Status: ilkin mənbə indeksidir; tam kataloq və təlim dataset-i deyil.
- Əhatə hədəfi: e-Dərslik portalında mövcud olan 1–11-ci sinif dərslikləri, dillər, fənlər, nəşrlər və hissələr.
- Mənbə: https://www.e-derslik.edu.az/portal/

## Məqsəd

Dərslik kartlarını və mündəricat strukturunu vahid, mənbəyə bağlı formatda saxlamaq. Bu kataloq RAG üçün metadata/indeks bazasıdır; özü model təlim datası və ya dərsliyin tam surəti deyil.

## Fayllar

- `inventory.az-ru.jsonl`: 1–11-ci siniflər üzrə AZE/RUS standart dərslik kartlarının inventarı.
- `catalog.az-ru.jsonl`: sinif, dərslik adı və mündəricatı birləşdirən 327 sətirlik əsas JSONL görünüşü.
- `catalog.az.jsonl`: ilkin, mənbədən çıxarılmış mündəricat nümunələri.
- `coverage.az.json`: yoxlanmış portal filtr əhatəsi və hələ yoxlanmalı kateqoriyalar.
- `schema/book_toc.schema.json`: hər kitab/mündəricat qeydi üçün JSON Schema.
- `tools/validate_curriculum_catalog.py`: JSONL strukturunu və əsas invariantları yoxlayan standart kitabxanalı validator.

## Qeyd formatı

Hər sətir bir kitab/nəşr/hissə variantıdır. Eyni sinif və fənn üzrə fərqli `book_id` dəyərləri ayrı qeydlər kimi saxlanılır. Mündəricatın yalnız görünən hissəsi əldə edilibsə, `completeness` `partial` olur. Heç bir boşluq ehtimalla doldurulmur.

## Hüquq və istifadə məhdudiyyəti

Portalın FAQ səhifəsi dərsliklərin portalda onlayn oxunmasını və fərdi kompüterə oflayn istifadə üçün endirilməsini izah edir. Bu məlumat dataset-in GitHub-da yenidən yayılması və ya model təlimində istifadə üçün açıq lisenziya təsdiqi deyil. Buna görə:
- bu başlanğıc kataloqda yalnız kitab identifikasiyası, qısa başlıq metadata-sı və mənbə linkləri saxlanılır;
- tam mətn, səhifə şəkilləri, audio/video və uzun dərs parçaları repoya köçürülmür;
- tam mündəricatların və mətnlərin kütləvi saxlanması/model təlimi üçün ayrıca hüquqi icazə yoxlanmalıdır;
- hüquqi status həll olunana qədər qeydlər `rights_status: review_required` olaraq qalır.

## Əhatə və keyfiyyət

Bu ilkin versiyada yalnız axtarış indeksində görünən və mənbə URL-i müəyyən edilən üç Riyaziyyat kitab variantı var. Bunlar bütün kataloqu təmsil etmir. Tamlıq iddiası edilmir. Növbəti mərhələdə portal filtrləri üzrə kitab reyestri genişləndirilməli, kitab kartlarının metadata-sı tutuşdurulmalı və mündəricatların tamlığı ayrıca yoxlanmalıdır.

## Mövcud RO-DATA-001 ilə sərhəd

Bu katalog RO-DATA-001 v1.0-ı dəyişmir. RO-DATA-001-in 1–4-cü sinif Azərbaycan dili riyaziyyat təlim nümunələri ayrıca, kilidli dataset olaraq qalır. Kataloqdan sonradan seçiləcək materiallar ayrıca hüquqi və pedaqoji yoxlamadan keçmədən model təliminə daxil edilməməlidir.

## İcra planı

Ümumi mərhələlər, hüquq qapısı, Qwen 2.7B hazırlığı və API-nin son mərhələyə saxlanması `docs/ai/RO-CURRICULUM-DATASET-PLAN-001.md` sənədində izlənir.
