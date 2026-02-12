import re
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Tag
from ..utils import slugify

def parse_tags(raw: str):
    if not raw:
        return []
    parts = re.split(r"[,\n]+", raw)
    cleaned = []
    for p in parts:
        t = p.strip()
        if not t:
            continue
        if t.startswith("#"):
            t = t[1:].strip()
        if t and t not in cleaned:
            cleaned.append(t)
    return cleaned[:10]  # MVP: 최대 10개

def get_or_create_tag(name: str) -> Tag:
    name = name.strip()
    tag = Tag.query.filter_by(name=name).first()
    if tag:
        return tag

    # slug 기본 생성
    base = slugify(name)
    # 한글이면 base가 "tag"로 뭉개질 수 있으니 임시 slug 먼저 넣고,
    # commit 후 id 기반으로 안정 slug 확정(중복/안정성)
    tag = Tag(name=name, slug=base)
    db.session.add(tag)

    try:
        db.session.flush()  # id 확보
    except IntegrityError:
        db.session.rollback()
        return Tag.query.filter_by(name=name).first()

    # slug가 너무 부실하면 t-<id> 방식으로
    if base == "tag" or len(base) < 2:
        tag.slug = f"t-{tag.id}"
    else:
        # slug 중복 방지: 같은 slug가 있으면 -<id> 붙임
        exists = Tag.query.filter(Tag.slug == base, Tag.id != tag.id).first()
        if exists:
            tag.slug = f"{base}-{tag.id}"

    return tag

def set_post_tags(post, raw: str):
    names = parse_tags(raw)
    post.tags = [get_or_create_tag(n) for n in names]
