from flask import Blueprint, render_template, request
from sqlalchemy import func

from ..extensions import db
from ..models import Post, Comment, Reaction, Tag, User

bp = Blueprint('main', __name__, url_prefix='/')


@bp.route('/hello')
def hello_pybo():
    return '안녕!'

@bp.route('/')
def index():
    page = request.args.get('page', type=int, default=1)
    kw = request.args.get('kw', type=str, default='')

    base_q = Post.query
    if kw:
        raw = (kw or "").strip()
        # '#태그' / '@handle' 입력도 지원
        if raw.startswith("#"):
            raw = raw[1:].strip()
        if raw.startswith("@"):  # @handle
            raw = raw[1:].strip()

        s = f"%{raw}%"
        base_q = base_q.filter(
            (Post.title.ilike(s))
            | (Post.content.ilike(s))
            | (Post.tags.any(Tag.name.ilike(s)))
            | (Post.user.has(User.username.ilike(s)))
            | (Post.user.has(User.handle.ilike(s)))
        )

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
        base_q
        .outerjoin(comment_sq, comment_sq.c.post_id == Post.id)
        .outerjoin(like_sq, like_sq.c.post_id == Post.id)
        .add_columns(
            func.coalesce(comment_sq.c.comment_count, 0).label('comment_count'),
            func.coalesce(like_sq.c.like_count, 0).label('like_count'),
        )
        .order_by(Post.create_date.desc())
        .paginate(page=page, per_page=10)
    )

    tags = Tag.query.order_by(Tag.id.desc()).limit(20).all()

    return render_template('explore/home.html', post_list=post_list, tags=tags, page=page, kw=kw)


