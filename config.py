import os

BASE_DIR = os.path.dirname(__file__)
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)

# DB 파일은 instance/ 아래로 (저장소에 커밋되지 않게)
SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(INSTANCE_DIR, "pybo.db")
SQLALCHEMY_TRACK_MODIFICATIONS = False

# ✅ 운영에서는 반드시 환경변수로 주입하기:
#   Linux:  export NODE_SECRET_KEY="..."
#   Windows(PowerShell):  $env:NODE_SECRET_KEY="..."
SECRET_KEY = os.getenv("NODE_SECRET_KEY", "dev")


# ===== Magic link (이메일 로그인/회원가입) =====
MAGIC_LINK_SALT = os.getenv("NODE_MAGIC_LINK_SALT", "node-magic-link")
MAGIC_LINK_MAX_AGE = int(os.getenv("NODE_MAGIC_LINK_MAX_AGE", "86400"))  # seconds (기본 24h)

# ===== 이메일 발송(선택) =====
# 설정이 없으면, 개발 편의를 위해 링크를 화면(플래시)과 콘솔에 출력합니다.
MAIL_HOST = os.getenv("NODE_MAIL_HOST", "")
MAIL_PORT = int(os.getenv("NODE_MAIL_PORT", "587"))
MAIL_USERNAME = os.getenv("NODE_MAIL_USERNAME", "")
MAIL_PASSWORD = os.getenv("NODE_MAIL_PASSWORD", "")
MAIL_USE_TLS = os.getenv("NODE_MAIL_USE_TLS", "1") == "1"
MAIL_FROM = os.getenv("NODE_MAIL_FROM", MAIL_USERNAME or "no-reply@node.local")
