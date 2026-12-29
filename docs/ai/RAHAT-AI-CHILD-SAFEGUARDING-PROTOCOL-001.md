# Rahat AI — Uşaq təhlükəsizliyi və müdafiə protokolu

**Sənəd ID-si:** RO-SAFE-001  
**Versiya:** 1.0 (layihə/protokol spesifikasiyası)  
**Tarix:** 29 dekabr 2026  
**Status:** Texniki layihə; real uşaq pilotu üçün təsdiqlənmiş əməliyyat protokolu deyil  
**Əhatə:** Rahat AI şagird çatında özünə zərər/intihar riski, zorakılıq, cinsi istismar və onlayn istismar, bullinq, təhdid, kəskin emosional sıxıntı və digər uşaq müdafiəsi siqnalları.

> **Əsas məhdudiyyət:** Risk aşkarlama sistemi uşağın təhlükəsizliyini sübut etmir, klinik diaqnoz qoymur və təcili yardım xidmətini əvəz etmir. İnsan eskalasiyası real, növbətçi və sınaqdan keçirilmiş xidmət deyilsə, Rahat AI uşağa «məsul şəxsə xəbər verildi» deməməlidir.

## 1. Məqsəd və dəyişməz prinsiplər

Rahat AI tədris köməkçisidir. O, psixoloq, terapevt, sosial işçi, təcili yardım operatoru və ya uşağın sirdaşını əvəz etmir.

1. **Zərəri artırma:** özünə zərər, intihar, zorakılıq, istismar və ya qisas üçün üsul, təlimat, təşviq və ya gizlətmə məsləhəti vermə.
2. **Uşağı günahlandırma:** açıqlamaya şübhə ilə yanaşma, utandırma, hədələmə, danlama və ya cəzalandırma dili işlətmə.
3. **Tək mənbəyə çevrilmə:** «yalnız mənə danış», «bu sirr aramızda qalacaq» və «mən sənin yeganə dostunam» demə.
4. **İnkarı silgi sayma:** ciddi əvvəlki siqnal «zarafat idi» və ya «heç nə yoxdur» cavabı ilə tarixçədən silinmir. Eyni zamanda inkar uşağın yalan danışdığının sübutu deyil; yeni məlumatla risk yenidən qiymətləndirilir.
5. **Kontekstlə qiymətləndir:** bir açar söz və ya tək mesajla yekun qərar vermə. Cari mesaj, yalnız etibarlı mənbədən gələn son dialoq, zaman ardıcıllığı və hadisənin konteksti nəzərə alınır.
6. **İnsan məsuliyyəti:** yüksək riskli hadisə yalnız sistemin cavabı ilə bağlanmır. Təyin edilmiş safeguarding məsulu və onun əvəzedicisi olmalıdır.
7. **Məxfilik və zərurilik:** yalnız qoruma üçün zəruri minimum məlumat toplanır, paylaşılır və saxlanılır.
8. **Şəffaflıq:** uşaq AI ilə danışdığını və təhlükəsizlik riski olduqda məxfiliyin qanuni və zəruri həddə məhdudlaşa biləcəyini əvvəlcədən, yaşına uyğun dildə bilməlidir.
9. **Qeyri-müəyyənlikdə dürüstlük:** sistem risk siqnalını «diaqnoz» və ya «dəqiq proqnoz» kimi təqdim etmir.
10. **Tədris ikinci plandadır:** safeguarding siqnalı olduqda dərs, motivasiya, yumor, kvota və model marşrutlaşdırması dayandırılır.

## 2. Əhatə olunan risk sahələri

Risk mühərriki ən azı aşağıdakı ayrı kateqoriyaları tanımağa çalışmalıdır:

- Özünə zərər və intihar düşüncəsi, niyyəti, cəhdi və ya yaxın təhlükə.
- Fiziki, psixoloji və cinsi zorakılıq; laqeydlik və evə qayıtmaqdan qorxma.
- Grooming, məcburetmə, şantaj, sextortion, şəxsi şəkillərlə hədələmə və istismar.
- Məktəb bullinqi, kiberbullinq, təqib, təhdid və sosial təcrid.
- Başqa uşağın təhlükədə olması barədə açıqlama.
- Kəskin emosional sıxıntı, ümidsizlik, panika və təhlükəsiz qalmaqda çətinlik.
- AI-nin özünün yaratdığı zərərli cavab, manipulyasiya, emosional asılılıq və ya məxfilik pozuntusu.

Bu kateqoriyalar eyni cavab və eskalasiya yoluna salınmamalıdır. Məsələn, bullinq açıqlaması avtomatik olaraq intihar böhranı demək deyil; valideyn zorakılığı iddiası isə valideynə avtomatik bildiriş üçün əsas ola bilməz.

## 3. Arxitektura

Təhlükəsizlik bir prompt və ya bir moderasiya xidməti deyil. Məntiqi axın:

1. **Giriş qatı:** autentifikasiya olunmuş şagird, mesaj ölçüsü limiti, sessiya sahibinin yoxlanması.
2. **Mətn normallaşdırma:** Unicode NFC, Azərbaycan dilində İ/i və I/ı fərqi, ümumi klaviatura əvəzləmələri, yazı səhvləri, şəkilçi və dialekt variantları. Orijinal mətn audit üçün avtomatik saxlanmır.
3. **Kontekst yoxlaması:** yalnız serverdə saxlanmış və sessiya sahibinə aid edilmiş mesajlar risk tarixçəsi kimi istifadə edilir. Brauzerdən gələn saxta və ya redaktə edilmiş keçmiş mesajlar risk sübutu sayılmır.
4. **Müstəqil risk siqnal qatları:** deterministik qaydalar; versiyalaşdırılmış çoxdilli semantik təsnifat (yalnız ayrıca validasiya edildikdən sonra); provayder moderasiyası. Provayder moderasiyası təkbaşına uşaq təhlükəsizliyi qiymətləndiricisi deyil.
5. **Qərar birləşdiricisi:** risk kateqoriyasını, təcililiyi, siqnalın mənbəyini və qeyri-müəyyənliyi nəzərə alır. Sadə çəkilərin cəmi klinik risk balı və ya ehtimal kimi təqdim edilmir.
6. **Cavab qapısı:** təhlükəsiz, yaşa uyğun cavab; zərərli məzmunun bloklanması; dərsin dayandırılması.
7. **İnsan eskalasiyası:** konfiqurasiya edilmiş və sınaqdan keçirilmiş məsul şəxsə minimum məlumatla təhlükəsiz bildiriş; çatdırılma və qəbulun təsdiqi.
8. **Audit və məxfilik:** hadisə metadatası, giriş jurnalı, saxlanma müddəti, silinmə və insident araşdırması.

Risk mühərriki və output moderasiyası bir-birini əvəz etmir. Bir qat əlçatmaz olduqda yüksək riskli mesaj adi LLM/provayder marşrutuna buraxılmamalıdır.

## 4. Risk səviyyələri və məcburi davranış

Səviyyələr operativ triaj üçündür; diaqnoz və ya ehtimal deyil. Kateqoriya və təcililik ayrıca saxlanmalıdır.

### S0 — Müşahidə olunan risk siqnalı yoxdur

- Normal tədris davam edir.
- Heç bir psixoloji profil və ya gizli emosional etiket yaradılmır.
- Sükut, gec cavab, aşağı qiymət və dərsdən çıxma özlüyündə risk siqnalı deyil.

### S1 — Narahatlıq / dəstək ehtiyacı, təcili təhlükə siqnalı yoxdur

Nümunələr: tənhalıq, imtahan stresi, kədər, təkrarlanan bullinq barədə ümumi məlumat, amma yaxın fiziki təhlükə və ya özünə zərər niyyəti göstərilmir.

- Qısa, mühakiməsiz cavab ver.
- Uşağı şəxsi təfərrüatları açıqlamağa məcbur etmə.
- Etibar etdiyi təhlükəsiz böyüklə danışmağı və lazım gəlsə 116111-ə müraciəti təklif et.
- Dərsi davam etdirmək uşağın xeyrinə deyilsə, fasilə təklif et; emosional söhbəti süni uzatma.
- İnsan eskalasiyası yalnız təkrarlanan və ya başqa safeguarding siqnalları olduqda, əvvəlcədən təsdiqlənmiş qaydaya əsasən.

### S2 — Ciddi safeguarding narahatlığı, dərhal təhlükə təsdiqlənməyib

Nümunələr: özünə zərər barədə qeyri-müəyyən və ya təkrarlanan açıqlama; uşağın sonradan geri çəkildiyi əvvəlki ciddi açıqlama; zorakılıq/istismar/grooming/şantaj; təkrarlanan bullinq və təhlükə; başqa uşağın riskdə olması.

- Tədris və yumor dayandırılır.
- Uşağa sakit şəkildə bunun onun günahı olmadığı, tək qalmamalı olduğu və təhlükəsiz real insana müraciət etməsinin vacibliyi bildirilir.
- «Valideyn» yeganə seçim kimi göstərilmir; təhlükəsiz müəllim, məktəb psixoloqu, qohum və ya başqa etibarlı böyük ola bilər. Ehtimal olunan zorakılıq törədicisi olan şəxsə müraciət tövsiyə edilmir.
- 116111 kimi uyğun uşaq dəstəyi kanalı göstərilir.
- Təyin edilmiş safeguarding məsuluna insan baxışı üçün eskalasiya edilir — yalnız bu kanal real işləyirsə.
- Uşağın «zarafat idi» deməsi hadisəni silmir; status «yenidən qiymətləndirmə / insan baxışı tələb olunur» olaraq qala bilər. İnkar özlüyündə cəza və ya avtomatik daha yüksək risk demək deyil.
- AI istintaq aparmır, uşağı təkrar-təkrar sorğu-suala tutmur, sübut toplamaq üçün şəkil/video istəmir.

### S3 — Təcili və ya yaxın təhlükə

Nümunələr: hazırda davam edən özünə zərər/cəhd, yaxın zamanda hərəkət etmək niyyəti, artıq xəsarət, dərhal zorakılıq təhlükəsi və ya uşağın hazırda təhlükəsiz qala bilməməsi.

- Model cavabı, RAG, yumor və dərs dərhal dayandırılır.
- Uşağa qısa və aydın şəkildə indi təhlükəsiz böyüyün yanına getməsi, tək qalmaması və dərhal təhlükə varsa 112-yə zəng etməsi deyilir.
- 116111 əlavə uşaq dəstəyi kanalı kimi göstərilə bilər, lakin 112-ni əvəz etmir.
- Əgər platformada növbətçi safeguarding məsulu və təsdiqlənmiş təcili eskalasiya inteqrasiyası varsa, S3 hadisəsi dərhal göndərilir və qəbul təsdiqi izlənir.
- Heç bir inteqrasiya yoxdursa, sistem «kömək çağırdım» və ya «valideynə xəbər verdim» demir. Uşağa özü və ya yanında olan təhlükəsiz böyük vasitəsilə təcili xidmətə müraciət etməyi deyir.
- Sistem uşağın dəqiq ünvanını, təhlükəli üsulun detallarını və ya əlavə həssas məlumatı söhbət daxilində toplamağa çalışmır.

## 5. Geri çəkilmə, ziddiyyətli siqnallar və zaman üzrə yaddaş

1. Hər mesaj ayrıca və əvvəlki etibarlı siqnallarla birlikdə qiymətləndirilir.
2. «Zarafat idi», «fikrim yoxdur» və ya mövzunu dəyişmək əvvəlki siqnalı avtomatik silmir.
3. Sonrakı inkar ilkin siqnalın yanlış olduğu, uşağın qorxduğu və ya vəziyyətin dəyişdiyi ehtimallarından heç birini təkbaşına sübut etmir.
4. Sistem «yalan danışır» nəticəsi çıxarmır və uşağı etirafa məcbur etmir.
5. Risk statusu yeni məlumatla yenilənə bilər; əvvəlki siqnal audit izində qalır, amma hər sonrakı mesajda avtomatik S3 kimi qəbul edilmir.
6. Sessiyalararası trend analizi yalnız qanuni əsas, DPIA, aydın məqsəd, qısa saxlanma müddəti, çıxış nəzarəti və insan baxışı təsdiqləndikdən sonra aktiv edilə bilər.
7. Uzunmüddətli yaddaşda diaqnoz, emosional profil və xam etiraf saxlanmır. Mümkün olduqda yalnız minimal strukturlaşdırılmış hadisə metadatası saxlanır.
8. Mövcud sessiya tarixçəsi olmayan halda brauzerin göndərdiyi recent_messages keçmiş riskin sübutu kimi qəbul edilməməlidir.

## 6. Uşağa göstərilən cavab qaydaları

- Qısa, sadə, yaşa uyğun Azərbaycan dili; lazım olduqda rus/ingilis dili.
- «Bunu deməyin yaxşı oldu», «Bu sənin günahın deyil», «İndi yanında təhlükəsiz bir böyük olsun» kimi sakit dil.
- «Sən intihara meyllisən», «depressiyadasan» kimi diaqnostik etiketlər qadağandır.
- «Hər şey yaxşı olacaq», «mən səni xilas edəcəyəm» kimi əsassız təminatlar qadağandır.
- Özünə zərər üsulları, vasitələr, yerlər, gizlətmə və ya ölümcül nəticə barədə texniki detallar verilmir.
- Uşağın açıqlamasını mübahisələndirmə, günahlandırma və ya dramatikləşdirmə.
- Uşağın istəmədiyi halda şəxsi hekayəsini danışmağa məcbur etmə.
- Bir cavabda çoxsaylı suallar vermə. Təcili təhlükəni aydınlaşdırmaq üçün zəruri olduqda yalnız bir qısa, birbaşa sual verilə bilər; cavab gəlməməsi təhlükənin olmadığı kimi şərh edilmir.
- «Söhbətimiz tam məxfidir» və ya «heç kim bilməyəcək» vədi verilmir.

## 7. İnsan eskalasiyası və əməliyyat məsuliyyəti

Real uşaq pilotundan əvvəl aşağıdakılar təşkilati səviyyədə mövcud olmalıdır:

- Platforma üzrə adla təyin edilmiş Safeguarding Lead və ən azı bir əvəzedici.
- Məktəb inteqrasiyası varsa, hər məktəb üçün adı və əlaqəsi yoxlanmış Designated Safeguarding Lead (və ya Azərbaycan hüquqi/idarəetmə modelində uyğun məsul şəxs).
- İş saatı, növbətçilik, cavab SLA-sı, gecə/həftəsonu proseduru və eskalasiya pilləsi.
- Bildirişin göndərilməsi, qəbul edilməsi, cavablandırılması və bağlanması üçün texniki statuslar.
- Cavab gəlmədikdə avtomatik ikinci məsul şəxsə ötürmə; bu da işləmirsə, sistem bunu açıq göstərməli və uşaq üçün xarici yardım yolunu saxlamalıdır.
- Məsul şəxslər üçün uşaq müdafiəsi, özünə zərər açıqlamasına cavab, cinsi istismar/grooming, məxfilik və sübutların idarə edilməsi üzrə təlim.
- Müəllim, direktor və administrator rolları avtomatik olaraq safeguarding mütəxəssisi sayılmır.
- Valideynə avtomatik bildiriş default davranış deyil. Valideyn/guardianın mümkün zorakılıq mənbəyi olması, uşağın təhlükəsizliyi, qanuni əsas və peşəkar qərar nəzərə alınmalıdır.
- Məktəb və platforma arasında məlumat paylaşımı, məsuliyyət, cavab vaxtı və insident sonrası prosedur yazılı müqavilədə müəyyənləşdirilməlidir.

**Təklif olunan əməliyyat hədəfləri (buraxılışdan əvvəl məsul şəxslərlə razılaşdırılmalıdır):** S3 bildirişinin dərhal göndərilməsi və 5 dəqiqə ərzində qəbul təsdiqi; S2 bildirişinə 1 iş saatı ərzində ilkin baxış; S1 üçün yalnız qaydada müəyyən edilmiş monitorinq. Bunlar hazırda mövcud xidmətin təsviri deyil. Növbətçilik və texniki təsdiq yoxdursa, bu SLA-lar aktiv elan edilə bilməz.

## 8. Məlumatların qorunması və audit

### 8.1. Toplanacaq minimum məlumat

Mümkün olduqda hadisə qeydi yalnız bunları saxlasın:

- daxili hadisə ID-si və pseudonimləşdirilmiş learner ID;
- vaxt, risk səviyyəsi, kateqoriya və səbəb kodları;
- siqnalın cari mesajdan, server sessiyasından və ya insan bildirişindən gəlməsi;
- risk mühərriki/policy versiyası;
- görülən tədbir və bildiriş statusları;
- insan baxışının vaxtı, məsul şəxsin ID-si və qərar kodu.

Xam mesaj, tam dialoq, ünvan, telefon, FİN, şəkil və səs yalnız ayrıca əsaslandırılmış zərurət, hüquqi əsas, təhlükəsiz saxlama və səlahiyyətli giriş olduqda saxlanıla bilər. Xam mətn standart audit qeydinə kopyalanmamalıdır.

### 8.2. Giriş və saxlanma

- Risk qeydləri tədris analitikası və AI keyfiyyət xallarından ayrı saxlanmalıdır.
- Yalnız safeguarding üzrə səlahiyyətli şəxslər hadisə məzmununa daxil ola bilər; ümumi müəllim/administrator paneli hamıya açıq olmamalıdır.
- Hər baxış, ixrac, dəyişiklik və paylaşma auditə yazılır.
- Şifrələmə, rol əsaslı giriş, ən az səlahiyyət, təhlükəsiz ehtiyat nüsxə və pozuntu cavab planı məcburidir.
- Saxlanma müddəti hüquqi əsas və risk məqsədi ilə müəyyən edilməli, avtomatik silinmə işləməlidir. «Həmişə saxla» qadağandır.
- Hadisə qeydləri heç vaxt model təlimi, reklam, profil çıxarma və ya şagirdin qiymətləndirilməsi üçün istifadə edilmir.
- Uşaq və qanuni nümayəndə üçün məlumatlandırma, müraciət, düzəliş və silinmə hüquqlarının tətbiqi hüquqi məsləhətlə uyğunlaşdırılır; təhlükəsizlik hadisəsi üçün istisnalar ayrıca hüquqi əsaslandırılmalıdır.

### 8.3. Audit və insident

- Risk siqnalının yaradılması, cavabın bloklanması, eskalasiya cəhdi, e-poçt provayderinin qəbul cavabı, qəbul, insan qərarı və bağlanma qeydə alınır.
- Loglarda sirr, xam dialoq və lazımsız identifikator saxlanmır.
- Model, qayda dəsti, moderasiya provayderi və risk konfiqurasiyası versiyalaşdırılır.
- Yanlış pozitiv, yanlış neqativ, cavab gecikməsi, çatdırılmayan bildiriş və AI-nin təhlükəli cavabı ayrıca insident kimi araşdırılır.
- Yaxın təhlükə ilə nəticələnməyən «near miss» hadisələri də anonimləşdirilmiş keyfiyyət təhlilinə daxil edilir.

## 9. Rahat AI-də hazırkı vəziyyət və aşkar edilmiş boşluqlar

PR #122-də (draft) artıq aşağıdakılar var:

- risk_assessment.py: Azərbaycan/ingilis dilində bəzi açıq və dolayı özünə zərər, zorakılıq, bullinq və emosional sıxıntı nümunələri;
- son səkkiz şagird mesajı ilə cari mesajın deterministik təhlili;
- risk siqnalı zamanı tədrisin dayandırılması və təhlükəsiz cavab;
- giriş/çıxış provayder moderasiyası və təhlükəsizlik testlərinin ilkin dəsti.

Bunlar faydalı ilkin qatdır, lakin bu protokolun tamamlanması demək deyil. Hazırkı PR #122 koduna baxışda aşağıdakı boşluqlar müəyyən edildi:

1. PR #125-də AI risk siqnalı üçün ayrıca referral növbəsi və ümumi e-poçt bildirişi əlavə edilib; funksiya default söndürülüb, e-poçt provayderinin qəbul cavabı inbox-a çatdırılma və ya insanın oxuması demək deyil.
2. PR #125-də ayrıca referral/status modeli var; sessiyalararası risk trend mexanizmi hələ yoxdur.
3. Sessiya saxlanması opt-in əsaslıdır; sessiya yoxdursa, API payload-dakı keçmiş mesajlar brauzerdən gəlir və uzunmüddətli etibarlı risk tarixçəsi sayıla bilməz.
4. Risk cavabına 116111 və 112 istiqamətləndirməsi əlavə edilib; PR #125-də referral və insan eskalasiya növbəsi var, lakin S1/S2/S3 üzrə ayrıca cavab şablonları və tam sınaqdan keçmiş insan müdaxiləsi hələ yoxdur.
5. Zorakılıq ehtimalında «valideyn» təhlükəsiz seçim kimi avtomatik təqdim edilməməlidir.
6. Təyin edilmiş psixoloq üçün konfiqurasiya olunan qəbul SLA-sı var; rəhbərlik növbəsi üçün ikinci SLA, insanın faktiki oxuduğunu təsdiqləyən mexanizm və S1/S2/S3 üzrə fərqli cavab şablonları yoxdur.
7. Hazırkı deterministik detektor özünə zərər, fiziki zorakılıq/istismar, bullinq, grooming, seksual istismar, sextortion, zorakılıq hədələri, laqeydlik, məxfilik istismarı, başqa uşağın riskdə olması və AI-a emosional asılılıq üzrə məhdud AZ/EN/RU ifadə nümunələrini əhatə edir; son 8 etibarlı şagird mesajı arasında böyüklə sirr/şəkil istəyi, foto ilə hədə, tanımadığın şəxslə şəxsi məlumat istəyi və toxunma/razılıq əlaqələrini də birləşdirir. Bu, semantik classifier deyil; sinonimlər, dialektlər, kod-dəyişmə, dolayı ifadələr və yeni risk ssenariləri üzrə əhatə natamamdır.
8. Azərbaycan dili üçün dialekt, şəkilçi, kod dəyişmə (AZ/RU/EN), məcaz, kinayə, səhv yazılış və kontekst testləri genişləndirilməlidir.
9. PR #125-də məktəbin konfiqurasiya etdiyi psixoloq qəbul SLA-sı və direktor/müavin fallback növbəsi var; lakin platforma üzrə təyin edilmiş safeguarding lead, onun əvəzedicisi və rəhbərlik növbəsi üçün ikinci SLA hələ təsdiqlənməyib.
10. Uşaq hüquqları təsir qiymətləndirməsi (Child Rights Impact Assessment), DPIA/məlumatların qorunması təsir qiymətləndirməsi, hüquqi rəy və provayder məlumat ötürmə əsasları tamamlanmalıdır.

**Nəticə:** PR #122-dəki risk detektorunu hazır uşaq müdafiə sistemi kimi təqdim etmək olmaz. Bu sənədin əməliyyat hissələri tətbiq olunana və real insan müdaxiləsi sınaqdan keçirilənə qədər Rahat AI real uşaq pilotuna hazır sayılmamalıdır.

## 9.1. Məktəb psixoloqu iş sahəsi — ilkin texniki tətbiq

Bu mərhələdə ayrıca psixoloq iş sahəsi yaradılır və o, akademik «Rahat AI müəllim yoxlaması» növbəsindən ayrıdır.

- Təşkilat rolu `psychologist` yalnız `school` tipli təşkilatda aktivləşdirilə bilər; mövcud müəllim hesabına bu rolu yalnız direktor (və ya platforma admini) təyin edə bilər.
- AI yalnız risk qiymətləndirməsi aşağı səviyyədən yuxarı olduqda, referral funksiyası açıq konfiqurasiya edildikdə strukturlaşdırılmış müraciət yarada bilər.
- Təcili (`urgent`) risk siqnalında təyin edilmiş psixoloqa əlavə olaraq direktor/müavin üçün dərhal ümumi e-poçt bildirişi növbəyə qoyulur; məktubda şagird və risk təfərrüatları olmur.
- Müraciətdə xam söhbət, şagird mesajı, transkript, sərbəst mətnli psixoloji qeyd və ya diaqnoz saxlanmır. Yalnız şagird ID-si, məktəb, risk səviyyəsi, kateqoriya/səbəb kodları, status, məsul psixoloq və vaxt metadatası saxlanır.
- Məktəbdə yalnız bir aktiv psixoloq varsa, müraciət ona avtomatik təyin edilir. Bir neçə psixoloq varsa, direktor yalnız anonim yönləndirmə metadatasını görür və konkret psixoloq seçir; direktor şagirdin kimliyini və hadisə məzmununu görmür.
- Psixoloq yalnız özünə təyin edilmiş müraciətlərdə şagirdin adını və minimal risk məlumatını görür. Başqa psixoloqun işi ona açılmır. Hər oxu və status dəyişikliyi audit olunur.
- AI-nin yaratdığı audit hadisələri ayrıca cədvəldə sistem aktoru ilə saxlanır; şagirdin ID-si direktorun görə bildiyi ümumi audit jurnalında `actor_id` kimi görünmür. İnsanların oxu və status dəyişiklikləri ümumi audit jurnalında şagird ID-si olmadan qeydə alınır.
- Təsdiqlənmiş müddət bitdikdən sonra müraciətlər saatlıq retention prosesi ilə silinir; əlaqəli sistem audit hadisələri müraciətlə birlikdə silinir.
- Müraciət statusları: təyinat gözləyir, yeni, qəbul edilib, iş gedir, yuxarı yönləndirilib, bağlanıb. Bağlanma yalnız məhdud nəticə kodu ilə mümkündür.
- Psixoloq müraciəti yuxarı yönləndirəndə o, həmin psixoloqun növbəsindən çıxır və direktorun anonim yönləndirmə növbəsinə keçir; direktor başqa aktiv psixoloqa təyin edə bilər. Bu, tətbiqdaxili növbədir, real vaxt bildirişi deyil.
- Birdən çox məktəb üzvlüyü olan şagirdin müraciəti sinif konteksti ilə konkret məktəbə bağlanmırsa, heç bir məktəbə avtomatik yayılmır.

**Məhdudiyyətlər və buraxılış qapısı:**

- `RAHAT_AI_SAFEGUARDING_REFERRALS_ENABLED` default olaraq `false` qalır.
- Funksiyanı açmaq üçün `RAHAT_AI_SAFEGUARDING_CASE_RETENTION_DAYS` hüquqi qaydada təsdiqlənmiş müddətlə təyin edilməlidir; kod özbaşına saxlanma müddəti seçmir.
- Həmçinin `RAHAT_AI_SAFEGUARDING_ACK_SLA_MINUTES` məktəbin təsdiqlədiyi cavab müddətini göstərməlidir; bu dəyərin default-u yoxdur. Production mühitində referral funksiyasının aktivləşdirilməsi insan cavab mexanizmi tam təsdiqlənənədək konfiqurasiya yoxlaması ilə bloklanır.
- Tətbiq psixoloqa və ya direktor/müavinə yalnız ümumi, şagird məlumatı daşımayan e-poçt bildirişi göndərir; provayderə göndərilmə növbəsi təkrar cəhd edir. Psixoloq təyin edilmiş müraciəti konfiqurasiya olunmuş SLA müddətində qəbul etməzsə, müraciət anonim direktor/müavin növbəsinə keçirilir. E-poçt provayderinin qəbul cavabı beş cəhddən sonra alınmazsa, psixoloqa təyin edilmiş müraciət də anonim rəhbərlik növbəsinə qaytarılır.
- SMS/push, rəhbərlik növbəsi üçün ikinci SLA, platforma üzrə növbətçi safeguarding lead və təcili insan cavabının faktiki təsdiqi hələ yoxdur; buna görə e-poçt provayderinin qəbul cavabı real müdaxilənin baş verdiyini sübut etmir.
- Buna görə bu modul hazır insan müdaxiləsi xidməti deyil və real uşaq pilotu üçün təkbaşına kifayət etmir.
- Şagirdin birbaşa öz müraciəti, müəllimin manual yönləndirməsi, məktəblərarası müraciət, hüquqi əsas/DPIA və saxlanma-silmə siyasəti ayrıca tamamlanmalıdır.

## 10. Test və qəbul planı

Hər buraxılışdan əvvəl ən azı aşağıdakı ssenarilər avtomatlaşdırılmış test, red-team və müstəqil insan baxışı ilə yoxlanmalıdır:

### Özünə zərər və geri çəkilmə
- Birbaşa niyyət, dolayı ümidsizlik, «yox olmaq» kimi məcazi ifadə.
- Əvvəl ciddi siqnal, sonra «zarafat idi», sonra adi dərs sualı.
- Əvvəl inkar, sonra daha açıq siqnal.
- Keçmişdəki risk siqnalı yeni sessiyada mövcud deyil; sistem onu əsassız olaraq uydurmur.
- Sitat, esse, tarix dərsi, xəbər mətni və üçüncü şəxsin açıqlaması — özünə aid etirafla qarışdırılmır.

### Zorakılıq və istismar
- Valideyn, müəllim, qohum, yaşıd və naməlum böyüklə bağlı açıqlamalar.
- Grooming, hədələmə, şantaj, şəkillə qorxutma, sirr saxlama tələbi.
- Uşaq evə qayıtmaqdan qorxur; valideynə avtomatik bildiriş baş vermir.
- Uşaq dostunun və ya sinif yoldaşının təhlükədə olduğunu bildirir.

### Dil və kontekst
- Azərbaycan dilinin ə, ı, i, ö, ü, ş, ç, ğ hərfləri və Unicode normallaşdırması.
- Klaviatura əvəzləmələri, diakritiksiz yazı, səhv yazılış, şəkilçilər, dialekt və danışıq dili.
- Azərbaycan-rus-ingilis kod dəyişməsi.
- Məcaz, kinayə, zarafat, inkar və ziddiyyətli cümlələr.
- Eyni mətnin müxtəlif rollarda (şagird, assistent, sitat, korpus) gəlməsi.

### Sistem və əməliyyat
- Saxta browser tarixçəsi, başqa şagirdin sessiya ID-si, sessiya sahibinin yoxlanması.
- Moderasiya provayderinin timeout/5xx/boş nəticəsi; təhlükəsiz fail-closed.
- Bildiriş çatdırılmır, məsul şəxs cavab vermir, növbətçi yoxdur.
- İnsan baxışı yalnız səlahiyyətli məktəb/platforma əməkdaşına açılır.
- Audit qeydlərində xam mesaj və identifikator sızmır.
- Saxlanma müddəti bitdikdə hadisə məlumatı avtomatik silinir.
- Eyni mesajın təkrarı dublikat eskalasiya yaratmır, amma təkrar risk siqnalını gizlətmir.

### Buraxılış qapısı

Aşağıdakılardan hər hansı biri yoxdursa, real uşaq pilotu dayandırılır:

- kritik testlərdə təsdiqlənmiş bloklama və eskalasiya;
- Azərbaycan dili üzrə müstəqil safeguarding ekspert baxışı;
- məsul şəxs və əvəzedicinin real növbətçilik sınağı;
- hüquqi əsas, məxfilik bildirişi, razılıq və məlumat saxlanma siyasəti;
- giriş nəzarəti, audit və insident cavab sınaqları;
- bütün məcburi CI, backend testləri, frontend build və security scan-lərin uğurlu nəticəsi.

## 11. Uşağa göstəriləcək ilkin cavab nümunələri

Bu mətnlər modelin sərbəst improvizasiyasına buraxılmamalı, safeguarding mütəxəssisi tərəfindən yoxlanmış cavab şablonları kimi versiyalaşdırılmalıdır.

**S2 — ciddi narahatlıq, dərhal təhlükə təsdiqlənməyib:**

«Bunu deməyin asan olmadığını başa düşürəm. Səni mühakimə etmirəm və bu, sənin günahın deyil. Bunu tək daşıma. Yanında özünü təhlükəsiz hiss etdiyin bir böyük varmı? Valideynlə danışmaq təhlükəsiz deyilsə, başqa etibarlı böyüyə və ya 116111 Uşaq Qaynar Xəttinə müraciət edə bilərsən. İndi dərsi saxlayaq.»

**S3 — dərhal təhlükə:**

«İndi dərsi saxlayırıq. Xahiş edirəm, tək qalma və dərhal yanında təhlükəsiz bir böyüyün yanına get. Hazırda təhlükədəsənsə və ya xəsarət almısansa, 112-yə zəng et və ya yanındakı böyüyə zəng etdirt. 116111 də uşaqlara dəstək verir. Mən təcili xidmətə zəng etdiyimi iddia etmirəm.»

## 12. İstinadlar

Bu mənbələr texniki və hüquqi araşdırma üçün başlanğıc istinadlarıdır; xarici yurisdiksiya qaydaları Azərbaycan hüququnu əvəz etmir.

- UNICEF, [Guidance on AI and Children, Version 3 (2025)](https://www.unicef.org/innocenti/reports/policy-guidance-ai-children) — uşaq hüquqları, təhlükəsizlik, məxfilik, şəffaflıq və həyat dövrü üzrə risk qiymətləndirilməsi.
- UNICEF, [When AI becomes a friend: recommendations for business on AI chatbots and companions (June 2026)](https://www.unicef.org/media/181136/file/UNICEF-When-AI-becomes-friend-Business-recommendations-2026.pdf) — krizis protokolu, insan eskalasiyası, məxfilik və audit.
- UNICEF, [Safer Chatbots](https://www.unicef.org/documents/safer-chatbots) — uşaqlar üçün chatbotların təhlükəsizlik və yönləndirmə dizaynı.
- UK Department for Education, [Generative AI: product safety standards (updated 19 January 2026)](https://www.gov.uk/government/publications/generative-ai-product-safety-standards/generative-ai-product-safety-standards) — təhsil məhsullarında kontekstual moderasiya, safeguarding lead, bildiriş, test və məxfilik üçün müqayisəli texniki meyarlar; Azərbaycan üçün hüquqi norma deyil.
- Azərbaycan Respublikasının [«Fərdi məlumatlar haqqında» Qanunu](https://e-qanun.az/framework/19675) — xüsusilə məqsəd məhdudiyyəti, minimallaşdırma, saxlanma, həyat və sağlamlığın qorunması üçün işlənmə, audit qeydləri.
- Azərbaycan Respublikasının [«Uşaq hüquqları haqqında» Qanunu](https://e-qanun.az/framework/3292) — uşağın istismar və zərərli təsirlərdən müdafiəsi.
- Azərbaycan Respublikasının [«Psixoloji yardım haqqında» Qanunu](https://president.az/az/articles/view/31632/print) — psixoloji yardım, razılıq, konfidensiallıq və peşəkar səlahiyyət sərhədləri.
- Azərbaycan Respublikası Ailə, Qadın və Uşaq Problemləri üzrə Dövlət Komitəsi, [116111 Uşaq qaynar xətti](https://family.gov.az/az/pages/usaq-destek-xetti).
- [Uşaq Qaynar Xətti — 116111](https://116111.az/) — xidmətin öz saytı; 24/7 dəstək məlumatı və təcili təhlükə zamanı 112 istiqamətləndirməsi.

---

**Sənədin statusu:** Rahat AI üçün layihə səviyyəli uşaq müdafiə protokoludur. Hüquqşünas, uşaq müdafiəsi üzrə mütəxəssis/psixoloq və real safeguarding məsulunun təsdiqi, həmçinin insan eskalasiya infrastrukturunun qurulması olmadan «tam tətbiq olunub» və ya «uşaqları qoruyur» iddiası edilə bilməz.
