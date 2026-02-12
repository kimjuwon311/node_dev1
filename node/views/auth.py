from flask import Blueprint, url_for, render_template, flash, request, session, g
from werkzeug.utils import redirect
from werkzeug.datastructures import MultiDict

from ..extensions import db
from node.forms import EmailRequestForm, SignupCompleteForm
from node.models import User
from node.utils import make_magic_token, parse_magic_token, send_magic_email

import functools

bp = Blueprint('auth', __name__, url_prefix='/auth')


def _login_user(user: User):
    session.clear()
    session['user_id'] = user.id


def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for('auth.login_page', next=request.path))
        return view(**kwargs)
    return wrapped_view


@bp.get('/login/')
def login_page():
    # (fallback) 별도 로그인 페이지 — 기본은 모달을 사용하지만, 직접 접근도 가능
    form = EmailRequestForm()
    return render_template('auth/login_page.html', form=form)


@bp.post('/email/login')
def request_login_link():
    form = EmailRequestForm()
    if not form.validate_on_submit():
        flash("이메일을 확인해주세요.")
        return redirect(request.referrer or url_for('main.index'))

    email = (form.email.data or "").strip().lower()
    user = User.query.filter_by(email=email).first()

    # 로그인 요청인데 계정이 없다면: velog처럼 "회원가입 링크"를 보내는 UX도 가능하지만,
    # 여기서는 '회원가입 탭'을 유도하는 방향으로 안내.
    if not user:
        flash("해당 이메일로 가입된 계정이 없어요. 회원가입을 진행해주세요.")
        return redirect(request.referrer or url_for('main.index'))

    next_url = request.args.get("next") or request.form.get("next")
    token = make_magic_token(email, "login", next_url=next_url)
    link = url_for("auth.continue_with_token", token=token, _external=True)

    subject = "[node] 로그인 링크"
    body = f"""안녕하세요! 아래 링크를 클릭하면 로그인됩니다.

{link}

이 링크는 24시간 동안 유효합니다.
본인이 요청하지 않았다면 이 메일을 무시하세요.
"""

    sent = send_magic_email(email, subject, body)
    # SMTP 설정이 없으면 개발용으로 링크를 노출
    if not sent:
        flash(f"로그인 링크(개발용): {link}")
        print("[DEV] login link:", link)
    else:
        flash("로그인 링크를 이메일로 보냈어요.")
    return redirect(request.referrer or url_for('main.index'))


@bp.post('/email/signup')
def request_signup_link():
    form = EmailRequestForm()
    if not form.validate_on_submit():
        flash("이메일을 확인해주세요.")
        return redirect(request.referrer or url_for('main.index'))

    email = (form.email.data or "").strip().lower()
    user = User.query.filter_by(email=email).first()

    # 이미 계정이 있으면: "회원가입 링크" 대신 로그인 링크를 보냄 (velog 방식)
    mode = "login" if user else "signup"

    next_url = request.args.get("next") or request.form.get("next")
    token = make_magic_token(email, mode, next_url=next_url)
    link = url_for("auth.continue_with_token", token=token, _external=True)

    if mode == "login":
        subject = "[node] 로그인 링크"
        body = f"""이미 이 이메일로 가입된 계정이 있어요.
아래 링크를 클릭하면 로그인됩니다.

{link}

이 링크는 24시간 동안 유효합니다.
"""
    else:
        subject = "[node] 회원가입 계속하기"
        body = f"""안녕하세요! 회원가입을 계속하려면 아래 링크를 클릭하세요.

{link}

이 링크는 24시간 동안 유효합니다.
본인이 요청하지 않았다면 이 메일을 무시하세요.
"""

    sent = send_magic_email(email, subject, body)
    if not sent:
        flash(f"{'로그인' if mode=='login' else '회원가입'} 링크(개발용): {link}")
        print("[DEV] magic link:", link)
    else:
        flash(f"{'로그인' if mode=='login' else '회원가입'} 링크를 이메일로 보냈어요.")
    return redirect(request.referrer or url_for('main.index'))


# ===============
# Velog-style modal API (AJAX)
# - The classic form routes above do redirects + flash.
# - The modal UX uses JSON endpoints so we can show a message inside the modal
#   without navigating away.
# ===============


def _validate_email_from_json():
    """Validate email from JSON payload using the same WTForms validators.

    Returns (email, error_message). If valid, error_message is None.
    """
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    form = EmailRequestForm(formdata=MultiDict({"email": email}))
    if not form.validate():
        # unify message (avoid leaking validator internals)
        return None, "이메일을 확인해주세요."
    return email, None


@bp.post('/api/email/login')
def api_request_login_link():
    email, err = _validate_email_from_json()
    if err:
        return {"ok": False, "message": err}, 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return {"ok": False, "message": "해당 이메일로 가입된 계정이 없어요. 회원가입을 진행해주세요."}, 404

    payload = request.get_json(silent=True) or {}
    next_url = payload.get("next")
    token = make_magic_token(email, "login", next_url=next_url)
    link = url_for("auth.continue_with_token", token=token, _external=True)

    subject = "[node] 로그인 링크"
    body = f"""안녕하세요! 아래 링크를 클릭하면 로그인됩니다.

{link}

이 링크는 24시간 동안 유효합니다.
본인이 요청하지 않았다면 이 메일을 무시하세요.
"""

    sent = send_magic_email(email, subject, body)
    if not sent:
        # dev mode: surface the link
        return {"ok": True, "message": "SMTP 설정이 없어 개발용 링크를 표시합니다.", "dev_link": link}
    return {"ok": True, "message": "로그인 링크를 이메일로 보냈어요."}


@bp.post('/api/email/signup')
def api_request_signup_link():
    email, err = _validate_email_from_json()
    if err:
        return {"ok": False, "message": err}, 400

    user = User.query.filter_by(email=email).first()
    mode = "login" if user else "signup"

    payload = request.get_json(silent=True) or {}
    next_url = payload.get("next")
    token = make_magic_token(email, mode, next_url=next_url)
    link = url_for("auth.continue_with_token", token=token, _external=True)

    if mode == "login":
        subject = "[node] 로그인 링크"
        body = f"""이미 이 이메일로 가입된 계정이 있어요.
아래 링크를 클릭하면 로그인됩니다.

{link}

이 링크는 24시간 동안 유효합니다.
"""
    else:
        subject = "[node] 회원가입 계속하기"
        body = f"""안녕하세요! 회원가입을 계속하려면 아래 링크를 클릭하세요.

{link}

이 링크는 24시간 동안 유효합니다.
본인이 요청하지 않았다면 이 메일을 무시하세요.
"""

    sent = send_magic_email(email, subject, body)
    if not sent:
        return {
            "ok": True,
            "message": "SMTP 설정이 없어 개발용 링크를 표시합니다.",
            "mode": mode,
            "dev_link": link,
        }

    return {
        "ok": True,
        "mode": mode,
        "message": ("이미 가입된 이메일이라 로그인 링크를 보냈어요." if mode == "login" else "회원가입 링크를 이메일로 보냈어요."),
    }


@bp.route('/continue/<token>', methods=('GET', 'POST'))
def continue_with_token(token):
    data = parse_magic_token(token)
    if not data:
        flash("링크가 유효하지 않거나 만료되었습니다.")
        return redirect(url_for('main.index'))

    email = data["email"]
    mode = data["mode"]

    if mode == "login":
        user = User.query.filter_by(email=email).first()
        if not user:
            flash("해당 이메일로 가입된 계정이 없어요. 회원가입을 진행해주세요.")
            return redirect(url_for('main.index'))
        _login_user(user)
        flash("로그인되었습니다.")
        next_url = data.get("next")
        if isinstance(next_url, str) and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(url_for('main.index'))

    # mode == "signup"
    form = SignupCompleteForm()
    if request.method == "POST" and form.validate_on_submit():
        # 이메일은 링크로 확정되었으므로 사용자 입력으로 바꾸지 않음
        # 프로필 이름(username)은 중복 허용
        handle = (form.handle.data or "").strip().lower()

        # (이중 안전) 이메일/핸들 중복 체크 + DB 예외 대비
        if User.query.filter_by(email=email).first():
            # 이미 가입되어 있으면 로그인 처리
            user = User.query.filter_by(email=email).first()
            _login_user(user)
            flash("이미 가입된 이메일이라 로그인했습니다.")
            return redirect(url_for('main.index'))

        if User.query.filter_by(handle=handle).first():
            flash("이미 사용 중인 사용자 ID(핸들)입니다.")
            return render_template('auth/signup_complete.html', form=form, email=email)

        user = User(
            username=(form.username.data or "").strip(),
            handle=handle,
            email=email,
            password=None,  # magic link 기반
        )
        db.session.add(user)
        db.session.commit()
        _login_user(user)
        flash("가입이 완료되었습니다!")
        next_url = data.get("next")
        if isinstance(next_url, str) and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(url_for('main.index'))

    return render_template('auth/signup_complete.html', form=form, email=email)


@bp.route('/logout/')
def logout():
    session.clear()
    return redirect(url_for('main.index'))


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = User.query.get(user_id)
