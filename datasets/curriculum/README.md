# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Dataset layları
- **Kataloq:** kitab ID-si, adı, sinfi, fənni, dil, mənbə URL-i və mündəricat başlıqları.
- **Təlim nümunələri:** Rahat Öyrən tərəfindən sıfırdan yazılmış sual, izah, cavab açarı, ipucları və mümkün səhv anlayışları.
- **Retrieval məzmunu:** bu ilkin versiyada dərsliklərin tam mətni, səhifə şəkilləri və kitabdakı çalışmalar daxil edilmir.

## Format
- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyekti olan JSONL.
- Hər kitabın portal ID-si və birbaşa mənbə URL-i saxlanılır.

## Cari əhatə
Hazırda dataset-də **44 portal kitab/variant qeydi** var. Riyaziyyat kitab qeydləri 1–11-ci sinifləri əhatə edir. Digər fənlərdən seçilmiş Azərbaycan dili, Azərbaycan tarixi, Ümumi tarix, Coğrafiya, Biologiya, Fizika, Ədəbiyyat, İnformatika və Kimya kitabları əlavə olunub. Bu hələ bütün fənlərin, rusdilli nəşrlərin və bütün alternativ kitabların tam inventarı deyil. Bəzi qeydlərin mündəricatı qismən görünür və statusu buna uyğun işarələnib.

Portalın ümumi filtrində 26 fənn etiketi görünür. Bu siyahı `catalog/subjects.json` faylındadır. Fənn etiketinin filtrdə olması həmin fənnin bütün siniflərdə kitabı olduğunu sübut etmir.

## Müəllif hüquqları
Portalda onlayn oxu və oflayn istifadə imkanının olması tam dərslik mətninin yenidən yayılması və ya model təliminə köçürülməsi üçün açıq lisenziya kimi qəbul edilmir.
- Dərslik mətni, şəkilləri və orijinal çalışmalar köçürülmür.
- Kataloqda mənbəyə istinad və mündəricat başlıqları saxlanılır.
- Təlim nümunələri orijinaldır və dərslikdən köçürülməyib.
- Geniş mətn çıxarışı və full-text təlimdən əvvəl hüquqi icazə yoxlanmalıdır.

## Kilidli dataset
`RO-DATA-001 v1.0` dəyişdirilmir. Bu ayrıca `RO-CURRICULUM-001 v0.1.0` datasetidir. Bütün təlim nümunələri müəllim təsdiqinə qədər `draft` statusundadır.

## Model qeydi
Layihə sahibi “Qwen 2.7B” model etiketini qeyd edib. Dəqiq rəsmi checkpoint identifikatoru və parametr sayı ayrıca təsdiqlənməlidir. Dataset modeldən asılı deyil; API konfiqurasiyası dəyişdirilməyib.

## Yoxlama
Repo kökündən:
```bash
python datasets/curriculum/v0.1/validate.py
```
Validator yalnız struktur, sintaksis, unikal identifikatorlar və mənbə əlaqələrini yoxlayır; müəllim təsdiqini əvəz etmir.
