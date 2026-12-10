# İlkin administrator hesabının təhlükəsiz yaradılması

İlkin admin hesabı açıq qeydiyyat API-si ilə yaradılmır. Bu əməliyyat yalnız serverdə, verilənlər bazası miqrasiyaları tətbiq edildikdən sonra, operatorun açıq şəkildə başladığı birdəfəlik CLI əmri ilə aparılır.

## Tələblər

- DATABASE_URL: hədəf PostgreSQL verilənlər bazasının bağlantısı.
- BOOTSTRAP_ADMIN_EMAIL: ilkin admin üçün e-poçt ünvanı.
- BOOTSTRAP_ADMIN_SECRET: ilkin admin şifrəsi; 16–128 simvol, unikal və güclü olmalıdır.

BOOTSTRAP_ADMIN_SECRET-i repozitoriyaya, shell tarixçəsinə, loglara və ya mesajlara yazmayın. Dəyəri yalnız serverin müvəqqəti mühitinə daxil edin.

## İcra

Backend qovluğunda, tətbiq asılılıqları quraşdırıldıqdan və Alembic miqrasiyaları uğurla tətbiq edildikdən sonra:

```sh
export BOOTSTRAP_ADMIN_EMAIL='admin@example.org'
read -r -s -p 'İlkin admin şifrəsi: ' BOOTSTRAP_ADMIN_SECRET
printf '\n'
export BOOTSTRAP_ADMIN_SECRET
python -m app.bootstrap_admin
unset BOOTSTRAP_ADMIN_SECRET
```

DATABASE_URL artıq server mühitində təyin edilməlidir. Şifrə sorğu zamanı ekranda göstərilmir.

## Təhlükəsizlik davranışı

- Heç bir HTTP endpoint yaratmır və tətbiq startında avtomatik işləmir.
- Mövcud admin varsa, ikinci admin yaradılmasını rədd edir.
- E-poçt artıq başqa hesabda istifadə olunursa, həmin hesabı admin roluna yüksəltmir.
- PostgreSQL advisory transaction lock paralel bootstrap cəhdlərini seriallaşdırır.
- Şifrə Argon2id ilə hash edilir; açıq mətn saxlanmır.
- İlkin admin hesabı e-poçt təsdiqli yaradılır, çünki bu, açıq qeydiyyat deyil, server operatorunun nəzarətli ilkin quraşdırmasıdır.
- Əmr cəhdi bitdikdə BOOTSTRAP_ADMIN_SECRET cari prosesin mühitindən silinir.
- Əmr uğursuz olarsa, xətanın səbəbini araşdırın; admin hesabını əl ilə DB-də yaratmayın və açıq qeydiyyat məhdudiyyətini dəyişməyin.

## Yoxlama

CI testləri aşağıdakıları yoxlayır:
- ilk admin uğurla yaradılır;
- şifrə Argon2id hash kimi saxlanır;
- ikinci admin yaradılması bloklanır;
- mövcud e-poçt hesabının rolu yüksəldilmir;
- zəif bootstrap şifrəsi rədd edilir.

Bu əmri yalnız nəzərdə tutulan production verilənlər bazasına qoşulduğunuzdan əmin olduqdan sonra icra edin. Bu sənəd əmri production-da avtomatik icra etmir.
