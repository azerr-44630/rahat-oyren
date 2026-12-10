from email.message import EmailMessage
from html import escape
import os
import smtplib
import ssl
from urllib.parse import urlencode


def send_auth_email(kind: str, recipient: str, display_name: str, raw_token: str) -> None:
    """Send a one-time authentication link through configured SMTP STARTTLS."""
    smtp_host = (os.getenv("SMTP_HOST") or "").strip()
    from_email = (os.getenv("SMTP_FROM_EMAIL") or "").strip()
    frontend_url = (os.getenv("FRONTEND_BASE_URL") or "").strip().rstrip("/")
    if not smtp_host or not from_email or not frontend_url:
        raise RuntimeError(
            "SMTP_HOST, SMTP_FROM_EMAIL və FRONTEND_BASE_URL konfiqurasiya edilməyib"
        )

    if kind == "email_verification":
        subject = "Rahat Öyrən — e-poçt ünvanını təsdiqlə"
        query = urlencode({"verify_token": raw_token})
        action = "E-poçt ünvanını təsdiqlə"
        explanation = "Qeydiyyatı tamamlamaq üçün aşağıdakı keçiddən istifadə et."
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
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = from_email
    message["To"] = recipient
    message.set_content(
        f"Salam, {display_name or 'İstifadəçi'}. {explanation}\n\n{link}\n\n"
        "Əgər bu əməliyyatı sən başlamamısansa, bu məktubu nəzərə alma."
    )
    message.add_alternative(
        f"<p>Salam, {safe_name}.</p><p>{explanation}</p>"
        f'<p><a href="{escape(link, quote=True)}">{action}</a></p>'
        "<p>Əgər bu əməliyyatı sən başlamamısansa, bu məktubu nəzərə alma.</p>",
        subtype="html",
    )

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
