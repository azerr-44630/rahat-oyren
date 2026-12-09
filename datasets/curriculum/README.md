# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Dataset layları
- **Kataloq:** kitab ID-si, adı, sinfi, fənni, dil, mənbə URL-i və mündəricat başlıqları.
- **Təlim nümunələri:** Rahat Öyrən tərəfindən sıfırdan yazılmış sual, izah, cavab açarı, ipucları və mümkün səhv anlayışları.
- **Retrieval məzmunu:** bu ilkin versiyada dərsliklərin tam mətni, səhifə şəkilləri və kitabdakı çalışmalar daxil edilmir.

## Format qərarı
- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyektindən ibarət JSONL; `messages` sahəsi gələcək model chat formatına çevrilə bilər.
- Mənbə izlənməsi: hər kitab üçün portal ID-si və birbaşa URL.

## Cari əhatə
Bu, **qismən ilkin seed**-dir: 31 portal kitab/variant qeydi var. 1–11-ci siniflərin Riyaziyyat fənni əhatə olunur; əlavə olaraq seçilmiş Azərbaycan dili, Azərbaycan tarixi, Ümumi tarix, Coğrafiya, Biologiya, Fizika və Ədəbiyyat kitabları əlavə edilib. Bütün fənlər, AZE/RUS variantları və bütün nəşrlər hələ tam inventarlaşdırılmayıb.

Portalın qlobal fənn filtri 26 etiket göstərir. Bu siyahı `v0.1/catalog/subjects.json` faylındadır. Filtrdə fənnin olması həmin fənnin hər sinifdə mövcud olduğunu sübut etmir.

## Müəllif hüquqları və məxfilik
Portalın FAQ-sı dərslikləri onlayn oxuma və oflayn istifadə üçün endirmə imkanından bəhs edir; bu, tam dərslik mətnini GitHub-da yenidən yaymaq və ya model təliminə ötürmək üçün lisenziya kimi qəbul edilmir.

- Dərslik mətni, şəkilləri və orijinal çalışmalar köçürülmür.
- Kataloqda mənbəyə istinad və məhdud mündəricat başlıqları saxlanılır.
- Təlim nümunələri orijinaldır; dərslikdən köçürülməyib.
- Daha geniş mətn çıxarışı və full-text təlimdən əvvəl hüquqi istifadə icazəsi yoxlanmalıdır.

## Kilidli datasetlə əlaqə
`RO-DATA-001 v1.0` dəyişdirilmir. Bu qovluq ayrıca `RO-CURRICULUM-001 v0.1.0` təşəbbüsüdür. Buradakı nümunələr müəllim tərəfindən yoxlanana qədər **draft** statusundadır.

## Model qeydi
Layihə sahibi "Qwen 2.7B" model etiketini seçib. Bu adın dəqiq rəsmi checkpoint identifikatoru və parametr ölçüsü hələ yoxlanmayıb. Dataset modeldən asılı olmayan formatda saxlanır; model/API konfiqurasiyası dəyişdirilməyib.

## Yoxlama
Repo kökündən:
```bash
python datasets/curriculum/v0.1/validate.py
```
Validator sintaksis, unikal ID-lər, mənbə əlaqələri və əsas struktur sahələrini yoxlayır. Pedaqoji doğruluq və müəllim təsdiqini əvəz etmir.
