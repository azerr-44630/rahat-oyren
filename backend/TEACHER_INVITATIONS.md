## Müəllim dəvətləri

- Məktəb direktoru və platform admini təşkilat daxilində müəllim dəvəti yarada bilər; müavin və müəllim bu əməliyyatı edə bilməz.
- Açıq qeydiyyat yenə də yalnız şagird hesabı yaradır. Müəllim hesabı yalnız təşkilat dəvəti ilə yaradılır və ya artıq mövcud təsdiqlənmiş müəllim hesabı təşkilata əlavə edilir.
- Yeni müəllim hesabı dəvət qəbul edilənədək e-poçt baxımından təsdiqlənməmiş qalır və daxil ola bilmir.
- Dəvət tokeni SHA-256 hash kimi saxlanılır, 60 dəqiqə etibarlıdır və bir dəfə istifadə olunur. Müəllim dəvət linkində öz şifrəsini təyin etdikdə e-poçt təsdiqlənir.
- Dəvət endpoint-i təşkilat üzrə saatda 10, e-poçt/təşkilat üzrə saatda 3 sorğu ilə məhdudlaşdırılır.
- SMTP göndərişi uğursuz olarsa, hesab və üzvlük gözləyən vəziyyətdə qalır; rəhbərlik dəvəti yenidən göndərə bilər. Hesab üçün əvvəlcədən bilinən şifrə yaradılmır.
