# Rahat Öyrən curriculum dataset

Bu qovluq e-Dərslik portalına istinad edən kurikulum kataloqunu və Rahat Öyrən üçün orijinal təlim nümunələrini saxlayır.

## Format
- Kataloq və manifest: JSON / JSONL.
- Təlim nümunələri: hər sətirdə bir JSON obyekti olan JSONL.
- Hər kitab üçün portal ID-si, sinif, fənn, dil, görünən mündəricat başlıqları, mənbə URL-i və tamlıq statusu saxlanılır.

## Cari əhatə

Portalın sinif filtrlərindən standart elektron dərslik kolleksiyası üzrə **327 kitab kartı** inventarlaşdırılıb. 1–11-ci siniflər daxildir; 11-ci sinif siyahısındakı ayrıca peşə təhsili materialları ümumtəhsil kataloqundan ayrılıb. Hər kart üçün unikal portal ID-si, kitab adı, sinif, təxmin edilən fənn/dil, kart səhifəsi və oxuyucu URL-i saxlanılır.

Bu inventar kitabların hamısının mündəricatının çıxarıldığı anlamına gəlmir. `catalog/books.jsonl` mündəricatı oxuna bilən kitablardakı TOC məlumatlarını saxlayır; `catalog/book_inventory.jsonl` isə kataloq kartlarının tam siyahısını saxlayır. Sonrakı iş hər inventar kitabının oxuyucusundan mündəricatı çıxarmaq və statusu yeniləməkdir.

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
