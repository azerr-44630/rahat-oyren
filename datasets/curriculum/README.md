# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Dataset layları

- **Kataloq:** kitab ID-si, adı, sinfi, fənni, dil, mənbə URL-i və mündəricatın yalnız bölmə səviyyəsində başlıqları.
- **Təlim nümunələri:** Rahat Öyrən tərəfindən sıfırdan yazılmış sual, izah, cavab açarı, ipucları və mümkün səhv anlayışları.
- **Retrieval məzmunu:** bu ilkin versiyada dərsliklərin tam mətni, səhifə şəkilləri və kitabdakı çalışmalar daxil edilmir.

## Format qərarı

- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyektindən ibarət JSONL; `messages` sahəsi gələcəkdə müxtəlif chat fine-tuning formatlarına çevrilə bilər.
- Mənbə və izlənmə: hər kitab üçün portal ID-si və birbaşa URL.

Bu format modeli provayderdən və API-dən asılı etmir. Qwen modelinin dəqiq adı, versiyası və təlim mühiti təsdiqlənəndən sonra ayrıca ixrac adapteri yazılacaq.

## Cari əhatə

Bu, **qismən ilkin seed**-dir. 1–4-cü sinif Riyaziyyat üzrə 10 portal kitab variantı qeyd edilib; 6 orijinal nümunə əlavə olunub. 5–11-ci siniflər və digər fənlər hələ inventarlaşdırılmayıb. Eyni sinif/fənn üzrə bir neçə kitab ID-si ayrı saxlanır; nəşr identikliyi fərz edilmir.

Portalın fənn filtri 26 etiket göstərir. Bu siyahı `v0.1/catalog/subjects.json` faylındadır. Filtrdə fənnin olması həmin fənnin hər sinifdə mövcudluğuna dəlalət etmir.

## Müəllif hüquqları və məxfilik

Portalın FAQ-sı dərslikləri onlayn və oflayn oxuma imkanından bəhs edir; bu, tam dərslik mətnini GitHub-da yenidən yaymaq və ya model təliminə ötürmək üçün lisenziya kimi qəbul edilmir.

Bu səbəbdən:
- Dərslik mətni, şəkilləri və orijinal çalışmalar köçürülmür.
- Kataloqda mənbəyə istinad və məhdud bölmə başlıqları saxlanılır.
- Təlim nümunələri orijinaldır; kitabdan köçürülməyib.
- Daha geniş mətn çıxarışı və ya full-text təlimdən əvvəl hüquqi istifadə icazəsi yoxlanmalıdır.

## Kilidli datasetlə əlaqə

`RO-DATA-001 v1.0` dəyişdirilmir. Bu qovluq ayrıca `RO-CURRICULUM-001 v0.1.0` təşəbbüsüdür. Buradakı nümunələr müəllim tərəfindən yoxlanana qədər **draft** statusundadır və təsdiqlənmiş təlim nümunəsi sayılmır.

## Yoxlama

Repo kökündən:

```bash
python datasets/curriculum/v0.1/validate.py
```

Validator JSON/JSONL sintaksisini, unikal ID-ləri, mənbə əlaqələrini və əsas struktur sahələrini yoxlayır. O, pedaqoji doğruluğu müəllim yoxlamasını əvəz etmir.
