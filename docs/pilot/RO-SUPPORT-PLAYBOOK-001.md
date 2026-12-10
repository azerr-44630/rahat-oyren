# RO-SUPPORT-PLAYBOOK-001 — Pilot dəstəyi və geribildirim

**Versiya:** 0.1  
**Status:** Sınaq üçün; məsul şəxslər və əlaqə kanalları doldurulmalıdır

## 1. Geribildirim prinsipi

- Problemi mümkün qədər konkret addımlarla təsvir edin.
- Şagird adı, e-poçt, cavab mətni, token, şifrə və ekran görüntüsündə şəxsi məlumat göndərməyin.
- Xəta nümunəsi lazımdırsa, sintetik hesab və sintetik cavabla təkrar yaradın.
- Müəllim və şagirdlərə görə reytinq və ya cəza tətbiq edilmir.

## 2. Prioritet

- **P0:** uşaq təhlükəsizliyi, məlumat sızması, icazəsiz hesab girişi — sınağı dərhal dayandırın və məsul şəxsə zəng edin.
- **P1:** tapşırıq/qiymət məlumatının səhv görünməsi, siniflərarası məlumat, əsas funksiyanın geniş dayanması — yeni məlumat daxil etməyi dayandırın.
- **P2:** tək istifadəçidə funksional xəta, mobil görünüş, e-poçt gecikməsi — addımları qeyd edin və dəstəyə bildirin.
- **P3:** təklif və vizual düzəliş — geribildirim siyahısına əlavə edin.

## 3. Xəta hesabatı şablonu

- Tarix və saat:
- Rol: admin / direktor / müəllim / şagird:
- Sınaq mühiti: local / staging:
- İstifadə olunan sintetik test ID-si:
- Problemə gətirən addımlar:
- Gözlənilən nəticə:
- Faktiki nəticə:
- Təkrarlanma tezliyi:
- Təsir səviyyəsi:
- Şəxsi məlumat daxil edilmədiyinə dair yoxlama:

## 4. Müəllim üçün qısa sorğu

1. Tapşırıq yaratmaq nə qədər aydın idi?
2. Şagird təhvillərini tapmaq və yoxlamaq asan oldumu?
3. Rəy və bal daxil etmək üçün nə qədər vaxt sərf olundu?
4. Hansı addım lazımsız vaxt aldı?
5. Platformada hansı funksiya çıxarılmalı və ya dəyişdirilməlidir?
6. Bu workflow-u növbəti həftə yenidən istifadə etmək istərdinizmi?

## 5. Dayandırma və eskalasiya

- P0/P1 hadisəsində sınaq dayandırılır.
- Məsul şəxs, məktəb əlaqələndiricisi və layihə sahibi məlumatlandırılır.
- Uşaq məlumatı əlavə kanallarda kopyalanmır.
- Bərpa yalnız kök səbəb, düzəliş və test sübutu olduqda təsdiqlənir.
- Canlı pilot başlamazdan əvvəl məsul şəxslərin adları, əlaqə kanalları və iş saatlarından kənar eskalasiya yolu doldurulmalıdır.
