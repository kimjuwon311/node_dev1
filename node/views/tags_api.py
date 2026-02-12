from flask import Blueprint, request, jsonify
from sqlalchemy import func, case
from ..extensions import db
from ..models import Tag, PostTag

bp = Blueprint("tags_api", __name__, url_prefix="/api/tags")


@bp.get("/suggest")
def suggest():
    """
    태그 자동완성/추천 API

    Query params:
      - q: 사용자가 입력 중인 태그 조각(없으면 인기 태그 반환)
      - limit: 기본 10, 최대 20
    Response:
      { "items": [ { "name": "에세이", "slug": "essay", "count": 12 }, ... ] }
    """
    q = (request.args.get("q") or "").strip()
    limit = request.args.get("limit", type=int, default=10)
    limit = max(1, min(limit, 20))

    # 사용 횟수(연결된 글 수) 카운트
    base = (
        db.session.query(
            Tag,
            func.count(PostTag.post_id).label("use_count")
        )
        .outerjoin(PostTag, PostTag.tag_id == Tag.id)
        .group_by(Tag.id)
    )

    if q:
        like = f"%{q}%"
        prefix = f"{q}%"
        base = base.filter(Tag.name.ilike(like))
        # prefix 매칭 우선 -> 사용 횟수 -> 이름
        base = base.order_by(
            case((Tag.name.ilike(prefix), 0), else_=1),
            func.count(PostTag.post_id).desc(),
            Tag.name.asc(),
        )
    else:
        # q가 없으면 인기 태그
        base = base.order_by(
            func.count(PostTag.post_id).desc(),
            Tag.name.asc(),
        )

    rows = base.limit(limit).all()

    items = [
        {"name": tag.name, "slug": tag.slug, "count": int(use_count or 0)}
        for (tag, use_count) in rows
    ]
    return jsonify({"items": items})
