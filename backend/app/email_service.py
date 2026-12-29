from email.message import EmailMessage
from html import escape
import json
import os
import smtplib
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


RESEND_EMAILS_URL = "https://api.resend.com/emails"


def _send_with_resend(
    api_key: str,
    from_email: str,
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    payload = json.dumps(
        {
            "from": from_email,
            "to": [recipient],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        }
    ).encode("utf-8")
    request = Request(
        RESEND_EMAILS_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            if getattr(response, "status", 200) >= 300:
                raise RuntimeError(
                    f"Resend email API rejected the request (HTTP {response.status})"
                )
    except HTTPError as exc:
        raise RuntimeError(
            f"Resend email API rejected the request (HTTP {exc.code})"
        ) from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeError("Resend email API connection failed") from None


def send_auth_email(kind: str, recipient: str, display_name: str, raw_token: str) -> None:
    """Send an authentication link through SMTP or the Resend HTTPS API."""
    provider = (os.getenv("EMAIL_PROVIDER") or "smtp").strip().lower()
    if provider not in {"smtp", "resend"}:
        raise ValueError("EMAIL_PROVIDER yalnız 'smtp' və ya 'resend' ola bilər")

    if provider == "resend":
        from_email = (
            os.getenv("EMAIL_FROM_ADDRESS") or os.getenv("RESEND_FROM_EMAIL") or ""
        ).strip()
    else:
        from_email = (
            os.getenv("EMAIL_FROM_ADDRESS") or os.getenv("SMTP_FROM_EMAIL") or ""
        ).strip()

    frontend_url = (os.getenv("FRONTEND_BASE_URL") or "").strip().rstrip("/")
    if not from_email or not frontend_url:
        raise RuntimeError(
            "Göndərən ünvanı və FRONTEND_BASE_URL konfiqurasiya edilməyib"
        )

    if kind == "email_verification":
        subject = "Rahat Öyrən — e-poçt ünvanını təsdiqlə"
        query = urlencode({"verify_token": raw_token})
        action = "E-poçt ünvanını təsdiqlə"
        explanation = "E-poçt ünvanını təsdiqləmək və hesabın üçün şəxsi şifrə yaratmaq üçün aşağıdakı keçidi aç."
    elif kind == "password_reset":
        subject = "Rahat Öyrən — şifrəni yenilə"
        query = urlencode({"reset_token": raw_token})
        action = "Şifrəni yenilə"
        explanation = "Şifrəni yeniləmək üçün aşağıdakı keçiddən istifadə et."
    elif kind == "teacher_invitation":
        subject = "Rahat Öyrən — müəllim dəvəti"
        query = urlencode({"teacher_invite_token": raw_token})
        action = "Müəllim hesabını aktivləşdir"
        explanation = (
            "Məktəb rəhbərliyi səni Rahat Öyrənə müəllim kimi dəvət edib. "
            "Hesabını aktivləşdirmək üçün təhlükəsiz keçiddə şəxsi şifrəni təyin et."
        )
    else:
        raise ValueError("Naməlum e-poçt əməliyyatı")

    link = f"{frontend_url}/#{query}"
    safe_name = escape(display_name or "İstifadəçi")
    text_body = (
        f"Salam, {display_name or 'İstifadəçi'}. {explanation}\n\n{link}\n\n"
        "Əgər bu əməliyyatı sən başlamamısansa, bu məktubu nəzərə alma."
    )
    html_body = (
        f"<p>Salam, {safe_name}.</p><p>{explanation}</p>"
        f'<p><a href="{escape(link, quote=True)}">{action}</a></p>'
        "<p>Əgər bu əməliyyatı sən başlamamısansa, bu məktubu nəzərə alma.</p>"
    )

    if provider == "resend":
        api_key = (os.getenv("RESEND_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError("RESEND_API_KEY konfiqurasiya edilməyib")
        _send_with_resend(
            api_key, from_email, recipient, subject, text_body, html_body
        )
        return

    smtp_host = (os.getenv("SMTP_HOST") or "").strip()
    if not smtp_host:
        raise RuntimeError("SMTP_HOST konfiqurasiya edilməyib")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = from_email
    message["To"] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    port = int(os.getenv("SMTP_PORT", "587"))
    username = (os.getenv("SMTP_USERNAME") or "").strip()
    password = os.getenv("SMTP_PASSWORD") or ""
    use_starttls = (os.getenv("SMTP_STARTTLS") or "true").strip().lower() in {
        "1", "true", "yes", "on"
    }

    with smtplib.SMTP(smtp_host, port, timeout=15) as server:
        if use_starttls:
            server.starttls(context=ssl.create_default_context())
        if username:
            server.login(username, password)
        server.send_message(message)


def send_safeguarding_alert_email(
    kind: str,
    recipient: str,
    display_name: str,
) -> None:
    """Send a privacy-minimized alert; never include a learner's identity or messages."""
    subjects = {
        "new_referral": "Rahat Öyrən — yeni təhlükəsizlik müraciəti",
        "assignment": "Rahat Öyrən — sizə yeni müraciət təyin edilib",
        "escalation": "Rahat Öyrən — yönləndirmə tələb edən müraciət",
        "urgent": "Rahat Öyrən — təcili təhlükəsizlik bildirişi",
    }
    explanations = {
        "new_referral": (
            "Məktəbinizin psixoloq iş sahəsində yeni təhlükəsizlik müraciəti yaradılıb. "
            "Psixoloq otağı bölməsinə daxil olub sizə göstərilən yönləndirmə addımını yoxlayın."
        ),
        "assignment": (
            "Sizə yeni təhlükəsizlik müraciəti təyin edilib. "
            "Rahat Öyrən-də Psixoloq otağı bölməsinə daxil olub müraciəti qəbul edin."
        ),
        "escalation": (
            "Məktəbinizin anonim yönləndirmə növbəsində əlavə müdaxilə tələb edən müraciət var. "
            "Rahat Öyrən-də Psixoloq otağı bölməsinə daxil olub növbəni yoxlayın."
        ),
        "urgent": (
            "Məktəbinizdə təcili insan müdaxiləsi tələb edə bilən təhlükəsizlik siqnalı qeydə alınıb. "
            "Dərhal Rahat Öyrən-də Psixoloq otağı bölməsinə daxil olub yönləndirmə növbəsini yoxlayın."
        ),
    }
    if kind not in subjects:
        raise ValueError("Naməlum safeguarding bildiriş növü")

    provider = (os.getenv("EMAIL_PROVIDER") or "smtp").strip().lower()
    if provider not in {"smtp", "resend"}:
        raise ValueError("EMAIL_PROVIDER yalnız 'smtp' və ya 'resend' ola bilər")
    if provider == "resend":
        from_email = (
            os.getenv("EMAIL_FROM_ADDRESS") or os.getenv("RESEND_FROM_EMAIL") or ""
        ).strip()
    else:
        from_email = (
            os.getenv("EMAIL_FROM_ADDRESS") or os.getenv("SMTP_FROM_EMAIL") or ""
        ).strip()
    frontend_url = (os.getenv("FRONTEND_BASE_URL") or "").strip().rstrip("/")
    if not from_email or not frontend_url:
        raise RuntimeError("Safeguarding bildirişi üçün göndərən ünvanı və FRONTEND_BASE_URL tələb olunur")

    safe_name = escape(display_name or "Hörmətli əməkdaş")
    explanation = explanations[kind]
    text_body = (
        f"Salam, {display_name or 'Hörmətli əməkdaş'}. {explanation}\n\n"
        "Uşağın məxfiliyini qorumaq üçün bu e-poçtda şagirdin adı, mesajı, "
        "risk təfərrüatları və müraciət identifikatoru göstərilmir.\n\n"
        f"{frontend_url}\n\n"
        "Əgər bu bildiriş sizin vəzifənizə aid deyilsə, məktəb rəhbərliyi ilə əlaqə saxlayın."
    )
    html_body = (
        f"<p>Salam, {safe_name}.</p><p>{escape(explanation)}</p>"
        "<p>Uşağın məxfiliyini qorumaq üçün bu e-poçtda şagirdin adı, mesajı, "
        "risk təfərrüatları və müraciət identifikatoru göstərilmir.</p>"
        f'<p><a href="{escape(frontend_url, quote=True)}">Rahat Öyrən-i aç</a></p>'
        "<p>Əgər bu bildiriş sizin vəzifənizə aid deyilsə, məktəb rəhbərliyi ilə əlaqə saxlayın.</p>"
    )

    if provider == "resend":
        api_key = (os.getenv("RESEND_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError("RESEND_API_KEY konfiqurasiya edilməyib")
        _send_with_resend(
            api_key, from_email, recipient, subjects[kind], text_body, html_body
        )
        return

    smtp_host = (os.getenv("SMTP_HOST") or "").strip()
    if not smtp_host:
        raise RuntimeError("SMTP_HOST konfiqurasiya edilməyib")
    message = EmailMessage()
    message["Subject"] = subjects[kind]
    message["From"] = from_email
    message["To"] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = (os.getenv("SMTP_USERNAME") or "").strip()
    password = os.getenv("SMTP_PASSWORD") or ""
    use_starttls = (os.getenv("SMTP_STARTTLS") or "true").strip().lower() in {
        "1", "true", "yes", "on"
    }
    with smtplib.SMTP(smtp_host, port, timeout=15) as server:
        if use_starttls:
            server.starttls(context=ssl.create_default_context())
        if username:
            server.login(username, password)
        server.send_message(message)
