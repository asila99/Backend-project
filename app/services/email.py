import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)

OTP_SUBJECT = "Код для входа"

OTP_TEXT_TEMPLATE = """Ваш код для входа: {otp}

Код действует {ttl} мин.
Если вы не запрашивали код, просто проигнорируйте это письмо.
"""

OTP_HTML_TEMPLATE = """\
<p>Ваш код для входа:</p>
<p style="font-size: 24px; font-weight: bold; letter-spacing: 4px;">{otp}</p>
<p>Код действует {ttl} мин.</p>
<p style="color: #888;">Если вы не запрашивали код, просто проигнорируйте это письмо.</p>
"""

NOTIFICATION_TEMPLATES = {
    "POST_LIKE": ("Новый лайк", "{actor} оценил(а) вашу публикацию «{post}»."),
    "POST_COMMENT": ("Новый комментарий", "{actor} прокомментировал(а) вашу публикацию «{post}»."),
    "COMMENT_REPLY": ("Новый ответ", "{actor} ответил(а) на ваш комментарий к публикации «{post}»."),
    "NEW_SUBSCRIBER": ("Новый подписчик", "{actor} подписался(ась) на вас."),
}


class EmailSendError(Exception):
    pass


class TemporaryEmailError(EmailSendError):
    pass


def _is_temporary(error: Exception) -> bool:
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return all(400 <= code < 500 for code, _ in error.recipients.values())
    if isinstance(error, smtplib.SMTPResponseException):
        return 400 <= error.smtp_code < 500
    if isinstance(error, smtplib.SMTPServerDisconnected):
        return True
    if isinstance(error, smtplib.SMTPException):
        return False
    return isinstance(error, OSError)


def send_email(to: str, subject: str, text: str, html: str | None = None) -> None:
    if settings.test_mode:
        logger.info("[TEST_MODE] Письмо для %s: %s\n%s", to, subject, text)
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_user
    message["To"] = to
    message.set_content(text)
    if html is not None:
        message.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            context=ssl.create_default_context(),
            timeout=10,
        ) as smtp:
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, UnicodeEncodeError) as e:
        if _is_temporary(e):
            raise TemporaryEmailError(f"{type(e).__name__}: {e}") from e
        raise EmailSendError(f"{type(e).__name__}: {e}") from e


def send_otp_email(email: str, otp: str) -> None:
    ttl = settings.otp_ttl_minutes
    send_email(
        email,
        OTP_SUBJECT,
        OTP_TEXT_TEMPLATE.format(otp=otp, ttl=ttl),
        OTP_HTML_TEMPLATE.format(otp=otp, ttl=ttl),
    )


def send_notification_email(
    email: str, notification_type: str, actor: str, post_title: str | None
) -> None:
    subject, template = NOTIFICATION_TEMPLATES[notification_type]
    send_email(email, subject, template.format(actor=actor, post=post_title))
