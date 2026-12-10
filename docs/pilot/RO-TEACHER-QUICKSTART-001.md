# RO-TEACHER-QUICKSTART-001 — Müəllim üçün sınaq təlimatı

**Versiya:** 0.1  
**Status:** Sintetik/staging sınağı üçün; real şagird pilotundan əvvəl məktəb və hüquqi qapılar keçilməlidir

## 1. Hesabın alınması

1. Məktəb direktoru və ya platform admini müəllimin e-poçtunu və adını daxil edərək dəvət göndərir.
2. Müəllim dəvət məktubundakı keçidi açır.
3. Müəllim şəxsi şifrəsini təyin edir və hesabı aktivləşdirir.
4. Müəllim e-poçt və şifrə ilə daxil olur.

Müəllim hesabı açıq şagird qeydiyyatı ilə yaradılmır. Dəvət keçidi vaxtlı və birdəfəlikdir.

## 2. Sinif və üzvlər

- Təşkilat rəhbərliyi müəllimi müvafiq təşkilata əlavə edir.
- Müəllim öz səlahiyyətində olan sinfi yaradır və sinif məlumatlarını yoxlayır.
- Şagird hesabları yalnız məktəb/təşkilatın təsdiqlədiyi qaydada sinfə əlavə edilir.
- Pilot üçün real şagird məlumatı istifadə etməzdən əvvəl yazılı məktəb və valideyn razılığı olmalıdır.
- Join code və dəvət keçidləri açıq sosial şəbəkədə paylaşılmamalıdır.

## 3. Tapşırıq dövrəsi

1. Sinif seçilir.
2. Tapşırıq başlığı və aydın təlimat yazılır.
3. Maksimum bal və son tarix müəyyən edilir.
4. Tapşırıq yoxlanıldıqdan sonra dərc edilir.
5. Şagird öz hesabından cavabını göndərir.
6. Müəllim təhvil statusunu, cavabı və tarixləri yoxlayır.
7. Müəllim bal və rəy daxil edir.

Müəllim qiymətləndirmənin son qərar sahibidir. AI cavabı avtomatik qiymət və ya intizam qərarı kimi istifadə edilməməlidir.

## 4. CSV gradebook ixracı

- İxrac yalnız sinif müəlliminə və öz sinfi üzrə açıqdır.
- Yalnız dərc edilmiş tapşırıqlar daxil edilir.
- CSV-də tapşırıq, şagird adı, təhvil statusu, bal, maksimum bal, müəllim rəyi və tarixlər olur.
- Şagirdin xam cavab mətni, e-poçtu və hesab ID-si ixrac edilmir.
- İxrac audit olunur və browser/proxy cache üçün no-store qaydası tətbiq edilir.
- CSV faylı şəxsi təhsil məlumatıdır; onu yalnız təsdiqlənmiş məktəb kanalı ilə saxlayın və paylaşın.

## 5. Rahat AI barədə

- Şagird məktəb üzvlüyünü gözləyərkən də AI yaddaşı və gündəlik tədris planının provider-siz hissələrinə çıxış əldə edə bilər.
- Canlı AI chat serverdə mövcud OpenAI API konfiqurasiyasından asılıdır; bu təlimat API inteqrasiyasını dəyişmir və canlı chat-in aktiv olduğunu vəd etmir.
- Real uşaq pilotunda AI yalnız ayrıca hüquqi, kurikulum, təhlükəsizlik və müəllim nəzarəti təsdiqindən sonra istifadə oluna bilər.

## 6. Sınaq zamanı qeydlər

Müəllim aşağıdakıları qeyd etməlidir:
- tapşırıq hazırlama vaxtı;
- təhvil və qiymətləndirmə vaxtı;
- anlaşılmaz UI və ya xəta;
- hansı addımda təkrar əməliyyat lazım oldu;
- iş yükündə hiss olunan dəyişiklik.

Şagirdləri müqayisə etməyin, reytinq yaratmayın və şəxsi məlumatı şəxsi mesajla layihə komandasına göndərməyin.
