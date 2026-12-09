# E-poçt təsdiqi və şifrə bərpası

Bu axınlar SMTP üzərindən məktub göndərir. Heç bir SMTP şifrəsi repozitoriyaya yazılmamalıdır.

## Backend mühit dəyişənləri

Render backend xidmətində Environment bölməsinə aşağıdakı dəyişənləri əlavə edin:

| Dəyişən | Nümunə / izah |
|---|---|
| `SMTP_HOST` | E-poçt provayderinin SMTP serveri |
| `SMTP_PORT` | `587` (STARTTLS) |
| `SMTP_USERNAME` | Provayderin SMTP istifadəçi adı |
| `SMTP_PASSWORD` | Provayderin SMTP şifrəsi — yalnız Render Secret |
| `SMTP_FROM_EMAIL` | Təsdiqlənmiş göndərən ünvanı |
| `SMTP_STARTTLS` | `true` |
| `FRONTEND_BASE_URL` | İstifadəçilərin açdığı frontend-in tam HTTPS ünvanı |

Provayderin SMTP hostu, istifadəçi adı və göndərən ünvanı həmin provayderin verdiyi dəyərlər olmalıdır. Yuxarıdakı `587` yalnız STARTTLS dəstəkləyən provayderlər üçün standart nümunədir.

## Token qaydaları

- E-poçt təsdiq linki 24 saat etibarlıdır.
- Şifrə bərpa linki 60 dəqiqə etibarlıdır.
- Tokenlər bazada açıq mətnlə deyil, SHA-256 həş kimi saxlanılır.
- Token bir dəfə istifadə edilə bilər; yeni link əvvəlki aktiv linki etibarsız edir.
- Mövcud hesablar miqrasiyada təsdiqlənmiş saxlanılır; yeni açıq qeydiyyat hesabları təsdiq tələb edir.

## Canlı mühitə buraxılışdan əvvəl

1. SMTP provayderi və göndərən ünvanı təsdiqlənməlidir.
2. Render-də dəyişənlər əlavə olunmalıdır.
3. Alembic miqrasiyası tətbiq olunmalıdır.
4. Real e-poçt ünvanı ilə qeydiyyat, təsdiq, şifrə bərpası və vaxtı bitmiş link sınaqları aparılmalıdır.
5. Auth endpointləri üçün DB-də atomik limitlər tətbiq olunur: qeydiyyat 30/1 saat qlobal və 4/15 dəqiqə e-poçt üzrə; giriş 12/15 dəqiqə normallaşdırılmış e-poçt üzrə; təsdiq/şifrə məktubları 60/10 dəqiqə qlobal və 3/15 dəqiqə e-poçt üzrə; token yoxlamaları 300/10 dəqiqə qlobal və 10/15 dəqiqə token üzrə.
6. IP əsaslı limit hələ tətbiq edilmir: Render reverse-proxy IP diapazonları təsdiqlənmədən X-Forwarded-For başlığına etibar etmək təhlükəsiz deyil. Bu limitlər serverdə paylaşılmış PostgreSQL sayğaclarından istifadə edir.
