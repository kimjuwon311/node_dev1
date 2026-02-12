from datetime import datetime

import os
import uuid
import re

from flask import Blueprint, render_template, request, url_for, flash, current_app, g, redirect, jsonify
from werkzeug.utils import secure_filename
from sqlalchemy import func

from ..extensions import db
from ..models import Post, Comment, Reaction, User
from ..forms import PostForm, LikeForm
from .auth import login_required
from ..utils import slugify
from .public import _render_post_detail
from ..services.tag_service import set_post_tags



def normalize_tags(raw: str) -> str:
    """Normalize raw tag input like '#에세이,  ##물리' -> '에세이,물리'.

    - Strips leading # characters
    - Collapses internal whitespace
    - Removes empties and de-duplicates (case-insensitive) while keeping order
    """
    if not raw:
        return ""

    parts = []
    for t in raw.split(","):
        t = (t or "").strip()
        t = re.sub(r"^#+", "", t)          # leading #'s
        t = re.sub(r"\s+", " ", t).strip() # collapse whitespace
        if t:
            parts.append(t)

    seen = set()
    out = []
    for t in parts:
        key = t.casefold()
        if key not in seen:
            seen.add(key)
            out.append(t)

    return ",".join(out)


bp = Blueprint('post', __name__, url_prefix='/post')


@bp.route('/upload_image/', methods=('POST',))
@login_required
def upload_image():
    """Upload an inline image for the editor and return a static URL.

    Saves to: node/static/uploads/ (same as thumbnails)
    """
    f = request.files.get('file')
    if not f or not getattr(f, "filename", ""):
        return jsonify({"error": "no file"}), 400

    filename = secure_filename(f.filename)
    ext = os.path.splitext(filename)[1].lower()[:10]
    # Basic allow-list
    if ext not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
        return jsonify({"error": "unsupported"}), 400

    new_name = f"{uuid.uuid4().hex}{ext}"
    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, new_name)
    f.save(save_path)

    return jsonify({"url": f"/static/uploads/{new_name}"})


@bp.route('/list/')
def _list():
    page = request.args.get('page', type=int, default=1)
    kw = request.args.get('kw', type=str, default='')
    return redirect(url_for('main.index', page=page, kw=kw))




@bp.route('/detail/<int:post_id>/')
def detail(post_id):
    post = Post.query.get_or_404(post_id)

    # slug/handle이 혹시 비어있으면 여기서 자동 채움(한 번만)
    if not post.slug:
        post.slug = slugify(post.title)
        db.session.commit()

    if not post.user.handle:
        # handle도 비어있다면(기존유저) 여기서도 채워야 함
        # (원래는 가입 시 생성되지만, 예전 데이터면 비어있을 수 있음)
        from ..utils import generate_handle
        for _ in range(50):
            h = generate_handle(8)
            if not User.query.filter_by(handle=h).first():
                post.user.handle = h
                break
        db.session.commit()

    return redirect(url_for(
        'public.detail_slug',
        handle=post.user.handle,
        slug=post.slug,
        post_id=post.id
    ))




@bp.route('/create/', methods=('GET', 'POST'))
@login_required
def create():
    form = PostForm()
    if request.method == 'POST' and form.validate_on_submit():
        thumbnail_path = None

        # 썸네일 업로드(선택)
        f = form.thumbnail.data
        if f and getattr(f, "filename", ""):
            filename = secure_filename(f.filename)
            ext = os.path.splitext(filename)[1].lower()
            new_name = f"{uuid.uuid4().hex}{ext}"

            upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            save_path = os.path.join(upload_dir, new_name)
            f.save(save_path)

            thumbnail_path = f"/static/uploads/{new_name}"

        post = Post(
            title=form.title.data.strip(),
            content=form.content.data.strip(),
            thumbnail_path=thumbnail_path,
            create_date=datetime.utcnow(),
            user=g.user
        )
        post.slug = slugify(post.title)

        db.session.add(post)  # 먼저 세션에 올린 뒤
        set_post_tags(post, normalize_tags(form.tags.data))
        db.session.commit()

        return redirect(url_for(
            'public.detail_slug',
            handle=post.user.handle,
            slug=post.slug,
            post_id=post.id
        ))

    return render_template('post/form.html', form=form)


@bp.route('/edit/<int:post_id>/', methods=('GET', 'POST'))
@login_required
def edit(post_id):
    post = Post.query.get_or_404(post_id)

    # 작성자만 수정 가능
    if post.user != g.user:
        flash('수정 권한이 없습니다.')
        return redirect(url_for('post.detail', post_id=post.id))

    if request.method == 'POST':
        form = PostForm()
        if form.validate_on_submit():
            post.title = form.title.data.strip()
            post.content = form.content.data.strip()
            post.modify_date = datetime.utcnow()

            # slug 정책: "고정" 추천(링크 유지)
            # 제목 바뀔 때 slug도 바꾸고 싶으면 아래 한 줄 ON
            # post.slug = slugify(post.title)

            # 썸네일 교체(선택)
            f = form.thumbnail.data
            if f and getattr(f, "filename", ""):
                filename = secure_filename(f.filename)
                ext = os.path.splitext(filename)[1].lower()
                new_name = f"{uuid.uuid4().hex}{ext}"

                upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_dir, exist_ok=True)

                save_path = os.path.join(upload_dir, new_name)
                f.save(save_path)
                post.thumbnail_path = f"/static/uploads/{new_name}"

            set_post_tags(post, normalize_tags(form.tags.data))
            post.slug = slugify(post.title)
            db.session.commit()

            return redirect(url_for(
                'public.detail_slug',
                handle=post.user.handle,
                slug=post.slug,
                post_id=post.id
            ))
    else:
        form = PostForm(obj=post)
        form.tags.data = ", ".join([t.name for t in post.tags])


    return render_template('post/form.html', form=form, is_edit=True, post=post)


@bp.route('/delete/<int:post_id>/')
@login_required
def delete(post_id):
    post = Post.query.get_or_404(post_id)

    if post.user_id != g.user.id:
        flash('삭제 권한이 없습니다.')
        return redirect(url_for('post.detail', post_id=post.id))

    db.session.delete(post)
    db.session.commit()
    flash('삭제되었습니다.')
    return redirect(url_for('post._list'))


@bp.route('/mine/')
@login_required
def mine():
    page = request.args.get('page', type=int, default=1)

    comment_sq = (
        db.session.query(
            Comment.post_id.label('post_id'),
            func.count(Comment.id).label('comment_count')
        )
        .group_by(Comment.post_id)
        .subquery()
    )

    like_sq = (
        db.session.query(
            Reaction.post_id.label('post_id'),
            func.count(Reaction.id).label('like_count')
        )
        .group_by(Reaction.post_id)
        .subquery()
    )

    post_list = (
        Post.query
        .filter(Post.user_id == g.user.id)
        .outerjoin(comment_sq, comment_sq.c.post_id == Post.id)
        .outerjoin(like_sq, like_sq.c.post_id == Post.id)
        .add_columns(
            func.coalesce(comment_sq.c.comment_count, 0).label('comment_count'),
            func.coalesce(like_sq.c.like_count, 0).label('like_count'),
        )
        .order_by(Post.create_date.desc())
        .paginate(page=page, per_page=10)
    )

    return render_template('post/mine.html', post_list=post_list)


@bp.route('/like/<int:post_id>/', methods=('POST',))
@login_required
def toggle_like(post_id):
    post = Post.query.get_or_404(post_id)

    existing = Reaction.query.filter_by(post_id=post.id, user_id=g.user.id).first()

    if existing:
        db.session.delete(existing)
    else:
        db.session.add(Reaction(post_id=post.id, user_id=g.user.id))
    db.session.commit()

    next_url = request.form.get('next') or url_for(
        'public.detail_slug',
        handle=post.user.handle,
        slug=post.slug,
        post_id=post.id
    )
    return redirect(next_url)
