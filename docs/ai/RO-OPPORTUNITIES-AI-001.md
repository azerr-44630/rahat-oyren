# RO-OPPORTUNITIES-AI-001 — Rahat Öyrən AI imkanları reyestri

**Status:** v0.1 — araşdırma və prioritetləşdirmə reyestri  
**Məqsəd:** Rahat Öyrənə gələcəkdə əlavə oluna biləcək AI, pedaqogika, əlçatanlıq və təhlükəsizlik istiqamətlərini sistemli şəkildə izləmək.  
**Vacib:** Bu sənəddəki funksiyalar hazır məhsul funksiyası deyil. "research" statusu imkanın araşdırılmalı və texniki/pedaqoji sübutla qiymətləndirilməli olduğunu bildirir.

## Prioritet qaydası

- **critical:** Uşaqlarla təhlükəsiz istifadə, məxfilik, keyfiyyət nəzarəti və insident cavablandırma kimi genişlənmədən əvvəl həll edilməli sahə.
- **high:** Mövcud tədris nüvəsini gücləndirən və pilot nəticəsindən sonra araşdırılmalı imkan.
- **medium:** Əsas öyrənmə dövrəsi sabitləşdikdən sonra araşdırılmalı genişləndirmə.

## İmkanlar

| Kod | İstiqamət | Həll etdiyi ehtiyac | Potensial dəyər | İlkin prioritet | Hazırkı status |
|---|---|---|---|---|---|
| RO-PRIVACY-CONTROL-001 | Şəffaf öyrənmə yaddaşı nəzarəti | Şagird/valideyn saxlanan məlumatı görmək və idarə etmək istəyir | Baxış, düzəliş, ixrac, silinmə və saxlanma müddəti | critical | research |
| RO-AI-EVAL-001 | Davamlı AI keyfiyyət sınaqları | Model və prompt yenilənəndə keyfiyyət dəyişə bilər | Riyazi düzgünlük, yaşa uyğunluq, pedaqogika və təhlükəsizlik buraxılış qapıları | critical | research |
| RO-AI-INCIDENT-001 | AI insident və rollback mexanizmi | Zərərli və ya səhv çıxış aşkarlanmalıdır | Hadisə qeydi, söndürmə bayrağı, prompt/model versiyası və geri dönüş | critical | research |
| RO-SKILL-GRAPH-001 | Bilik və bacarıq qrafı | Yeni anlayış əvvəlki bilikdən asılı ola bilər | İlkin bilik boşluqlarını aşkarlayıb uyğun mövzuya qayıtmaq | high | research |
| RO-SPACED-RECALL-001 | Aralıqlı təkrar | Öyrənilmiş bilik zamanla unudula bilər | Uyğun vaxtda qısa təkrar və yaddaş möhkəmləndirməsi | high | research |
| RO-LEARNING-EVIDENCE-001 | Yoxlanmış öyrənmə sübutu | Şagirdin mövzunu gördüyünü və ya anladığını deməsi mənimsəməni təsdiqləmir | Müstəqil bacarığı etibarlı yoxlama və müəllim təsdiqi ilə yaddaşa əlavə etmək | high | research |
| RO-MISCONCEPTION-001 | Yanlış təsəvvür kataloqu | Eyni yanlış cavab fərqli anlayış səhvlərindən yarana bilər | Səhv nümunəsini yoxlanmış izah və məşqlə əlaqələndirmək | high | research |
| RO-TEACHER-COPILOT-001 | Müəllim üçün AI köməkçisi | Dərs hazırlığı və təkrarlanan material işi vaxt aparır | Müəllimin öz materialından dərs planı və alternativ tapşırıq | high | research |
| RO-CURRICULUM-VERSION-001 | Kurikulum versiya xəritəsi | Tədris standartı və proqram yenilənə bilər | Tapşırığı sinif, fənn, standart və mənbə versiyası ilə izləmək | high | research |
| RO-LOW-CONNECTIVITY-001 | Zəif internetə davamlılıq | Mobil internet və cihaz imkanları bərabər deyil | Yüngül ekran, qaralama saxlanması və konfliktə davamlı sinxronizasiya | high | research |
| RO-VOICE-ACCESS-001 | Səsli və əlçatan öyrənmə | Bəzi şagirdlər üçün səs/mətn alternativi faydalı ola bilər | Mətn-səs və səs-mətn girişləri | medium | research |
| RO-VISUAL-EXPLAIN-001 | Vizual izah mühərriki | Bəzi anlayışlar mətnlə çətin mənimsənilir | Sxem, qrafik və addım-addım vizual izah | medium | research |
| RO-CLASS-INSIGHTS-001 | Sinif üzrə anonim öyrənmə siqnalları | Müəllim ümumi sinif çətinliyini gec görə bilər | Fərdi reytinqsiz, minimum qrup həddi ilə ümumi mövzu ehtiyacları | medium | research |

## Araşdırma və qəbul mərhələləri

1. Problem sübutu: müəllim, şagird və valideyn müsahibələri ilə ehtiyac təsdiqlənir.
2. Pedaqoji əsas: funksiyanın öyrənməyə necə töhfə verəcəyi yazılı şəkildə əsaslandırılır.
3. Məlumat və təhlükəsizlik: toplanan məlumat, hüquqi əsas, saxlanma və silinmə qaydaları müəyyən edilir.
4. Kiçik prototip: real şagird məlumatı olmadan sintetik və ya razılığı alınmış sınaq məlumatı ilə yoxlanır.
5. Qızıl test dəsti: dəqiqlik, qərəz, yaş uyğunluğu və təhlükəsizlik yoxlanır.
6. Müəllim nəzarətli pilot: müəllim qərarları təsdiqləyir; AI avtomatik yüksək riskli qərarlar vermir.
7. Buraxılış qərarı: nəticələr və insident göstəriciləri qəbul meyarlarını ödəmədən production aktivləşdirilmir.

## Dəyişməz sərhədlər

- Uşağın psixoloji diaqnozu və gizli emosional profili yaradılmır.
- Susmaq, gec cavab vermək və az istifadə etmək mənfi davranış kimi qiymətləndirilmir.
- Platformada qalma müddəti və mesaj sayı AI keyfiyyət xalını artırmır.
- Şagirdlər və müəllimlər ictimai reytinqlə sıralanmır.
- AI tərəfindən hazırlanan tədris materialı müəllim yoxlamasından keçmədən dərc edilmir.
- Fərdi məlumat başqa şagirdin cavabını, davranışını və ya yaddaşını formalaşdırmaq üçün istifadə edilmir.
- İstənilən yeni modul RO-AI-001 təhlükəsizlik və pedaqoji prinsiplərini qoruyur.

## Kod reyestri

Eyni kodlar backend/app/services/rahat_ai/opportunities.py daxilində maşınla oxuna bilən reyestrdə saxlanılır. GET /api/v1/ai/opportunities endpoint-i yalnız platform admininə açıqdır. Reyestrdə olmayan istiqamət yeni sabit kodla sənədləşdirilməlidir.
