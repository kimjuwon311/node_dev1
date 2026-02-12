from flask import Blueprint, jsonify, request, render_template
from sqlalchemy import func

from ..extensions import db
from ..models import Post, Tag, User, Comment, Reaction


bp = Blueprint("search_api", __name__, url_prefix="/api/search")


def _build_search_query(raw: str):
    """Return a SQLAlchemy Query filtered by the user's search string."""
    q = (raw or "").strip()
    if not q:
        return Post.query

    # '#태그' / '@handle' 같이 입력하는 경우 지원
    if q.startswith("#"):
        q = q[1:].strip()
    if q.startswith("@"):  # @handle
        q = q[1:].strip()

    s = f"%{q}%"
    return Post.query.filter(
        (Post.title.ilike(s))
        | (Post.content.ilike(s))
        | (Post.tags.any(Tag.name.ilike(s)))
        | (Post.user.has(User.username.ilike(s)))
        | (Post.user.has(User.handle.ilike(s)))
    )


@bp.get("/count")
def count():
    """Lightweight endpoint for search preview: returns matched post count."""
    q = request.args.get("q", type=str, default="")
    limit = request.args.get("limit", type=int, default=999999999)

    base_q = _build_search_query(q)
    c = base_q.limit(limit).count()
    return jsonify({"count": int(c)})


@bp.get("/posts")
def posts():
    """Return rendered post cards HTML for live search results."""
    q = request.args.get("q", type=str, default="")
    limit = request.args.get("limit", type=int, default=10)

    base_q = _build_search_query(q)

    comment_sq = (
        db.session.query(
            Comment.post_id.label("post_id"),
            func.count(Comment.id).label("comment_count"),
        )
        .group_by(Comment.post_id)
        .subquery()
    )

    like_sq = (
        db.session.query(
            Reaction.post_id.label("post_id"),
            func.count(Reaction.id).label("like_count"),
        )
        .group_by(Reaction.post_id)
        .subquery()
    )

    rows = (
        base_q
        .outerjoin(comment_sq, comment_sq.c.post_id == Post.id)
        .outerjoin(like_sq, like_sq.c.post_id == Post.id)
        .add_columns(
            func.coalesce(comment_sq.c.comment_count, 0).label("comment_count"),
            func.coalesce(like_sq.c.like_count, 0).label("like_count"),
        )
        .order_by(Post.create_date.desc())
        .limit(limit)
        .all()
    )

    # 총 개수(메타)
    total = _build_search_query(q).count() if (q or "").strip() else 0

    html = render_template("components/post_cards.html", items=rows)
    return jsonify({"count": int(total), "shown": int(len(rows)), "html": html})
