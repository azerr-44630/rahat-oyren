# RO-CURRICULUM-DATASET-PLAN-001

- Versiya: 0.1
- Tarix: 2026-12-10
- Status: icra olunur
- Rəhbər qərarı: əvvəlcə dataset və keyfiyyət infrastrukturu; API məsələsi ən sonda.
- Hədəf model ailəsi: istifadəçi tərəfindən seçilmiş Qwen 2.7B; dəqiq checkpoint və uyğunluq ayrıca təsdiqlənəcək.

## Məqsəd

e-Dərslik portalında 1–11-ci siniflər üçün mövcud dərsliklərin mənbəyə bağlı inventarını yaratmaq, mündəricatları hüquqi cəhətdən icazəli həcmdə strukturlaşdırmaq və Rahat Öyrən üçün gələcək RAG/təlim materialı hazırlığına zəmin qurmaq.

## İş ardıcıllığı və qərar qapıları

1. **Repo və mövcud qərarların qorunması** — RO-DATA-001 v1.0 dəyişdirilmir; bu iş ayrıca RO-CURRICULUM-CATALOG xəttidir. Tamamlandı.
2. **Portalın filtr xəritəsi** — sinif 1–11, AZE/RUS, dərslik növləri, zəngin/digər filtrlər və fənlər qeydə alınır. Standart dərslik filtrləri təsdiqləndi; digər növlər və zəngin filtrlər açıqdır.
3. **Standart dərslik inventarı** — book_type_id=1, AZE/RUS, sinif 1–11, fənn filtri boş saxlanılmaqla portal kitab kartları toplanır. Hazırkı nəticə: 327 kart (195 AZE, 132 RUS).
4. **Kart/oxuyucu əlaqəsinin yoxlanması** — kitab kartından oxuyucu URL-si müəyyənləşdirilir; nümunə kitablar üzrə əlaqə təsdiqlənib. Hər kart üçün fərdi yoxlama davam etməlidir.
5. **Mündəricat çıxarılması** — kitab, nəşr və hissə ayrı qeyd olunur; natamam məlumat `partial`, açılmayan məlumat `reader_unavailable` kimi saxlanılır. Hazırda 25 TOC qeydi var (93 bölmə, 626 mövzu başlığı); onlardan 15-i hazırkı inventar ID-ləri ilə uyğun gəlir.
6. **Hüquq qapısı** — portalda oxuma/yükləmə imkanı GitHub-da yenidən yayım və model təlimi icazəsi demək deyil. Tam mündəricatların və dərslik mətnlərinin saxlanması/model təlimi üçün hüquqi əsas təsdiqlənmədən geniş mətn korpusu yayımlanmır.
7. **Dataset bölünməsi** — katalog metadata/TOC JSONL və sonradan müəllim tərəfindən yoxlanmış təlim nümunələri ayrıca saxlanılır. Kataloq qeydləri öz-özlüyündə Qwen təlim nümunəsi deyil.
8. **Keyfiyyət yoxlaması** — schema, unikal ID, grade, language, source URL, kitab ID-si, təkrar və completeness statusları CI-da yoxlanılır. Hazırda inventar və TOC JSONL validatorları CI-da uğurla keçir.
9. **Mövzu üzrə təlim materialı** — hüquqi icazə və mənbə yoxlamasından sonra hər mövzu üçün izah, nümunə, asan/orta/çətin çalışma, transfer və səhv-anlama tapşırıqları ayrıca hazırlanır.
10. **Qwen hazırlığı** — dataset hazır olduqdan sonra dəqiq Qwen 2.7B checkpoint, tokenizer, lisenziya, VRAM/RAM, quantization və təlim mühiti yoxlanılır; train/validation/test bölünməsi və müəllim təsdiqi aparılır.
11. **API mərhələsi** — yalnız dataset, keyfiyyət, model uyğunluğu və təhlükəsizlik hazır olduqdan sonra API/servis inteqrasiyası müzakirə edilir.

## Cari ölçülər

- Standart Dərslik kartları: 327.
- AZE: 195.
- RUS: 132.
- Əhatə olunan siniflər: 1–11.
- Mündəricat nümunə qeydləri: 25.
- Mündəricat qeydləri ilə eyni portal ID-si olan inventar kartları: 15.
- Birləşdirilmiş kataloqda mündəricat gözləyən inventar kartları: 312.\n- Reader URL nümunə yoxlaması: book_id 413, 539, 276, 283. Bütün 327 kart yoxlanmayıb.\n- Hüquq statusu: review_required.
- API inteqrasiyası: başlanmayıb.

## Qadağalar və keyfiyyət qaydaları

- Portalda görünməyən kitab, mövzu və ya nəşr uydurulmur.
- Eyni fənn/sinif üzrə fərqli ID və hissələr birləşdirilmir.
- Natamam mündəricat tam kimi işarələnmir.
- Uşaq şəxsi məlumatı dataset-ə daxil edilmir.
- RO-DATA-001 v1.0 səssizcə dəyişdirilmir.
- Mündəricat kataloqu model təlim dataset-i kimi təqdim edilmir.
- API inteqrasiyası bu mərhələdə edilmir.

## Növbəti addımlar

1. Portalın Metodik, Sinifdənxaric oxu və Peşə təhsili üzrə dərslik növlərini, həmçinin Zəngin/Digər filtrlərini ayrıca inventarlaşdırmaq.
2. 327 standart dərslik kartının hər birini reader URL-si ilə tutuşdurmaq.
3. Mündəricatları hüquqi çərçivədə toplamaq və bütün 327 qeydin TOC statusunu yeniləmək.
4. 1–11 siniflər üzrə fənn/nəşr/hissə boşluqlarını bağlamaq.
5. Müəllim yoxlaması və dataset split planını hazırlamaq.
6. Qwen 2.7B checkpoint və mühit uyğunluğunu API-dən əvvəl yoxlamaq.


## İcra jurnalı — 2026-12-10

- GitHub Actions CI run #132 (commit `b91859d`) və #133 (commit `83fa758`): hər ikisində bütün dörd job uğurlu oldu — backend Python 3.11/3.12/3.13 və frontend Node 22.
- Kataloq README-si 0.1.3-yə yeniləndi; inventar və mündəricat rəqəmləri faktiki JSONL fayllarından hesablandı.
- Reader əlaqəsi nümunə olaraq book_id 413, 539, 276 və 283 üçün yoxlanıb. Bu, 327 kartın hamısının fərdi yoxlanması demək deyil.
- Üç yeni mənbə mündəricatı əlavə edildi: book_id 539 (6-cı sinif, RUS, Biologiya), 276 (11-ci sinif, AZE, Biologiya), 283 (11-ci sinif, RUS, Fizika).
- Yeni yekun saylar: 25 TOC mənbə qeydi, 93 bölmə, 626 mövzu başlığı; 15 inventar ID-si ilə uyğunlaşır; 312 inventar kartında mündəricat hələ yoxdur.
- Bütün yeni qeydlər `partial` və `rights_status: review_required` saxlanılıb. Heç biri model təliminə təsdiqlənməyib.
- CI run #133 (commit `83fa758`) sonrakı yoxlamada bütün dörd job üzrə uğurla tamamlandı. Lakin sonrakı TOC və hüquq-sənədləşmə commit-ləri üçün yeni GitHub Actions run/status görünmür; cari HEAD üzrə CI uğuru iddia edilmir. Cari dataset üçün ayrıca struktur və joined-output yoxlaması uğurlu oldu.

- İlkin hüquqi yoxlama: portal FAQ yalnız portalda oxu/oflayn fərdi istifadəni izah edir; müəlliflik hüququ qanununun 17 və 19-cu maddələri məhdud istisnalardır, kütləvi repozitoriya və model təlimi üçün ümumi icazə deyil. Hüquqi icazə təsdiqlənməyənədək yeni kütləvi TOC/mətn köçürülməsi dayandırılır; metadata və orijinal müəllim-yazılı nümunələr üzrə iş davam edə bilər.
