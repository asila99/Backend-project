import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger("uvicorn.error")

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


class EmailSendError(Exception):
    pass


def send_otp_email(email: str, otp: str) -> None:
    if settings.test_mode:
        logger.info("[TEST_MODE] OTP для %s: %s", email, otp)
        return

    message = EmailMessage()
    message["Subject"] = OTP_SUBJECT
    message["From"] = settings.smtp_user
    message["To"] = email
    message.set_content(OTP_TEXT_TEMPLATE.format(otp=otp, ttl=settings.otp_ttl_minutes))
    message.add_alternative(
        OTP_HTML_TEMPLATE.format(otp=otp, ttl=settings.otp_ttl_minutes), subtype="html"
    )

    try:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            context=ssl.create_default_context(),
            timeout=10,
        ) as smtp:
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError, UnicodeEncodeError) as e:
        logger.exception("Не удалось отправить письмо на %s", email)
        raise EmailSendError from e
