# RO-OPPORTUNITY-REGISTER-001
## Rahat Öyrən — məhsul və pedaqoji imkanlar reyestri

- Versiya: 0.1
- Tarix: 2026-12-09
- Status: daxili ilkin reyestr; məhsul qərarı və icra öhdəliyi deyil
- Əhatə: şagirdin öyrənməsi və Rahat AI ilə sağlam qarşılıqlı əlaqə, müəllim iş axını, direktorun məktəb idarəçiliyi, təhlükəsizlik və etibarlılıq
- Mənbə əsası: hazırkı GitHub main kodunun oxunuşu, RO-AI-001 v0.2 istiqaməti və Rahat Öyrən üçün əvvəl təsdiqlənmiş məhsul prinsipləri
- Məhdudiyyət: bu sənəd xarici bazar araşdırması və real istifadəçi müsahibələrinin nəticəsi deyil. İstifadəçi tezliyi və təsir ölçüləri pilotla yoxlanmalıdır.

### Mövcud baza və əsas boşluq

Hazırkı kodda şagirdə yönəlmiş Rahat AI, öyrənmə yaddaşı, qayda əsaslı gündəlik plan, pedaqoji qərar xəritəsi, şagirdin bildirdiyi maraq/yumor seçimi, giriş/çıxış mətn moderasiyası və daxili AI keyfiyyət balı mövcuddur. Məktəb iş axınında təşkilatlar, üzvlüklər, siniflər, tapşırıqlar, təhvil işləri, müəllim qiymətləndirməsi, sənədlər, görüşlər və audit qeydləri üçün əsas backend mövcuddur.

Əsas boşluq: bu modullar hələ vahid, ölçülə bilən və müəllim tərəfindən idarə olunan pedaqoji dövrə çevrilməyib. Rahat AI-nin real model xidməti, kurikulumla uyğunluğu, şagird nəticələrinə təsiri və direktor üçün faydalı idarəetmə göstəriciləri ayrıca təsdiqlənməlidir.

### P0 — əvvəlcə etibarlılıq, təhlükəsizlik və pedaqoji doğruluq

1. **AI provayderinin işləkliyinin təsdiqi** — Rahat AI chat endpoint-i real modelə bağlanmalı; açar, model adı, limit və xəta halları təhlükəsiz yoxlanmalıdır. İstifadəçi faydası: cavab verə bilməyən “AI müəllim” təəssüratı yaranmır.
2. **Model konfiqurasiyasının buraxılış yoxlaması** — model ID-si, API uyğunluğu, timeout, retry və token limitləri deployment gate-də yoxlanmalıdır.
3. **Şagird üçün aydın xidmət statusu** — AI əlçatan olmayanda “hazırda aktiv deyil” səbəbi və alternativ addım göstərilməlidir; sonsuz gözləmə olmamalıdır.
4. **Mənimsəmə sübutunun etibarlılığı** — şagirdin “başa düşdüm” deməsi mastery sayılmamalıdır; müstəqil cavab, yoxlanmış tapşırıq və ya müəllim təsdiqi ayrılmalıdır.
5. **Qiymətləndirmə hadisələrinin etibarlı mənbəyi** — şagirdin brauzerdən göndərdiyi siqnal düzgün cavab kimi qəbul edilməməli; nəticə serverdə yoxlanmış tapşırıqdan gəlməlidir.
6. **Riyaziyyat cavablarının doğruluq qatı** — hesablamalar mümkün olduqda deterministik yoxlayıcı ilə yoxlanmalı; dil modeli tək doğruluq mənbəyi olmamalıdır.
7. **1–4-cü sinif kurikulum xəritəsi** — hər mövzu sinif, standart, ilkin bilik və sonrakı bacarıqlarla əlaqələndirilməlidir.
8. **Yanlış təsəvvürlər taksonomiyası** — müəllim tərəfindən yoxlanmış tipik səhvlər kataloqu hazırlanmalı; səhv uşağın şəxsiyyətinə deyil, anlayış boşluğuna bağlanmalıdır.
9. **Təhlükəsizlik ssenariləri dəsti** — təhqir, ayrı-seçkilik, özünə zərər mövzusu, şəxsi məlumat, zorakılıq və manipulyasiya sınaqları əlavə edilməlidir.
10. **Uşaq məlumatı üçün razılıq və şəffaflıq axını** — yaşa uyğun izah, valideyn/qanuni nümayəndə razılığı və məlumatın məqsədi hüquqi baxışla müəyyən edilməlidir.
11. **Yaddaşın istifadəçiyə görünməsi** — saxlanılan mövzular, maraqlar və yumor seçimi sadə dildə göstərilməli; şagird səhv qeydi düzəldə bilməlidir.
12. **Yaddaşın silinməsi və saxlanma müddəti** — silmə əməliyyatı əlaqəli hadisələri, keyfiyyət qeydlərini və ehtiyat nüsxə siyasətini əhatə edən sənədləşdirilmiş qaydaya malik olmalıdır.
13. **AI cavabının mənbə/etibarlılıq etiketi** — yoxlanmış Rahat Öyrən materialı ilə ümumi model izahı fərqləndirilməlidir.
14. **AI buraxılış qızıl test dəsti** — 1–4-cü sinif riyaziyyat, izah aydınlığı, səhv düzəlişi, qərəz, təhlükəsizlik və Azərbaycan dili keyfiyyəti üzrə testlər qurulmalıdır.
15. **Rollback və dayandırma açarı** — problemli model/prompt/feature bir konfiqurasiya ilə söndürülməli, əvvəlki stabil versiyaya qayıtmaq mümkün olmalıdır.

### P1 — şagirdə daha yaxşı dərs və sağlam öyrənmə münasibəti

16. **Bilik və bacarıq qrafı** — mövzuların ilkin bilik asılılığı qurulmalı; şagird çətinlik çəkəndə çatışmayan əvvəlki anlayış tapılmalıdır.
17. **Qısa başlanğıc diaqnostikası** — yeni mövzuya başlamazdan əvvəl 2–4 qısa sualla hazırkı bilik səviyyəsi yoxlanmalı; nəticə diaqnoz deyil, dərs planı siqnalı olmalıdır.
18. **Addım-addım izah rejimi** — bir cavabda bir əsas addım, sonra şagirdin öz cəhdi; uzun monoloqlardan qaçılmalıdır.
19. **İpucu pillələri** — birbaşa cavabdan əvvəl yüngül ipucu, istiqamətləndirici sual və nümunə mərhələləri təklif olunmalıdır.
20. **Alternativ izah generatoru** — eyni anlayış gündəlik həyat, vizual təsvir, say xətti və manipulyativ nümunə ilə izah edilə bilməlidir.
21. **Mikro-məşq ardıcıllığı** — izahdan sonra bir sadə, bir orta və bir transfer tapşırığı verilməlidir.
22. **Aralıqlı təkrar planı** — öyrənilmiş anlayışlar uyğun fasilələrlə qısa yoxlanmalı; təkrar cəza və ya xal mexanizminə çevrilməməlidir.
23. **Bilik transferi tapşırıqları** — şagird eyni qaydanı yeni situasiyada tətbiq etməklə anlayışın dərinliyini göstərə bilməlidir.
24. **Səhvdən sonra bərpa ssenarisi** — səhv cavabdan sonra utandırmadan səhvin hansı addımda yarandığı göstərilməli və uyğun məşq seçilməlidir.
25. **Şagirdin temp seçimi** — “yavaş izah et”, “bir nümunə də ver”, “çətin sual ver” kimi nəzarət şagirdin özündə olmalıdır.
26. **Karyera ilə əlaqəli nümunələr** — şagirdin özü bildirdiyi maraq sahəsi riyaziyyat nümunəsinə uyğun olduqda istifadə edilməli; peşə arzusu yönləndirilməməli və alçaldılmamalıdır.
27. **İcazəli, dərsə bağlı yumor** — yumor yalnız şagird qəbul etdikdə, dərsə kömək etdikdə və heç kimin kimliyini/səhvini hədəfə almadıqda işlədilməlidir.
28. **Təkrar suallara səbirli cavab** — eyni sual təkrarlandıqda sistem başqa izah üsulu sınamalı; qıcıqlanma və günahlandırma olmamalıdır.
29. **Dərsi dayandırmaq və fasilə** — şagird istədiyi vaxt fasilə verə və söhbəti bitirə bilməlidir; engagement təzyiqi olmamalıdır.
30. **Əlçatan izah rejimləri** — sadə dil, böyük mətn, klaviatura ilə istifadə, ekran oxuyucu uyğunluğu və səsli izah ehtiyacları mərhələli yoxlanmalıdır.
31. **Zəif internet rejimi** — yüngül səhifə, qaralama saxlanması və əlaqə bərpa olunanda təhlükəsiz sinxronizasiya təmin edilməlidir.
32. **Şagirdin öyrənmə xülasəsi** — hər dərsin sonunda “nə öyrəndin / nəyi məşq etməliyik / növbəti addım” qısa və müsbət formada göstərilməlidir.
33. **Şagirdin yaddaşına düzəliş hüququ** — yanlış mövzu, maraq və ya izah seçimi yaddaşdan silinə/dəyişdirilə bilməlidir.
34. **İstifadə müddəti deyil, öyrənmə nəticəsi** — uğur metrikası tətbiqdə qalma vaxtı deyil, müstəqil həll, anlayışın saxlanması və müəllim təsdiqi olmalıdır.

### P1 — müəllimə gündəlik işdə real kömək

35. **Sinif üzrə ümumi çətinlik xəritəsi** — müəllim hansı mövzuda daha çox şagirdin çətinlik çəkdiyini görə bilməlidir; fərdi ictimai reytinq olmamalıdır.
36. **Yanlış cavabların mövzuya görə qruplaşdırılması** — müəllim təkrar olunan səhv növlərini və mümkün ilkin bilik boşluqlarını görə bilməlidir.
37. **Müəllim üçün fərdi şagird konteksti** — yalnız səlahiyyətli müəllim öz sinfindəki şagirdin tədrisə aid sübutlarını görə bilməlidir.
38. **Dərs planı köməkçisi** — müəllim mövzu və sinif seçərək ilkin dərs planı ala, onu redaktə edib təsdiqləyə bilməlidir.
39. **Tapşırıq variantları** — eyni təlim məqsədi üçün sadə, standart və genişləndirilmiş tapşırıq variantları hazırlanmalıdır.
40. **Rubrikaya əsaslanan rəy layihəsi** — AI müəllimə rəy layihəsi verə bilər, yekun qiymət və pedaqoji qərar müəllimdə qalmalıdır.
41. **Təhvil işlərinin toplu baxışı** — gecikən, gözləyən və yoxlanmış işlər aydın filtr və statuslarla göstərilməlidir.
42. **Müəllimin vaxt qənaəti hesabatı** — hansı inzibati addımların azaldığı pilotda ölçülməli; iddia deyil, real vaxt ölçümü olmalıdır.
43. **Dərs materialı kitabxanası** — müəllim öz təsdiqlənmiş materialını sinif və mövzuya bağlaya bilməlidir.
44. **Müəllim təsdiqi və versiya tarixçəsi** — AI-nin yaratdığı material, düzəliş edən müəllim və istifadə edilən versiya izlənməlidir.

### P1 — direktor və məktəb rəhbərliyinə kömək

45. **Direktor üçün məktəb icmalı** — aktiv siniflər, müəllimlər, tapşırıqlar, tamamlanma və gözləyən proseslər bir paneldə görünməlidir.
46. **Siniflər üzrə tədris əhatəsi** — hansı siniflərdə hansı mövzuların işlənməsi və hansı mövzuların geridə qalması göstərilməlidir.
47. **Məktəb üzrə ümumi öyrənmə tendensiyası** — yalnız anonimləşdirilmiş və kifayət qədər böyük qruplarda mövzu səviyyəli tendensiyalar təqdim edilməlidir.
48. **Müəllim iş yükü görünüşü** — tapşırıq yoxlama və inzibati yük göstəriciləri müəllimi sıralamaq üçün deyil, resurs dəstəyi üçün istifadə edilməlidir.
49. **Dəstək tələb edən proseslər siyahısı** — cavabsız qalan tapşırıqlar, tamamlanmamış sənədlər və gecikmiş işlər prioritetləşdirilməlidir.
50. **Müəllim onboarding və rol idarəsi** — dəvət, aktivləşmə, məktəbə qoşulma və rol dəyişiklikləri aydın statusla idarə edilməlidir.
51. **Direktor üçün qərar qeydləri** — məktəb səviyyəsində qəbul edilən əməliyyat qərarları, məsul şəxs və tarix qeyd edilə bilməlidir.
52. **Sənəd dövriyyəsi statusu** — sənədin kim tərəfindən yaradıldığı, kimə ünvanlandığı və hansı mərhələdə olduğu izlənməlidir.
53. **Görüş və tapşırıq izlənməsi** — məktəb görüşlərinin qərarları, məsul şəxsləri və son tarixləri idarə edilməlidir.
54. **Audit qeydlərinin anlaşılan xülasəsi** — direktor yalnız öz məktəbinə aid dəyişiklikləri səbəb və tarixlə görə bilməlidir; digər məktəblərin məlumatı açılmamalıdır.

### P1/P2 — platforma, ölçmə və idarəetmə

55. **Məktəb məlumatı üçün sərt tenant sərhədi** — bütün API və analitika sorğuları məktəb/sinif icazəsini serverdə yoxlamalı; frontend filtrinə güvənilməməlidir.
56. **Minimum qrup ölçüsü qaydası** — kiçik qruplarda anonim statistika fərdi şagirdi üzə çıxara biləcəyi üçün nəticələr gizlədilməlidir.
57. **Məlumat ixracı və silinmə proseduru** — məktəb və şagird məlumatı üçün rol əsaslı, audit olunan ixrac/silmə mexanizmi hazırlanmalıdır.
58. **Model və prompt versiya izlənməsi** — hər cavabın arxasında istifadə olunan model/prompt versiyası texniki audit üçün saxlanmalı, şagirdin gizli düşüncə zənciri saxlanmamalıdır.
59. **AI keyfiyyət balının kalibrlənməsi** — daxili bal real müəllim qiymətləndirməsi və test nəticələri ilə müqayisə olunmalı; bal modelə öz qaydalarını dəyişmək icazəsi verməməlidir.
60. **Məktəb pilotu üçün nəticə paneli** — 5 müəllimlik, 2 həftəlik pilotda müəllim vaxtı, şagirdin müstəqil həlli, izahın faydalılığı və etibarlılıq ölçülməlidir.
61. **Xəta və insident bildirişi** — müəllim və şagird səhv/uyğunsuz AI cavabını işarələyə bilməli; məsul şəxs araşdırma və cavab statusunu izləməlidir.
62. **Ədalətli xidmət limitləri** — gündəlik AI kvotası məktəb/şagird üçün aydın göstərilməli; limitlər öyrənmə ehtiyacını əsassız məhdudlaşdırmamalıdır.
63. **Xidmət sağlamlığı monitorinqi** — backend, verilənlər bazası, e-poçt, AI provayderi və frontend statusu ayrıca izlənməlidir.
64. **Buraxılışdan əvvəl avtomatik yoxlama** — CI, DB migration, API smoke test, frontend build və Render deploy nəticəsi vahid release checklist-də təsdiqlənməlidir.

### Tövsiyə olunan icra ardıcıllığı

1. P0: AI provayderi və deployment-in real işləkliyini təsdiqlə; şagirdə saxta “hazırdır” statusu göstərmə.
2. P0: mənimsəmə sübutu, kurikulum xəritəsi, riyazi yoxlayıcı və təhlükəsizlik testlərini tamamla.
3. P1: şagirdin fərdi dərs dövrəsini qur — diaqnostika → izah → ipucu → məşq → sübut → təkrar.
4. P1: müəllim üçün sinif çətinlikləri və təsdiqlənən AI köməkçilərini qur.
5. P1: direktor üçün məktəb icmalı və əməliyyat prosesləri panelini qur.
6. Pilot: 5 müəllim, 2 həftə; real vaxt qənaəti və şagirdin müstəqil öyrənmə sübutunu ölç.
7. Yalnız pilot sübutundan sonra miqyaslandır.

### Qərar prinsipləri

- Şagird platformada qalmağa deyil, öyrənməyə bağlanmalıdır.
- AI müəllimi əvəz etmir; müəllimin qərarını və vaxtını dəstəkləyir.
- Şagirdin özünüqiymətləndirməsi ilə təsdiqlənmiş mənimsəmə fərqli saxlanılır.
- Psixoloji diaqnoz və gizli emosional profil yaradılmır.
- İctimai müəllim/şagird reytinqi yaradılmır.
- Şagird üçün pulsuz giriş, minimal məlumat və məktəb sistemlərini əvəz etməmək prinsipləri qorunur.
- Hər yeni imkan əvvəlcə sübut, sonra miqyas prinsipi ilə pilotdan keçir.


### 2026-12-23 — ictimai missiya və əlçatanlıq üzrə prioritet filtri

Layihə sahibinin təsdiqlədiyi strateji mövqe: Rahat Öyrən ictimai əhəmiyyətli platformadır; ilk prioritet keyfiyyətli təhsili əlçatan etməkdir. Bu qərar reyestrdəki imkanların avtomatik icrası demək deyil. Hər imkan aşağıdakı filtrlərdən keçməlidir:

1. Şagirdin keyfiyyətli öyrənməyə çıxışını artırırmı?
2. Şagird üçün pulsuz əsas xidmət prinsipini qoruyurmu?
3. Müəllimin pedaqoji məsuliyyətini və qərarverməsini qoruyurmu?
4. Uşağın məlumatını minimum həcmdə və təhlükəsiz emal edirmi?
5. Faydanı real öyrənmə sübutu ilə ölçmək mümkündürmü?
6. MVP-ni lazımsız mürəkkəbləşdirmədən hansı mərhələyə aiddir?
7. Maliyyələşdirici və ya tərəfdaş məhsulun pedaqoji müstəqilliyinə təsir göstərə bilərmi?

**Mərhələləndirmə qaydası:**
- I mərhələ: mövcud MVP-nin təhlükəsiz, etibarlı, əlçatan və yoxlanıla bilən işləməsi üçün zəruri imkanlar.
- II mərhələ: fərdi öyrənmə keyfiyyəti, diaqnostika, müəllim dəstəyi və nəticələrin izahı.
- III mərhələ: məktəb/region əhatəsinin genişlənməsi, təqaüd və əlçatanlıq proqramları, müstəqil təsir ölçümü və tərəfdaşlıq ekosistemi.

Reyestrdəki heç bir P0/P1/P2 etiketi təkbaşına mərhələyə daxil edilmə və ya icra icazəsi deyil. Hər iş ayrıca scope, asılılıq, risk və sübutla təsdiqlənməlidir. Şagirdlərdən ödəniş almaq, uşaqların məlumatını satmaq və ya hədəflənmiş reklamla monetizasiya etmək bu strategiyaya uyğun deyil. Maliyyə davamlılığı üçün institusional tərəfdaşlıq, özəl məktəblər/təhsil şəbəkələri, şirkətlərin sosial təsir proqramları və fondlar araşdırıla bilər; dövlət maliyyəsi əsas asılılıq kimi götürülmür.

Əsas strateji sənəd: [RO-STRATEGY-001](../strategy/RO-STRATEGY-001.md).
