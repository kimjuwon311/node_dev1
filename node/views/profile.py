from flask import Blueprint, render_template, request
from sqlalchemy import func

from ..extensions import db
from ..models import User, Post, Comment, Reaction

import os
import uuid
from flask import current_app, redirect, url_for, flash, g
from werkzeug.utils import secure_filename

from ..forms import ProfileEditForm
from .auth import login_required

bp = Blueprint("profile", __name__)  # url_prefix 없음


@bp.get("/@<string:handle>")
def profile_home(handle):
    user = User.query.filter_by(handle=handle).first_or_404()

    page = request.args.get("page", type=int, default=1)

    # 댓글 수
    comment_sq = (
        db.session.query(
            Comment.post_id.label("post_id"),
            func.count(Comment.id).label("comment_count")
        )
        .group_by(Comment.post_id)
        .subquery()
    )

    # 공감 수
    like_sq = (
        db.session.query(
            Reaction.post_id.label("post_id"),
            func.count(Reaction.id).label("like_count")
        )
        .group_by(Reaction.post_id)
        .subquery()
    )

    posts = (
        Post.query
        .filter(Post.user_id == user.id)
        .outerjoin(comment_sq, comment_sq.c.post_id == Post.id)
        .outerjoin(like_sq, like_sq.c.post_id == Post.id)
        .add_columns(
            func.coalesce(comment_sq.c.comment_count, 0).label("comment_count"),
            func.coalesce(like_sq.c.like_count, 0).label("like_count"),
        )
        .order_by(Post.create_date.desc())
        .paginate(page=page, per_page=10)
    )

    post_count = Post.query.filter_by(user_id=user.id).count()

    total_likes = (
        db.session.query(func.count(Reaction.id))
        .join(Post, Reaction.post_id == Post.id)
        .filter(Post.user_id == user.id)
        .scalar()
    )

    return render_template(
        "profile/detail.html",
        profile_user=user,
        posts=posts,
        post_count=post_count,
        total_likes=total_likes
    )



@bp.route("/settings/profile", methods=["GET", "POST"])
@login_required
def edit_profile():
    # obj=g.user 로 기존 값 자동 채움
    form = ProfileEditForm(obj=g.user)

    # validate_handle()에서 본인 제외 중복체크하려고 사용
    form._user_id = g.user.id

    if form.validate_on_submit():
        # handle
        g.user.handle = (form.handle.data or "").strip().lower()

        # profile name / bio
        g.user.username = (form.username.data or "").strip()
        g.user.bio = ((form.bio.data or "").strip() or None)

        # avatar upload (optional)
        f = form.avatar.data
        if f and getattr(f, "filename", ""):
            filename = secure_filename(f.filename)
            ext = os.path.splitext(filename)[1].lower()

            # 최소 확장자 체크
            if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
                flash("이미지는 jpg/png/webp만 업로드할 수 있습니다.")
                return render_template("profile/edit.html", form=form)

            new_name = f"{uuid.uuid4().hex}{ext}"
            upload_dir = os.path.join(current_app.root_path, "static", "avatars")
            os.makedirs(upload_dir, exist_ok=True)

            save_path = os.path.join(upload_dir, new_name)
            f.save(save_path)

            g.user.avatar_path = f"/static/avatars/{new_name}"

        db.session.commit()
        flash("프로필이 저장되었습니다.")
        return redirect(url_for("profile.profile_home", handle=g.user.handle))

    return render_template("profile/edit.html", form=form)
