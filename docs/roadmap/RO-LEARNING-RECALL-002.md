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
- cəhd vaxtı və növbəti təkrar vaxtı.

Interval 1–3650 gün, ardıcıl uğur sayı 0–10000 aralığında DB səviyyəsində məhdudlaşdırılır. Mövzu və fənn kodları boş ola bilməz; növbəti təkrar vaxtı cəhd vaxtından əvvəl ola bilməz.

Xam cavab mətni, söhbət tarixçəsi, emosional etiket və davranış profili saxlanmır.

## Təhlükəsizlik və məxfilik

- Şagird silindikdə onun təkrar qeydləri FK cascade ilə silinir.
- Mənbə tapşırıq silindikdə cəhd tarixçəsi saxlanır, yalnız tapşırıq bağlantısı NULL olur.
- Hələlik cədvəldə `verified_correct` sahəsi yoxdur. Server yoxlaması və onun mənbə/provenance mexanizmi qurulmadan təsdiqlənmiş düzgünlük saxlanılmır.
- Cədvəl cəhd tarixçəsi kimi nəzərdə tutulub; gələcək endpoint-lər mövcud cəhdləri dəyişməməli və silməməlidir.
- Saxlanma müddəti hələ müəyyən edilməyib. İstifadəyə açılmazdan əvvəl məktəb/valideyn məlumatlandırması, ixrac və silinmə qaydaları müəyyən edilməlidir.
- DB məhdudiyyətləri etibarsız dəyərləri rədd edir; bu, API səviyyəsində autentifikasiya, RBAC və audit ehtiyacını əvəz etmir.

## Hələ edilməyənlər

1. Şagird üçün təkrar API-si və due-list endpoint-i.
2. Şagirdin yalnız öz qeydlərini görməsini təmin edən endpoint səviyyəli RBAC.
3. Müəllimin yalnız səlahiyyətli sinif/təşkilat daxilində baxışı.
4. Cəhd yaratma əməliyyatının audit qeydi və rate limit.
5. Tapşırıq cavabının server tərəfindən yoxlanması.
6. Saxlanma müddəti, məlumat ixracı və silinmə axını.
7. Server tərəfindən cavab yoxlaması və yoxlamanın mənbəyini izləyən sübut modeli.

Bu PR təkbaşına şagirdə görünən funksiya yaratmır. API inteqrasiyası və RBAC olmadan bu cədvəl production funksiyası kimi təqdim edilməməlidir.
