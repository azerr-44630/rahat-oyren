# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Format
- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyekti olan JSONL.
- Hər kitab üçün portal ID-si, sinif, fənn, dil, görünən mündəricat başlıqları, mənbə URL-i və tamlıq statusu saxlanılır.

## Cari əhatə
Hazırda dataset-də **54 portal kitab/variant qeydi** var. Riyaziyyat 1–11-ci siniflər üzrə daxil edilib. Əlavə seçilmiş dərsliklər Azərbaycan dili, Azərbaycan tarixi, Ümumi tarix, Coğrafiya, Biologiya, Fizika, Ədəbiyyat, İnformatika, Kimya və Alman dili fənlərini əhatə edir. Bu hələ bütün 1–11 sinif dərsliklərinin yekun kataloqu deyil. Bir neçə qeyd yalnız qismən görünən mündəricata əsaslanır və statusu belə işarələnib.

Portalın ümumi filtrində 26 fənn etiketi görünür. Bu siyahı `catalog/subjects.json` faylındadır. Fənn filtrinin mövcudluğu həmin fənnin hər sinifdə kitabı olduğunu sübut etmir.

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
Validator sintaksis, unikal ID-lər, mənbə əlaqələri və əsas struktur sahələrini yoxlayır; müəllim təsdiqini əvəz etmir.
