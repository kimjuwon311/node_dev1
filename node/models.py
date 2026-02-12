from .extensions import db
from datetime import datetime
from sqlalchemy import UniqueConstraint


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False)  # 프로필 이름(중복 허용)
    password = db.Column(db.String(200), nullable=True)  # 이메일 로그인(Magic link) 사용 시 비밀번호 없이도 가능
    email = db.Column(db.String(120), unique=True, nullable=False)
    # User 모델 안에 추가
    handle = db.Column(db.String(32), unique=True, index=True, nullable=False)
    bio = db.Column(db.String(160), nullable=True)          # 브런치처럼 짧은 소개
    avatar_path = db.Column(db.String(255), nullable=True)  # /static/... 또는 업로드 경로




class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # 제목 필수
    title = db.Column(db.String(200), nullable=False)

    # 본문 필수
    content = db.Column(db.Text(), nullable=False)

    # 썸네일(로컬 업로드 경로 저장)
    thumbnail_path = db.Column(db.String(500), nullable=True)

    create_date = db.Column(db.DateTime(), nullable=False)
    modify_date = db.Column(db.DateTime(), nullable=True)

    # 작성자(일단 nullable=True로 두면 MVP 테스트 편함)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=True)
    user = db.relationship('User', backref=db.backref('post_set', lazy=True))
    slug = db.Column(db.String(120), index=True, nullable=False, default="")

    tags = db.relationship(
    "Tag",
    secondary="post_tag",
    lazy="select",
    backref=db.backref("posts", lazy="dynamic")
    )



class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    content = db.Column(db.Text, nullable=False)
    create_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    modify_date = db.Column(db.DateTime)

    # FK
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

    # 답글(대댓글)용: 자기참조
    parent_id = db.Column(db.Integer, db.ForeignKey('comment.id'), nullable=True)

    # 관계
    user = db.relationship('User', backref=db.backref('comment_set', cascade='all, delete-orphan'))
    post = db.relationship('Post', backref=db.backref('comment_set', cascade='all, delete-orphan'))

    # children: parent -> replies
    children = db.relationship(
    'Comment',
    backref=db.backref('parent', remote_side=[id]),
    cascade='all, delete-orphan',
    order_by='Comment.create_date.asc()'
    )


class Reaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # FK
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id', ondelete='CASCADE'), nullable=False)

    create_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # 관계(원하면)
    user = db.relationship('User', backref=db.backref('reaction_set', cascade='all, delete-orphan'))
    post = db.relationship('Post', backref=db.backref('reaction_set', cascade='all, delete-orphan'))

    # 유저당 글 1회 공감
    __table_args__ = (
        UniqueConstraint('user_id', 'post_id', name='uq_reaction_user_post'),
    )


class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(40), unique=True, nullable=False, index=True)

class PostTag(db.Model):
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tag.id"), primary_key=True)
