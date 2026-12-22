# RO-LEARNING-RECALL-002 — Təkrar cəhdlərinin saxlanması

**Status:** verilənlər bazası modeli və miqrasiya prototipi  
**Asılılıq:** PR #68 — aktiv xatırlama intervalının hesablanması  
**Əhatə:** yalnız server məlumat modeli; API və istifadəçi interfeysi daxil deyil

## Məlumat modeli

`rahat_ai_recall_attempts` cədvəli hər təkrar cəhdini ayrıca sətir kimi saxlayır. Ən son cəhd həmin şagird/mövzu üçün cari interval və növbəti təkrar vaxtını müəyyən etmək üçün istifadə oluna bilər.

Saxlanılan sahələr:
- şagirdin daxili ID-si;
- fənn və mövzu kodu;
- varsa, mənbə tapşırığın ID-si;
- şagirdin seçdiyi Again/Hard/Good/Easy qiyməti;
- hesablanmış interval və ardıcıl uğur sayı;
- server tərəfindən təsdiqlənmiş düzgünlük üçün ayrıca, nullable sahə;
- cəhd vaxtı və növbəti təkrar vaxtı.

Xam cavab mətni, söhbət tarixçəsi, emosional etiket və davranış profili saxlanmır.

## Təhlükəsizlik və məxfilik

- Şagird silindikdə onun təkrar qeydləri FK cascade ilə silinir.
- Mənbə tapşırıq silindikdə cəhd tarixçəsi saxlanır, yalnız tapşırıq bağlantısı NULL olur.
- `verified_correct` şagirdin özünün təyin etdiyi qiymət deyil; gələcək API yalnız serverin qiymətləndirmə nəticəsindən doldurmalıdır.
- Cədvəl cəhd tarixçəsi kimi nəzərdə tutulub; gələcək endpoint-lər mövcud cəhdləri dəyişməməli və silməməlidir.
- Saxlanma müddəti hələ müəyyən edilməyib. İstifadəyə açılmazdan əvvəl məktəb/valideyn məlumatlandırması, ixrac və silinmə qaydaları müəyyən edilməlidir.

## Hələ edilməyənlər

1. Şagird üçün təkrar API-si və due-list endpoint-i.
2. Şagirdin yalnız öz qeydlərini görməsini təmin edən endpoint səviyyəli RBAC.
3. Müəllimin yalnız səlahiyyətli sinif/təşkilat daxilində baxışı.
4. Cəhd yaratma əməliyyatının audit qeydi və rate limit.
5. Tapşırıq cavabının server tərəfindən yoxlanması.
6. Saxlanma müddəti, məlumat ixracı və silinmə axını.
7. Real PostgreSQL miqrasiya sınağı və CI təsdiqi.

Bu PR təkbaşına şagirdə görünən funksiya yaratmır. API inteqrasiyası və RBAC olmadan bu cədvəl production funksiyası kimi təqdim edilməməlidir.
