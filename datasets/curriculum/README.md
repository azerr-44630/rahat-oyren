# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Dataset layları
- **Kataloq:** kitab ID-si, adı, sinfi, fənni, dil, mənbə URL-i və mündəricatın bölmə səviyyəsində başlıqları.
- **Təlim nümunələri:** Rahat Öyrən tərəfindən sıfırdan yazılmış sual, izah, cavab açarı, ipucları və mümkün səhv anlayışları.
- **Retrieval məzmunu:** ilkin versiyada dərsliklərin tam mətni, səhifə şəkilləri və kitabdakı çalışmalar daxil edilmir.

## Format qərarı
- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyektindən ibarət JSONL; `messages` sahəsi sonradan seçilmiş modelin chat formatına çevrilə bilər.
- Mənbə və izlənmə: hər kitab üçün portal ID-si və birbaşa URL.

Format modeldən və API provayderindən asılı deyil. Qwen modelinin dəqiq ID-si, quantization və təlim mühiti təsdiqlənəndən sonra ayrıca ixrac adapteri hazırlanacaq. Hazırda model/API konfiqurasiyası dəyişdirilməyib.

## Cari əhatə
Bu, **qismən ilkin seed**-dir: 1–11-ci sinif Riyaziyyat üzrə 20 portal kitab/variant qeydi və 13 orijinal Azərbaycan dilli təlim nümunəsi var. Bu, 1–11-ci siniflərin bütün fənn dərsliklərinin tam kataloqu deyil. Digər fənlər, rusdilli kitablar və siniflər üzrə alternativ nəşrlər araşdırılmalıdır.

Portalın qlobal fənn filtri 26 etiket göstərir. Bu siyahı `v0.1/catalog/subjects.json` faylındadır. Filtrdə fənnin olması həmin fənnin hər sinifdə kitabı olduğunu sübut etmir.

## Müəllif hüquqları və məxfilik
Portalın FAQ-sı dərslikləri onlayn oxuma və oflayn istifadə üçün endirmə imkanından bəhs edir; bu, tam dərslik mətnini GitHub-da yenidən yaymaq və ya model təliminə ötürmək üçün lisenziya kimi qəbul edilmir.

- Dərslik mətni, şəkilləri və orijinal çalışmalar köçürülmür.
- Kataloqda mənbəyə istinad və məhdud bölmə başlıqları saxlanılır.
- Təlim nümunələri orijinaldır; kitabdan köçürülməyib.
- Daha geniş mətn çıxarışı və ya full-text təlimdən əvvəl hüquqi istifadə icazəsi yoxlanmalıdır.

## Kilidli datasetlə əlaqə
`RO-DATA-001 v1.0` dəyişdirilmir. Bu qovluq ayrıca `RO-CURRICULUM-001 v0.1.0` təşəbbüsüdür. Buradakı nümunələr müəllim tərəfindən yoxlanana qədər **draft** statusundadır.

## Yoxlama
Repo kökündən:
```bash
python datasets/curriculum/v0.1/validate.py
```
Validator JSON/JSONL sintaksisini, unikal ID-ləri, mənbə əlaqələrini və əsas struktur sahələrini yoxlayır. O, pedaqoji doğruluğu müəllim yoxlamasını əvəz etmir.
