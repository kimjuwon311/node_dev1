from flask import Blueprint, render_template, redirect, url_for, request, g
from sqlalchemy import func

from .. import db
from ..models import Post, Comment, Reaction
from ..forms import CommentForm, LikeForm

bp = Blueprint('public', __name__)  # url_prefix 없음


def _render_post_detail(post):
    # 댓글 폼
    comment_form = CommentForm()
    reply_form = CommentForm()

    # 최상위 댓글
    comments = (
        Comment.query
        .filter(Comment.post_id == post.id, Comment.parent_id.is_(None))
        .order_by(Comment.create_date.asc())
        .all()
    )

    # 공감
    like_count = db.session.query(func.count(Reaction.id)).filter(Reaction.post_id == post.id).scalar()

    my_liked = False
    if g.user:
        my_liked = Reaction.query.filter_by(post_id=post.id, user_id=g.user.id).first() is not None

    like_form = LikeForm()

    return render_template(
        'post/detail.html',
        post=post,
        comment_form=comment_form,
        reply_form=reply_form,
        comments=comments,
        like_count=like_count,
        my_liked=my_liked,
        like_form=like_form
    )


@bp.get("/@<string:handle>/<string:slug>-<int:post_id>/")
def detail_slug(handle, slug, post_id):
    post = Post.query.get_or_404(post_id)

    # handle 정합성 검사 → canonical redirect
    if not post.user or post.user.handle != handle:
        return redirect(url_for("public.detail_slug",
                                handle=post.user.handle,
                                slug=post.slug,
                                post_id=post.id))

    # slug 정합성 검사 → canonical redirect
    if post.slug != slug:
        return redirect(url_for("public.detail_slug",
                                handle=handle,
                                slug=post.slug,
                                post_id=post.id))

    return _render_post_detail(post)
