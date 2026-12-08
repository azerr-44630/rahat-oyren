"""Potential Rahat Öyrən AI capabilities discovered for future evaluation.

This registry is a planning inventory, not a statement that these features are built.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class AIOpportunity:
    code: str
    title: str
    problem: str
    potential_value: str
    prerequisite: str
    priority: str
    status: str = "research"


OPPORTUNITIES = (
    AIOpportunity("RO-SKILL-GRAPH-001", "Bilik və bacarıq qrafı",
        "Mövzuların ilkin bilik və bacarıq asılılıqları",
        "Şagird əvvəlki anlayışı bilmədən yeni mövzuda ilişəndə boşluğu görmək",
        "Təsdiqlənmiş kurikulum xəritəsi və müəllim yoxlaması", "high"),
    AIOpportunity("RO-SPACED-RECALL-001", "Aralıqlı təkrar və yaddaş möhkəmləndirmə",
        "Öyrənilmiş bilik zamanla unudula bilər",
        "Uyğun vaxtda qısa təkrar və yaddaş yoxlaması",
        "Etibarlı mənimsəmə siqnalları və təkrar planlayıcısı", "high"),
    AIOpportunity("RO-LEARNING-EVIDENCE-001", "Yoxlanmış öyrənmə sübutu",
        "Şagirdin mövzunu gördüyünü və ya anladığını deməsi mənimsəməni təsdiqləmir",
        "Müstəqil bacarığı etibarlı yoxlama və müəllim təsdiqi ilə yaddaşa əlavə etmək",
        "Müəllim və qiymətləndirmə mənbəyindən gələn etibarlı nəticə; self-report mastery sayılmır", "high"),
    AIOpportunity("RO-MISCONCEPTION-001", "Yanlış təsəvvür kataloqu",
        "Eyni səhv müxtəlif anlayış boşluqlarından yarana bilər",
        "Səhv cavabı təkrar izah və məqsədli məşqlə əlaqələndirmək",
        "Müəllim tərəfindən yoxlanmış səhv taksonomiyası", "high"),
    AIOpportunity("RO-TEACHER-COPILOT-001", "Müəllim üçün dərs köməkçisi",
        "Dərs hazırlığı, material və təkrar tapşırıqlar vaxt aparır",
        "Müəllimin təsdiqlədiyi materialdan dərs planı və variantlar",
        "Müəllim təsdiqi, kurikulum uyğunluğu, audit", "high"),
    AIOpportunity("RO-CURRICULUM-VERSION-001", "Kurikulum versiya xəritəsi",
        "Tədris məzmunu və proqram yenilənə bilər",
        "Hər tapşırığın sinif, fənn, standart və versiya ilə izlənməsi",
        "Rəsmi və hüquqi istifadəyə uyğun məzmun mənbələri", "high"),
    AIOpportunity("RO-VOICE-ACCESS-001", "Səsli və əlçatan öyrənmə",
        "Oxu çətinliyi, kiçik ekran və əlçatanlıq ehtiyacları",
        "Mətn-səs və səs-mətn vasitəsilə alternativ giriş",
        "Valideyn razılığı, səs məlumatı üçün ayrıca məxfilik dizaynı", "medium"),
    AIOpportunity("RO-VISUAL-EXPLAIN-001", "Vizual izah və diaqram mühərriki",
        "Bəzi anlayışları yalnız mətnlə anlamaq çətindir",
        "Mövzuya uyğun sxem, qrafik və addımlı vizual izah",
        "Riyazi düzgünlük və müəllim yoxlaması", "medium"),
    AIOpportunity("RO-LOW-CONNECTIVITY-001", "Zəif internetə davamlı tədris",
        "Mobil internet və cihaz imkanları bərabər deyil",
        "Yüngül interfeys, qaralama saxlanması, sinxronizasiya",
        "Offline konflikt həlli və təhlükəsiz lokal saxlama", "high"),
    AIOpportunity("RO-AI-EVAL-001", "Davamlı AI keyfiyyət sınaqları",
        "Model versiyası dəyişdikdə izah keyfiyyəti dəyişə bilər",
        "Riyazi, pedaqoji, qərəz və təhlükəsizlik testləri",
        "Qızıl test dəsti, müəllim qiymətləndirməsi, release gate", "critical"),
    AIOpportunity("RO-PRIVACY-CONTROL-001", "Şəffaf yaddaş və məlumat nəzarəti",
        "Uşaq və valideyn saxlanılan öyrənmə məlumatını anlamalıdır",
        "Baxış, düzəliş, ixrac və silinmə nəzarəti",
        "Hüquqi rəy, saxlanma müddəti və valideyn razılığı", "critical"),
    AIOpportunity("RO-CLASS-INSIGHTS-001", "Sinif üzrə anonim öyrənmə siqnalları",
        "Müəllim sinifdə ümumi çətinlikləri gec görə bilər",
        "Fərdləri sıralamadan ümumi mövzu boşluqlarını göstərmək",
        "Minimum qrup ölçüsü, anonimləşdirmə və RBAC", "medium"),
    AIOpportunity("RO-AI-INCIDENT-001", "AI hadisə və geri qaytarma mexanizmi",
        "Zərərli və ya səhv AI davranışı aşkarlanmalıdır",
        "Hadisə qeydi, feature flag, model/prompt versiyasına rollback",
        "Monitorinq, məsul şəxs və sınaq proseduru", "critical"),
)


def list_ai_opportunities() -> list[dict[str, str]]:
    return [asdict(item) for item in OPPORTUNITIES]
