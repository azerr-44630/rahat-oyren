# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalının kitab kataloquna istinad edən kurikulum inventarını və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Dataset formatı
- **Kataloq/kitab inventarı:** JSONL — hər kitab bir JSON sətri.
- **Təlim nümunələri:** JSONL — modeldən asılı olmayan `messages` formatı.
- **Manifest və sxem:** JSON.
- Mənbə izlənməsi üçün portal kitab ID-si, detail URL, reader URL və TOC statusu saxlanılır.

## Kataloq əhatəsi
- **327** standart elektron dərslik kartı 1–11-ci siniflər üzrə sinif filtrlərindən inventarlaşdırılıb.
- **314** standart kitabın `Mövzular` panelindən bölmə və dərs başlıqları çıxarılıb.
- **12** standart kitabın oxuyucusu 0 səhifə göstərib; mündəricat görünmür.
- **1** standart kitabın oxuyucusuna çıxış alınmayıb; kitab kartı inventarda saxlanılır.
- İstifadəçinin verdiyi `enriched=1` filtri ayrıca yoxlanıb: **1 zəngin dərslik** (Riyaziyyat - 8, ID 393) tapılıb və ayrıca `enriched_textbooks` kolleksiya üzvlüyü kimi saxlanılır. Bu kitab eyni portal ID-si ilə standart sinif filtrində də göründüyündən inventarda iki kolleksiya üzvlüyü var, amma iki ayrı kitab kimi sayılmır.
- 11-ci sinif siyahısında görünən peşə təhsili resursları ümumtəhsil dərsliklərinin 327-lik sayına daxil edilməyib.

Əsas kataloq faylı: `catalog/book_inventory.jsonl`.
Əvvəlki TOC seed faylı: `catalog/books.jsonl` — ilkin seçilmiş və alternativ nəşrlər üzrə daha əvvəl toplanmış rekordlar. Bu fayl master portal-card inventory ilə eyni şey deyil.

## Təlim nümunələri
`training/learning_examples.jsonl` faylında 18 sıfırdan yaradılmış nümunə var. Bunların hamısı `draft` statusundadır və müəllim təsdiqi olmadan real model təlimi üçün qəbul edilməməlidir.

## Hüquqi sərhəd
Portalın onlayn/offlayn oxu imkanı tam dərslik mətninin GitHub-a köçürülməsi və ya model təliminə verilməsi icazəsi kimi qəbul edilmir.
- Dərsliklərin tam mətni və şəkilləri köçürülmür.
- Kitabdakı orijinal çalışmalar dataset-ə köçürülmür.
- Kataloqda mənbə bağlantısı və mündəricat metadata-sı saxlanılır.
- Təlim üçün yazılmış suallar orijinaldır; dərslikdən köçürülməyib.
- Tam mətn/RAG materialı və model təlimi üçün müəllif hüquqları/lisenziya ayrıca yoxlanmalıdır.

## Model və API
Layihə sahibi “Qwen 2.7B” etiketini seçib. Dəqiq rəsmi checkpoint adı və parametr ölçüsü hələ təsdiqlənməyib; model seçimi sonrakı mərhələdə yoxlanacaq. API inteqrasiyası, API açarı və deployment parametrləri bu PR-də dəyişdirilməyib.

## Yoxlama
```bash
python datasets/curriculum/v0.1/validate.py
```
Validator sintaksisi, unikal ID-ləri, mənbə URL-lərini, TOC statuslarını, manifest saylarını və təlim nümunələrinin draft gate-lərini yoxlayır.
