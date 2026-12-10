# E-poçt təsdiqi, şifrə bərpası və müəllim dəvəti

Rahat Öyrən e-poçt axınları iki çatdırılma üsulunu dəstəkləyir:

- **SMTP STARTTLS** — standart və geriyə uyğun seçimdir. `EMAIL_PROVIDER` təyin edilmədikdə SMTP istifadə olunur.
- **Resend HTTPS API** — `EMAIL_PROVIDER=resend` olduqda istifadə olunur. HTTPS/443 üzərindən işlədiyinə görə SMTP çıxış portları məhdud olan Render Free kimi mühitlərdə alternativdir.

Heç bir e-poçt provayderinin şifrəsi və ya API açarı repozitoriyaya yazılmamalıdır.

## Ümumi dəyişənlər

Render backend xidmətinin Environment bölməsində:

| Dəyişən | İzah |
|---|---|
| `FRONTEND_BASE_URL` | İstifadəçilərin açdığı frontend-in tam HTTPS ünvanı |
| `EMAIL_FROM_ADDRESS` | Təsdiqlənmiş göndərən ünvanı; hər iki provayder üçün tövsiyə olunan ümumi parametr |

`EMAIL_FROM_ADDRESS` təyin edilmədikdə kod uyğun provayder üçün `RESEND_FROM_EMAIL` və ya `SMTP_FROM_EMAIL` parametrinə geri keçir.

## Seçim A — SMTP STARTTLS

`EMAIL_PROVIDER` parametrini boş saxlayın və ya `smtp` yazın.

| Dəyişən | Nümunə / izah |
|---|---|
| `SMTP_HOST` | E-poçt provayderinin SMTP serveri |
| `SMTP_PORT` | `587` (STARTTLS) |
| `SMTP_USERNAME` | Provayderin SMTP istifadəçi adı |
| `SMTP_PASSWORD` | Provayderin SMTP şifrəsi — yalnız Render Secret |
| `SMTP_FROM_EMAIL` | Təsdiqlənmiş göndərən ünvanı |
| `SMTP_STARTTLS` | `true` |

Provayderin SMTP hostu, istifadəçi adı və göndərən ünvanı həmin provayderin verdiyi dəyərlər olmalıdır. `587` yalnız STARTTLS dəstəkləyən provayderlər üçün standart nümunədir.

## Seçim B — Resend HTTPS API

Yalnız göndərən domeni Resend-də təsdiqləndikdən və API açarı yaradıldıqdan sonra staging mühitində aktivləşdirin.

| Dəyişən | İzah |
|---|---|
| `EMAIL_PROVIDER` | `resend` |
| `RESEND_API_KEY` | Resend API açarı — yalnız Render Secret |
| `EMAIL_FROM_ADDRESS` | Resend-də təsdiqlənmiş göndərən, məsələn `Rahat Öyrən <noreply@example.com>` |
| `FRONTEND_BASE_URL` | Frontend-in tam HTTPS ünvanı |

Alternativ olaraq göndərən ünvanı üçün `RESEND_FROM_EMAIL` istifadə oluna bilər. Resend seçildikdə SMTP parametrləri tələb olunmur. API açarı heç vaxt frontend dəyişəni (`VITE_*`) kimi saxlanmamalıdır.

Bu PR Resend provayderini production-da avtomatik aktivləşdirmir. Production-da aktivləşdirmə ayrıca yoxlama və konfiqurasiya qərarıdır.

## Token qaydaları

- E-poçt təsdiq linki 24 saat etibarlıdır.
- Şifrə bərpa linki 60 dəqiqə etibarlıdır.
- Tokenlər bazada açıq mətnlə deyil, SHA-256 həş kimi saxlanılır.
- Token bir dəfə istifadə edilə bilər; yeni link əvvəlki aktiv linki etibarsız edir.
- Mövcud hesablar miqrasiyada təsdiqlənmiş saxlanılır; yeni açıq qeydiyyat hesabları təsdiq tələb edir.

## Canlı mühitə buraxılışdan əvvəl

1. Seçilmiş provayder və göndərən ünvanı təsdiqlənməlidir.
2. Lazımi dəyişənlər backend xidmətində əlavə edilməlidir; API açarı/şifrə yalnız secret kimi saxlanmalıdır.
3. Alembic miqrasiyası tətbiq olunmalıdır.
4. Real e-poçt ünvanı ilə qeydiyyat, təsdiq, şifrə bərpası, müəllim dəvəti və vaxtı bitmiş link sınaqları aparılmalıdır.
5. Həm SMTP, həm də Resend üçün çatdırılma xətaları istifadəçiyə uğurlu göndəriş kimi göstərilməməlidir.
6. Auth endpointləri üçün DB-də atomik limitlər tətbiq olunur: qeydiyyat 30/1 saat qlobal və 4/15 dəqiqə e-poçt üzrə; giriş 600/10 dəqiqə qlobal və 12/15 dəqiqə normallaşdırılmış e-poçt üzrə; təsdiq/şifrə məktubları 60/10 dəqiqə qlobal və 3/15 dəqiqə e-poçt üzrə; token yoxlamaları 300/10 dəqiqə qlobal və 10/15 dəqiqə token üzrə.
7. IP əsaslı limit hələ tətbiq edilmir: Render reverse-proxy IP diapazonları təsdiqlənmədən X-Forwarded-For başlığına etibar etmək təhlükəsiz deyil. Bu limitlər serverdə paylaşılmış PostgreSQL sayğaclarından istifadə edir.
