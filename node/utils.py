import re
import secrets
import string
import unicodedata
import secrets


def slugify(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return "post"

    norm = unicodedata.normalize("NFKD", text)
    ascii_text = norm.encode("ascii", "ignore").decode("ascii").lower()
    ascii_text = re.sub(r"[^a-z0-9\s-]", "", ascii_text)
    ascii_text = re.sub(r"[\s-]+", "-", ascii_text).strip("-")

    if ascii_text:
        return ascii_text

    # 한글 등 ASCII 변환이 안 되면 짧은 랜덤 토큰
    return f"p-{secrets.token_hex(3)}"  # 예: p-a3f91c


def generate_handle(length: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app

def _magic_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=current_app.config.get("MAGIC_LINK_SALT", "node-magic-link"))

def make_magic_token(email: str, mode: str, next_url: str | None = None) -> str:
    """mode: 'signup' | 'login'"""
    payload = {"email": (email or "").strip().lower(), "mode": mode, "next": next_url}
    return _magic_serializer().dumps(payload)

def parse_magic_token(token: str, max_age: int | None = None) -> dict | None:
    max_age = max_age or int(current_app.config.get("MAGIC_LINK_MAX_AGE", 86400))
    try:
        data = _magic_serializer().loads(token, max_age=max_age)
        if not isinstance(data, dict):
            return None
        if "email" not in data or "mode" not in data:
            return None
        data["email"] = (data["email"] or "").strip().lower()
        return data
    except (BadSignature, SignatureExpired):
        return None


def send_magic_email(to_email: str, subject: str, body: str) -> bool:
    """SMTP 설정이 있으면 발송하고, 없으면 False 반환."""
    host = current_app.config.get("MAIL_HOST") or ""
    username = current_app.config.get("MAIL_USERNAME") or ""
    password = current_app.config.get("MAIL_PASSWORD") or ""
    mail_from = current_app.config.get("MAIL_FROM") or username or "no-reply@node.local"
    port = int(current_app.config.get("MAIL_PORT", 587))
    use_tls = bool(current_app.config.get("MAIL_USE_TLS", True))

    if not host or not username or not password:
        return False

    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["From"] = mail_from
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=10) as s:
        if use_tls:
            s.starttls()
        s.login(username, password)
        s.send_message(msg)
    return True
