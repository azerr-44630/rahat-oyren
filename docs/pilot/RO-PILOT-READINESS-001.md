# RO-PILOT-READINESS-001 — Rahat Öyrən pilot hazırlığı və icra planı

**Versiya:** 0.1  
**Tarix:** 2026-12-10  
**Status:** İcra planı — mərhələli icra üçün  
**Əhatə:** OpenAI API inteqrasiyasından başqa bütün texniki, pedaqoji, məlumat, təhlükəsizlik, əməliyyat və pilot hazırlığı

## 1. Məqsəd və tamamlanma tərifi

Rahat Öyrəni məhdud, könüllü, müəllim nəzarətli və ölçülə bilən pilot üçün hazırlamaq. Pilot hazır sayılmır, ta ki:
- seçilmiş pilot ssenarisi başdan sona işləsin;
- rollar və təşkilatlararası məlumat izolyasiyası testlərlə sübut edilsin;
- hesab açma, e-poçt təsdiqi, giriş və şifrə bərpası axınları real e-poçt sınağından keçsin;
- məlumatların baxış, düzəliş, ixrac, silinmə və saxlanma müddəti qaydaları müəyyən edilsin;
- kurikulum və tədris materialının hüquqları aydın olsun;
- uşaqlarla istifadə üçün hüquqi əsas, məktəb icazəsi, valideyn razılığı və provayder məlumat ötürülməsi yoxlanılsın;
- müəllim yoxlaması, insident cavabı, söndürmə və geri dönüş proseduru hazır olsun;
- pilotun başlanğıc və yekun ölçmə meyarları əvvəlcədən müəyyənləşdirilsin;
- bütün texniki yoxlamalar uğurlu olsun və açıq qalan məhdudiyyətlər yazılsın.

## 2. Dəyişməz sərhədlər

1. OpenAI API inteqrasiyasının koduna, konfiqurasiyasına, modelinə, açarına, provayder çağırışına və moderasiya inteqrasiyasına bu iş paketində toxunulmur.
2. RO-DATA-001 v1.0 kilidli qalır; ilkin 495 nümunə və 17,500 hədəf planı özbaşına dəyişdirilmir.
3. Açıq Draft PR #12 ayrıca saxlanılır. Bu plan onun fayllarını dəyişmir, PR-ı birləşdirmir və hüquq icazəsi olmadan dərslik mətnlərinin kütləvi çıxarılmasını və təlimdə istifadəsini başlatmır.
4. İstifadəçi məlumatı, istehsal bazası, sirlər, hesablar və xarici xidmətlərdə geri qaytarılması çətin dəyişikliklər yalnız ayrıca insan təsdiqi ilə idarə olunur.
5. İctimai müəllim/şagird reytinqi, psixoloji diaqnoz, gizli emosional profil, davranış manipulyasiyası və platformada qalma vaxtına əsaslanan optimizasiya yoxdur.
6. Əvvəl sübut, sonra miqyas. Başlanğıc pilot hədəfi əvvəlki qərara uyğun olaraq 5 müəllim və 2 həftəlik məhdud sınaqdır; şagirdlərin real məlumatı ilə mərhələ yalnız hüquqi və etik qapılar keçildikdən sonra mümkündür.
7. Heç bir funksiya yoxlanılmadan hazır elan edilmir. Main branch-ə birbaşa yazılmır; dəyişikliklər ayrıca branch və Draft PR ilə təqdim olunur.

## 3. Mövcud vəziyyət — ilkin GitHub araşdırması

- Main branch HEAD: 012295e9d10801df124216c16184f941bd953201.
- Main branch üçün son görünən GitHub Actions CI nəticəsi: uğurlu.
- Açıq Draft PR #12: data/edarslik-catalog-foundation; 327 kitab kartı üzrə metadata kataloqu və qismən TOC qeydləri var. PR təsvirində cari head üçün CI uğurlu göstərilir; rights status review_required olaraq qalır.
- Backend-də FastAPI, PostgreSQL, SQLAlchemy, Alembic, auth, təşkilat/RBAC, sinif, tapşırıq, təhvil, müəllim qiymətləndirməsi, audit və Rahat AI v0.2 modulları mövcuddur.
- Frontend React/Vite-dir; AuthView, sinif/tapşırıq iş axını və RahatAITab mövcuddur.
- E-poçt təsdiqi və şifrə bərpası backend axınları və avtomatlaşdırılmış testləri mövcuddur; SMTP/Render parametrlərinin real mühitdə yoxlanması ayrıca qalır.
- Rahat AI sənədləri real uşaq pilotunun hələ təsdiqlənmədiyini bildirir: hüquqi baxış, valideyn razılığı, provayder məlumat ötürülməsi, retention/silmə, kurikulum əsaslı cavab yoxlaması, müəllim baxışı və təhlükəsizlik qiymətləndirilməsi tələb olunur.
- Mövcud AI chat endpoint-i API açarı olmadıqda 503 qaytarır; bu plan həmin inteqrasiyanı dəyişmir.
- CI Python 3.11/3.12/3.13 backend testlərini PostgreSQL 16 ilə və Node 22 frontend build-ini əhatə edir.

## 4. İcra ardıcıllığı və iş paketləri

### WP-0 — İdarəetmə, təhlükəsiz branch və sübut reyestri
- Bu planı layihə sənədlərində versiyalaşdır.
- Açıq PR #12 və main branch dəyişikliklərini qoruyaraq ayrı pilot branch-ləri istifadə et.
- Hər dəyişiklik üçün risk, fayl siyahısı, test və geri dönüş qeydi saxla.
- Sirlər və şəxsi məlumatlar GitHub-a yazılmamalıdır.

**Qəbul:** plan branch-də mövcuddur; main və PR #12 toxunulmazdır; dəyişikliklər Draft PR ilə izlənir.

### WP-1 — Auth və hesab təcrübəsi
- E-poçt təsdiqi, yenidən göndərmə, şifrə unutma/bərpa, müddəti bitmiş və təkrar istifadə edilmiş token sınaqları.
- Real SMTP konfiqurasiyası üçün təhlükəsiz runbook və test checklist.
- Təsdiqlənməmiş hesabın giriş blokunu, qeyri-mövcud hesab üçün eyni cavabı və rate limit davranışını yoxla.
- Şagird hesabı məktəb üzvlüyü gözləyərkən təhlükəsiz, aydın gözləmə vəziyyətində qalmalıdır; rol yüksəltmə və özbaşına məktəbə qoşulma olmamalıdır.
- Browser token saxlama, sessiya müddəti, çıxış, hesab deaktivləşməsi və şifrə reset sonrası sessiya ləğvini qiymətləndir. Cari frontend bearer token-i localStorage-də saxlayır; XSS threat-model, CSP və cookie alternativi canlı pilotdan əvvəl ayrıca qərarlaşdırılmalıdır.

**Qəbul:** auth axınları testlərlə və ayrıca SMTP sınağı ilə doğrulanır; gözləmə vəziyyəti məlumat sızdırmır.

### WP-2 — RBAC, tenant izolyasiyası və audit
- Admin, direktor, müavin, müəllim və şagird səlahiyyət matrisini endpoint-lər üzrə yoxla.
- Təşkilat, sinif, tapşırıq, təhvil, qiymət, sənəd və audit qeydləri üçün cross-tenant mənfi testlər əlavə et.
- Müəllim yalnız öz sinfi/üzvlüyü üzrə, direktor yalnız öz təşkilatı üzrə, müavin yalnız RO-ARCH-001 çərçivəsində işləməlidir.
- Audit qeydlərində həssas məzmun, token, şifrə və tam şagird cavabları saxlanmamalıdır.
- Join code və istifadəçi axtarışının enumerasiya risklərini yoxla.

**Qəbul:** səlahiyyətsiz girişlərin hamısı 403/404 ilə bağlanır; məlumat sızması üçün mənfi testlər var.

### WP-3 — Müəllim və şagirdin əsas tədris dövrəsi
- Məktəb/təşkilat yaradılması, müəllim dəvəti/provisioning, sinif, üzv, tapşırıq, təhvil, qiymətləndirmə və rəy axınını başdan sona yoxla.
- Draft/published, gecikmiş təhvil, təkrar göndərmə, qiymət həddi və müəllim rəyinin görünməsi qaydalarını yoxla.
- Pilot üçün lazım olan CSV/Excel ixracını yalnız icazəli təşkilat/sinif scope-u ilə dizayn et; ixrac auditlənməli və minimal məlumat daşımalıdır.
- Müəllim iş yükü üçün tapşırıq yaratma, yoxlama və rəy müddətini ölçə bilən, şəxsi reytinq yaratmayan ölçmə planı hazırla.
- Əlçatanlıq, mobil görünüş, zəif internet və səhv mesajlarını yoxla.

**Qəbul:** müəllimdən şagirdə tapşırıq və qiymətləndirmə dövrəsi sintetik hesablarla işləyir; ixrac varsa, səlahiyyət testləri keçir.

### WP-4 — Rahat AI-nin API-dən kənar təhlükəsizlik və pedaqoji hazırlığı
- Mövcud yaddaş, planlayıcı, qərar xəritəsi, təhlükəsizlik qaydaları və daxili keyfiyyət hesablamasını ayrıca test et.
- Yaddaş üçün retention, export, edit, delete və avtomatik silinmə siyasətini dizayn et; tətbiq yalnız testlər və migration yoxlaması ilə.
- AI insident reyestri, kill switch, prompt/model versiyası qeydiyyatı və rollback proseduru hazırla; API inteqrasiyasına toxunma.
- Kurikulum yoxlaması, yanlış cavabların müəllimə eskalasiyası və müəllim tərəfindən təsdiqlənən material axını dizayn et.
- Prompt injection, məlumat çıxarma cəhdi, təhqir, ayrı-seçkilik, yaşa uyğun olmayan cavab, özünə zərər mövzusu və digər risklər üçün provider çağırışı tələb etməyən test dəsti hazırla.
- Şagirdin özünün “anladım” deməsi mənimsəmə sübutu kimi qeydə alınmamalıdır.

**Qəbul:** API-dən asılı olmayan testlər keçir; yaddaş və insident prosedurları sənədləşir; API kodu dəyişməz qalır.

### WP-5 — Kurikulum və tədris məlumatlarının idarə edilməsi
- RO-DATA-001 v1.0 kilidini, schema, provenance, versiya və keyfiyyət yoxlamasını qoruyaraq audit et.
- e-Dərslik metadata kataloqunu dərslik mətnindən ayır; hüquq statusu review_required olduqda bulk extraction və training istifadəsini blokla.
- RO-DATA-001 v1.0 üzrə təsdiqlənmiş pilot əhatəsi 1–4-cü sinif riyaziyyatıdır və material Azərbaycan dilindədir; başqa fənn və sinifləri təsdiqlənmiş kimi təqdim etmə.
- Orijinal müəllim materialları üçün mənbə, müəllif, icazə, sinif, fənn, mövzu, yoxlayan müəllim və versiya sahələri müəyyən et.
- Qızıl test dəsti və müəllim təsdiq meyarları hazırla.

**Qəbul:** hüquq statusu izlənir; təsdiqsiz kontent model təliminə və şagird cavabına daxil edilmir; dataset versiyaları təkrarlana bilir.

### WP-6 — Məxfilik, uşaq təhlükəsizliyi və məlumat həyat dövrü
- Məlumat xəritəsi: toplanan, emal olunan, saxlanan, ötürülən, loglanan və silinən məlumat.
- Məlumat minimallaşdırılması: FİN, ünvan, sağlamlıq və digər artıq identifikatorlar toplanmır.
- Retention cədvəli, silinmə işləri, ehtiyat nüsxələrin müddəti, istifadəçi/valideyn sorğuları və insident bildirişi.
- Hüquqi rəy, məktəb razılığı, valideyn razılığı, yaş uyğunluğu və provayder məlumat emalı/ötürülməsi yoxlanmalıdır.
- Real uşaqların məlumatı yalnız bu qapılar yazılı şəkildə keçildikdən sonra istifadə edilə bilər.

**Qəbul:** texniki və hüquqi sənədlər tamamlanır; insan təsdiqi olmadan real uşaq məlumatı qəbul edilmir.

### WP-7 — Əməliyyat, buraxılış və bərpa
- Render konfiqurasiyası, mühit dəyişənləri, CORS, HTTPS, secret hygiene və log redaksiyasını yoxla.
- Alembic upgrade/downgrade/restore ssenarisi və ehtiyat nüsxədən bərpa runbook-u hazırla.
- Sağlamlıq yoxlaması, monitorinq, xəta izləmə, rate limit və insident söndürmə proseduru.
- Dependency audit, lisenziya inventarı, SBOM/lockfile və yeniləmə siyasəti.
- Staging və production ayrılığı; production deploy və DNS/secret dəyişiklikləri insan təsdiqi olmadan edilmir.

**Qəbul:** staging sınağı və bərpa məşqi keçir; production buraxılışı üçün yoxlama siyahısı imzalanmağa hazırdır.

### WP-8 — Pilot dizaynı və ölçmə
- Əvvəlki qərara uyğun 5 müəllim, 2 həftəlik könüllü sınaq dizaynı.
- İlk mərhələ sintetik və ya müəllim/staff hesabları ilə workflow sınağı ola bilər; real şagird mərhələsi WP-6 hüquqi qapısından sonra.
- Başlanğıc göstəricilər: müəllimin tapşırıq hazırlama vaxtı, yoxlama/rəy vaxtı, sistem xətaları, tamamlanan tapşırıq dövrəsi.
- Nəticə göstəriciləri: müəllim vaxtında dəyişiklik, tapşırıq təhvilinin aydınlığı, şagirdin könüllü və qeyri-həssas rəyi, texniki etibarlılıq.
- Uğur meyarları pilot başlamazdan əvvəl rəqəmlə müəyyənləşdirilməli; şagird reytinqi və istifadə müddəti KPI deyil.
- 20 müəllim müsahibəsi və vaxt ölçmə planı pilotdan əvvəl ehtiyac sübutu kimi saxlanılır.

**Qəbul:** protokol, razılıq mətni, ölçmə şablonu, insident forması və yekun hesabat şablonu hazırdır.

## 5. Prioritet və ardıcıllıq

1. WP-0 idarəetmə və təhlükəsiz branch.
2. WP-1 auth və hesab təcrübəsi.
3. WP-2 RBAC/tenant izolyasiyası.
4. WP-3 əsas tədris dövrəsi.
5. WP-4 AI-nin API-dən kənar təhlükəsizlik/pedaqogika.
6. WP-5 kurikulum və kontent hüquqları.
7. WP-6 məxfilik və uşaq təhlükəsizliyi.
8. WP-7 əməliyyat və bərpa.
9. WP-8 pilot protokolu və ölçmə.
10. Yekun qəbul: bütün texniki testlər, hüquqi/etik qapılar və insan təsdiqləri.

İş paketləri arasında asılılıqlar yarandıqda plan yenilənir; sonrakı mərhələyə keçmək üçün əvvəlki mərhələnin qəbul meyarı sübutla bağlanmalıdır.

## 6. Avtonom icra və insan təsdiqi

**Avtonom edilə bilən:** kod oxumaq, test yazmaq/işə salmaq, sənədləşdirmə, sintetik test məlumatı, təhlükəsiz lokal düzəliş, branch yaratmaq, Draft PR açmaq, CI nəticəsini oxumaq.

**İnsan təsdiqi tələb edir:** production deploy, real məktəb/şagird məlumatı, hüquqi razılıq, valideyn razılığı, məlumatların xarici tərəfə ötürülməsi, real SMTP/Render secret-ləri, production migration/backup/restore, ödəniş və müqavilə, dövlət və məktəb adından rəsmi əlaqə.

## 7. Yekun status şkalası

- not_started: başlanmayıb.
- in_progress: icradadır.
- blocked_human_gate: texniki hazırlıq mümkündür, lakin hüquqi/insan təsdiqi tələb olunur.
- verified: qəbul meyarı sübutla keçib.
- not_applicable: pilot əhatəsinə daxil deyil və səbəbi qeyd olunub.

Pilot yalnız bütün kritik WP-lər verified olduqda və blocked_human_gate statusunda real şagird istifadəsinə aid heç bir açıq məsələ qalmadıqda başlaya bilər.


## 8. İcra izləmə qeydi — 2026-12-10

Aşağıdakı texniki dəyişikliklər ayrı PR-lərdə yoxlanılıb və main branch-ə squash merge edilib:

| PR | İş | Nəticə |
|---|---|---|
| #14 | Birdəfəlik ilkin admin bootstrap CLI, testlər və operator sənədi | merged; CI success |
| #15 | Direktor/admin müəllim dəvəti, birdəfəlik dəvət tokeni, e-poçt axını, frontend qəbul ekranı və audit testləri | merged; CI success |
| #16 | Məktəb üzvlüyünü gözləyən şagirdin AI yaddaşı və provider-siz gündəlik plan funksiyalarına çıxışının regresiya testi | merged; CI success |
| #17 | Müəllim üçün sinif scope-lu, audit olunan, formula injection-dan qorunan CSV gradebook ixracı və frontend düyməsi | merged; CI success |
| #19 | Uşaq məxfiliyi, sirrlərin açıqlanmaması və prompt-injection kontekstinin etibarsız sayılması üzrə prompt qaydaları və testlər | merged; CI success |
| #20 | 5 müəllim / 2 həftəlik pilot üçün ölçülə bilən ilkin uğur hədləri | merged; hədlər hələ insan təsdiqini gözləyir |
| #22 | Məktəb üzvlüyünü gözləyən şagirdin autentifikasiya olunmuş AI chat route-una çıxışı üçün provider-stub inteqrasiya testi | merged; CI success |

Əlavə hazırlıq sənədləri PR #13 ilə main-ə daxil edilib:
- RO-DATA-LIFECYCLE-001 — məlumat xəritəsi və retention boşluqları;
- RO-INCIDENT-RESPONSE-001 — uşaq təhlükəsizliyi və məlumat insidentlərinə cavab;
- RO-PILOT-EVALUATION-001 — 5 müəllim / 2 həftəlik pilot ölçmə protokolu;
- RO-OPS-RUNBOOK-001 — staging, backup, restore və release runbook;
- RO-AI-SAFETY-EVAL-001 — sintetik AI təhlükəsizlik və pedaqoji yoxlama planı;
- RO-TEACHER-QUICKSTART-001 — müəllim onboarding və əsas workflow təlimatı;
- RO-SUPPORT-PLAYBOOK-001 — məxfilik qoruyan dəstək və geribildirim proseduru;
- RO-TEACHER-INTERVIEW-001 — 20 müəllim müsahibəsi və vaxt ölçməsi üçün hazır alət (müsahibələr hələ aparılmayıb).

- PR #15-də müəllim dəvəti üçün Alembic miqrasiyası mövcud migration graph-a əlavə edildi; CI migration upgrade/downgrade dövrəsini yoxladı.
- PR #16 yalnız yaddaş və gündəlik plan endpoint-lərini yoxlayır; OpenAI API adapterinə toxunmur.
- PR #17 xam şagird cavabını, e-poçtu və hesab ID-sini CSV-yə daxil etmir; yalnız müəllim səlahiyyəti ilə işləyir və ixracı audit edir.
- PR #19 prompt qaydalarını dəyişdi, lakin OpenAI client, model, API key, provider request shape və moderation adapter kodu dəyişdirilmədi. Prompt testləri model davranışının tam təhlükəsizlik sübutu deyil.
- PR #22 chat route-u provider stub ilə yoxlayır; canlı OpenAI API çağırışı və real şagird hesabı istifadə olunmayıb.
- PR #23–#27 yalnız pilot statusu, Render infrastrukturu, məlumat riski və miqrasiya qapılarını sənədləşdirir.
- PR #18 production CORS və API response security headers dəyişikliklərini ehtiva edir. CI uğurludur, lakin security policy dəyişikliyi olduğu üçün Draft saxlanılıb və layihə sahibinin açıq təsdiqini gözləyir.
- Açıq Draft PR #11 (`datasets/curriculum/`) və PR #12 (`data/curriculum_catalog/`) eyni e-Dərslik kataloqu mövzusunda fərqli data strukturları və TOC əhatəsi saxlayır. PR #11: 327 kart, 314 TOC çıxarışı, 18 orijinal draft nümunə; PR #12: 327 kart, 25 TOC qeydi, 626 başlıq. Hər ikisində rights status `review_required` qalır. Kanonik struktur seçimi və hüquqi icazə olmadan heç biri merge edilməyəcək.
- Son tam CI sübutu kod dəyişikliklərindən sonra main commit `ec88f3f` üçün Python 3.11/3.12/3.13 backend və Node 22 frontend üzrə uğurludur. Sonrakı main commit-lər bu ledger yenilənənədək sənədləşmə-only dəyişikliklərdir.
- Render-də son görünən live API/frontend deploy commit-i `f4fdf043` (2026-12-08) olub; bu, hazırkı main-dən geri qalır. Production DB Alembic version `b2c3d4e5f6a7`, main head `c8d9e0f1a2b3`-dür. Production deploy/migration aparılmayıb.
- Render DB free plan-dadır və 2027-01-06 expiry göstərir; IP allowlist `0.0.0.0/0`-dır. Staging resursları aşkarlanmayıb. Bu infrastruktur məsələləri insan təsdiqi tələb edir.
- Render service-level environment variable siyahısında `OPENAI_API_KEY` görünmür, lakin linked environment group dəyişənləri bu auditdə görünmədiyindən canlı AI statusu təsdiqlənməyib.
- PR #29-da Render free staging Blueprint planlaşdırıldı, lakin hazırkı workspace-də bir Free Postgres DB artıq mövcuddur; free service SMTP portlarına çıxış edə bilmir və free DB backup/expiry məhdudiyyətlidir. Blueprint private-only DB və auto-deploy-off olsa da, tətbiq üçün uyğun deyil; heç bir resurs yaradılmayıb.
- PR #30-da paid staging Blueprint hazırlandı: API 0.5 CPU/512 MB ($7/ay), Postgres 0.1 CPU/256 MB ($6/ay), static frontend pulsuz. Təxmini baza xərc $13/ay (storage/bandwidth/workspace xərclərindən əvvəl). Render planı hər iki paid resurs üçün need_payment_info qaytardı; payment method və xərc təsdiqi olmadan resurs yaradılmayıb. Blueprint autoSync=false və service autoDeploy=off-dir.
- PR #33–#34 ilə 20 müəllim müsahibəsi və vaxt ölçməsi üçün neytral alət hazırlanıb və README-yə bağlanıb; faktiki 20 müsahibə hələ aparılmayıb.
- Real SMTP mailbox sınağı, backup/restore məşqi, production migration/deploy, secret dəyəri oxunması və real şagird məlumatı əməliyyatı aparılmayıb.

CI uğuru təhlükəsizlik/hüquqi pilot təsdiqi demək deyil.
