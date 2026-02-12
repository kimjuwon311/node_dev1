from flask import Blueprint, render_template, request, redirect, url_for
from sqlalchemy import func
from ..extensions import db
from ..models import Tag, Post, Comment, Reaction

bp = Blueprint("keyword", __name__, url_prefix="/keyword")


@bp.get("/<path:key>/")
def detail(key):
    """
    브런치식 키워드 페이지.
    - 기본은 slug(URL 안전/안정)로 탐색
    - 과거/직접입력 호환: name(한글)로 들어오면 slug로 301 리다이렉트
    """
    tag = Tag.query.filter_by(slug=key).first()

    if not tag:
        tag = Tag.query.filter_by(name=key).first_or_404()
        return redirect(url_for("keyword.detail", key=tag.slug), code=301)

    page = request.args.get("page", type=int, default=1)

    base_q = Post.query.filter(Post.tags.any(Tag.id == tag.id))

    comment_sq = (
        db.session.query(
            Comment.post_id.label("post_id"),
            func.count(Comment.id).label("comment_count")
        ).group_by(Comment.post_id).subquery()
    )

    like_sq = (
        db.session.query(
            Reaction.post_id.label("post_id"),
            func.count(Reaction.id).label("like_count")
        ).group_by(Reaction.post_id).subquery()
    )

    post_list = (
        base_q
        .outerjoin(comment_sq, comment_sq.c.post_id == Post.id)
        .outerjoin(like_sq, like_sq.c.post_id == Post.id)
        .add_columns(
            func.coalesce(comment_sq.c.comment_count, 0).label("comment_count"),
            func.coalesce(like_sq.c.like_count, 0).label("like_count"),
        )
        .order_by(Post.create_date.desc())
        .paginate(page=page, per_page=10)
    )

    return render_template("keyword/detail.html", tag=tag, post_list=post_list)
