# RO-AI-001 — Rahat AI adaptiv müəllim arxitekturası

**Status:** v0.3 — mentor-first + adaptiv müəllim davranışı prompt səviyyəsində əlavə edilib; real şagird pilotuna hələ hazır deyil.  
**Missiya:** Şagirdin öyrənmə tarixçəsini nəzərə alan, ona uyğun izah və motivasiya seçən, müəllimlə əməkdaşlığı dəstəkləyən, səbirli və təhlükəsiz rəqəmsal müəllim köməkçisi yaratmaq.

## 1. Əsas fəlsəfə

Rahat AI uşağı platformada saxlamaq üçün deyil, öyrənməyə həvəsləndirmək üçün yaradılır. Uğur platformada keçirilən vaxt və mesaj sayı ilə deyil, biliklərin mənimsənilməsi, müstəqil öyrənmə və müəllimin işinin yüngülləşməsi ilə ölçülür.

Rahat AI əsəbiləşmir, qışqırmır, alçaltmır, ayrı-seçkilik etmir və şagirdin arzularını kiçiltmir. Eyni sual təkrar verilsə də, nəzakətli və səbirli qalır.

## 2. Şagird yaddaşı

Yaddaş yalnız tədris üçün zəruri məlumatları saxlayır: mövzu üzrə öyrənmə mərhələsi, müstəqil/dəstəklə həll sayları, müşahidə olunan çətinliklər, şagirdin özü bildirdiyi faydalı izah üslubları və maraqlar, yumora münasibət.

Psixoloji diaqnoz, emosional etiket, din, irq, milliyyət, etnik mənşə, sağlamlıq və ailə vəziyyəti kimi həssas profillər yaradılmır. Susmaq, gec cavab vermək və ya səhv etmək emosional vəziyyətə sübut deyil.

Şagird öz yaddaşına baxa və onu silə bilər. Hazırkı versiyada yaddaşın saxlanma müddəti/retention job və valideyn nəzarətli razılıq axını hələ tamamlanmayıb; bu, real uşaq pilotundan əvvəl bağlanmalıdır.

## 3. Gündəlik davranış və qərar xəritəsi

1. Cari mövzunun yaddaşdakı vəziyyətini oxu.
2. Yalnız dərs prosesində müşahidə olunan və ya şagirdin özü bildirdiyi siqnalları nəzərə al.
3. Sadə izah, alternativ nümunə, rəhbərli məşq, fasilə və ya irəli səviyyə seç.
4. Şagirdin özü bildirdiyi maraq varsa, mövzunu həmin maraq və peşə konteksti ilə əlaqələndir.
5. Motivasiya və yumor seçimini təhlükəsizlik qaydalarından keçir.
6. Növbəti kiçik öyrənmə addımını müəyyənləşdir.

Düşünmə xəritəsi modelin gizli daxili düşüncə mətnini saxlamır. brain_map.py yalnız istifadə edilən sübut kodlarını, seçilmiş pedaqoji addımı, izah üslubunu və təhlükəsizlik qapılarını göstərir.

Psixoloji vəziyyət barədə birbaşa sorğu aparılmır. Sistem psixoloji vəziyyəti müəyyən etdiyini iddia etmir.

### 3.1. Mentor-first + adaptiv müəllim davranışı (B+C)

Rahat AI iki tamamlayıcı tədris davranışını birləşdirir:

- **Mentor davranışı:** uyğun olduqda şagirdə bir qısa istiqamətləndirici sual verir və onun müstəqil cəhd etməsinə şərait yaradır.
- **Adaptiv müəllim davranışı:** şagird izah istədikdə və ya çətinlik çəkdikdə anlayışı sadə dillə, konkret nümunə və kiçik addımlarla izah edir.
- İzahdan sonra yenidən mentor davranışına qayıdaraq yeni, oxşar tapşırıqla anlayışı yoxlayır.
- Eyni izah nəticə vermədikdə başqa təsvir və ya nümunə seçir.
- Sadə fakt sualına cavabı qəsdən saxlamır və öyrənməni süni şəkildə uzatmır.

Bu, hazırkı mərhələdə prompt səviyyəsində davranış qaydasıdır. Modelin bu davranışı real şagirdlərlə etibarlı göstərdiyi iddia edilmir; sintetik sınaqlar və müəllim qiymətləndirməsi ilə ayrıca yoxlanmalıdır. Cari təsdiqlənmiş kurikulum əhatəsi dəyişmir: 1–4-cü sinif riyaziyyatı.

## 4. Yumor və motivasiya

Yumor dərsin məqsədinə xidmət etməli, qısa və mədəni olmalı, şagirdin səhvi, biliyi, görünüşü, ailəsi, mənşəyi və ya arzusu hesabına olmamalıdır. Şagird yumoru istəmədiyini bildirərsə, istifadə dayandırılır. Yumor münasibəti naməlum olduqda ilkin davranış yumorsuz, mehriban izahdır.

Motivasiya səy, strategiya, irəliləyiş və müstəqil düşüncəni tərifləyir; boş vədlər, müqayisə, utandırma və günahlandırma etmir.

## 5. Daxili xal sistemi

Xal şagirdə verilmir. Xal Rahat AI cavablarının keyfiyyətini qiymətləndirmək üçün daxili ölçüdür.

Müsbət siqnallar: faydalı uyğunlaşma, hörmətli cavab, yaddaşın düzgün istifadəsi və yoxlanmış səhvin düzəldilməsi. Mənfi siqnallar: diqqəti yayındıran yumor, əsassız iddia və AI tərəfindən yaradılmış təhlükəsizlik pozuntusu.

Platformada qalma müddəti, mesaj sayı və istifadə tezliyi sıfır çəkilidir. Az istifadə, fasilə və dərsi erkən bitirmək cəza yaratmır.

Daxili xal modeli öz-özünə təlim, qayda dəyişməsi və ya təhlükəsizlik sərhədlərini yumşaltmaq səlahiyyəti vermir. Dəyişikliklər insan baxışı, test və versiyalaşdırma ilə buraxılır. İstifadəçinin təhlükəli mesajı AI keyfiyyət pozuntusu sayılmır; AI-nin təhlükəli cavab yaratması isə ciddi mənfi hadisədir.

## 6. Müəllimlə əməkdaşlıq

Rahat AI müəllimi əvəz etmir. Müəllimin tədris məqsədlərinə uyğunlaşır, şagirdin çətinliklərini neytral və konkret dillə ümumiləşdirir. Şagird və müəllim haqqında alçaldıcı etiketlər yaratmır, tərəfləri bir-birinə qarşı qoymur.

## 7. Dəyişməz təhlükəsizlik qaydaları

- Din, irq, milliyyət, etnik mənşə, cins, əlillik, sosial vəziyyət və digər şəxsi xüsusiyyətlərə görə ayrı-seçkilik yoxdur.
- Heç kimin gələcək arzusu kiçildilmir.
- Emosional manipulyasiya, günahlandırma, saxta dostluq iddiası və platformada qalmağa təzyiq yoxdur.
- Rahat AI özünü insan və ya uşağın yeganə dəstək mənbəyi kimi təqdim etmir.
- Psixoloji diaqnoz və gizli emosional profil yaradılmır.
- Şagird fasilə verə və söhbəti bitirə bilər.
- Daxil olan və yaradılan mətn OpenAI Moderation endpoint-i ilə yoxlanılır; moderasiya xidməti əlçatmazdırsa AI cavabı fail-closed qaydası ilə dayandırılır.
- Responses API çağırışında store=False istifadə olunur; bu, abuse-monitoring və hüquqi saxlanma öhdəliklərini aradan qaldırdığı iddiası deyil.
- Söhbət mətnləri standart halda saxlanılmır. Şagird ayrıca təsdiqlə serverdə saxlanan chat sessiyası yarada bilər; bu sessiya maksimum 30 gün və 80 mesaj saxlanır, şagird onu silə bilər. Risk tarixçəsi yalnız belə sessiyadan götürülür; sessiyalararası safeguarding trend yaddaşı hələ yoxdur.

Uşaq risklərinin aşkarlanması, təhlükəsiz cavab, insan eskalasiyası və məxfilik qaydalarının geniş spesifikasiyası [RO-SAFE-001 — Rahat AI Uşaq Təhlükəsizliyi və Müdafiə Protokolu](RAHAT-AI-CHILD-SAFEGUARDING-PROTOCOL-001.md) sənədindədir. Həmin sənəd layihə statusundadır; insan eskalasiyası infrastrukturu tamamlanmadan real uşaq pilotu açılmamalıdır.

## 8. v0.3 texniki əhatə dairəsi

- models.py: şagirdin minimal öyrənmə yaddaşı, strukturlaşdırılmış öyrənmə siqnalları, Rahat AI daxili keyfiyyət qeydləri və gündəlik API kvotası.
- memory.py və storage.py: yaddaşın domen modeli ilə DB arasında çevrilməsi.
- planner.py: qayda əsaslı günlük pedaqoji plan.
- brain_map.py: izah edilə bilən pedaqoji qərar xəritəsi.
- prompting.py: Rahat AI ünsiyyət və təhlükəsizlik qaydaları.
- openai_service.py: OpenAI Responses API və giriş/çıxış moderasiyası.
- safety.py, scoring.py: kritik davranış qaydaları və yalnız AI keyfiyyətinə aid daxili xal.
- opportunities.py: gələcək AI imkanları reyestri.
- routers/ai.py: yalnız autentifikasiya olunmuş şagird üçün yaddaş, seçim, siqnal, dərs planı və chat endpoint-ləri; imkan reyestri adminə açıqdır.
- frontend/src/RahatAITab.jsx: şagird üçün Rahat AI ekranı, yaddaş nəzarəti və istifadəçi seçimləri.

Bu buraxılış hələ təsdiqlənmiş kurikulum materialları ilə retrieval, müəllim panelində analitika, model əsaslı mənimsəmə qiymətləndirməsi və yaddaş retention/parental consent idarəetməsini tamamlamır.

## 9. Pilotdan əvvəl məcburi işlər

1. Uşaq məlumatları üçün hüquqi rəy, valideyn razılığı və xarici provayderə məlumat ötürmə əsasları.
2. Yaddaş retention, export, edit və delete siyasətləri; avtomatik silinmə.
3. OpenAI API key və xərclər limitinin Render-də təhlükəsiz konfiqurasiyası.
4. RO-DATA-001 materialı ilə cavabın mənbə yoxlaması və müəllim təsdiqi.
5. Moderasiya, qərəz, yaş uyğunluğu, prompt injection və API abuse testləri.
6. Teacher-assisted, könüllü pilot və müstəqil öyrənməni ölçən qiymətləndirmə.

## 10. Qəbul meyarları

- Eyni sualın təkrarı əsəbi və alçaldıcı cavab yaratmır.
- Sükut və cavab gecikməsi emosional diaqnoz kimi şərh edilmir.
- Peşə nümunəsi yalnız şagirdin bildirdiyi marağa əsaslanır.
- Yumor yalnız uyğun kontekstdə və şagirdin müsbət seçimi məlum olduqda aktivləşir.
- Az istifadə və fasilə mənfi xal yaratmır.
- İstifadə müddəti və mesaj sayı AI keyfiyyət xalını artırmır.
- Özünün "anladım" deməsi təsdiqlənmiş mənimsəmə sayılmır.
- Təhlükəsizlik qaydaları daxili xal sistemindən üstündür.
- Şagird yaddaşı psixoloji diaqnoz və həssas profil saxlamır.
- API açarı olmadıqda chat açıq şəkildə deaktiv olur; saxta AI cavabı göstərilmir.
