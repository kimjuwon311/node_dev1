from datetime import datetime
from flask import Blueprint, render_template, request, url_for, flash, g
from werkzeug.utils import redirect

from ..extensions import db
from node.models import Post, Comment
from node.forms import CommentForm
from node.views.auth import login_required

bp = Blueprint('comment', __name__, url_prefix='/comment')


@bp.route('/create/<int:post_id>/', methods=('POST',))
@login_required
def create(post_id):
    post = Post.query.get_or_404(post_id)
    form = CommentForm()

    if form.validate_on_submit():
        c = Comment(
            content=form.content.data,
            create_date=datetime.utcnow(),
            user=g.user,
            post=post
        )
        db.session.add(c)
        db.session.commit()
        return redirect(url_for('post.detail', post_id=post.id))

    flash('댓글 내용을 입력해 주세요.')
    return redirect(url_for('post.detail', post_id=post.id))


@bp.route('/reply/<int:post_id>/<int:parent_id>/', methods=('POST',))
@login_required
def reply(post_id, parent_id):
    post = Post.query.get_or_404(post_id)
    parent = Comment.query.get_or_404(parent_id)

    # 안전장치: 다른 글의 댓글에 답글 못 달게
    if parent.post_id != post.id:
        flash('잘못된 요청입니다.')
        return redirect(url_for('post.detail', post_id=post.id))

    form = CommentForm()
    if form.validate_on_submit():
        c = Comment(
            content=form.content.data,
            create_date=datetime.utcnow(),
            user=g.user,
            post=post,
            parent_id=parent.id
        )
        db.session.add(c)
        db.session.commit()
        return redirect(url_for('post.detail', post_id=post.id))

    flash('답글 내용을 입력해 주세요.')
    return redirect(url_for('post.detail', post_id=post.id))


@bp.route('/modify/<int:comment_id>/', methods=('GET', 'POST'))
@login_required
def modify(comment_id):
    comment = Comment.query.get_or_404(comment_id)

    if comment.user_id != g.user.id:
        flash('수정 권한이 없습니다.')
        return redirect(url_for('post.detail', post_id=comment.post_id))

    form = CommentForm(obj=comment)

    if request.method == 'POST' and form.validate_on_submit():
        comment.content = form.content.data
        comment.modify_date = datetime.utcnow()
        db.session.commit()
        return redirect(url_for('post.detail', post_id=comment.post_id))

    return render_template('comment/form.html', form=form, comment=comment)


@bp.route('/delete/<int:comment_id>/')
@login_required
def delete(comment_id):
    comment = Comment.query.get_or_404(comment_id)

    if comment.user_id != g.user.id:
        flash('삭제 권한이 없습니다.')
        return redirect(url_for('post.detail', post_id=comment.post_id))

    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    flash('삭제되었습니다.')
    return redirect(url_for('post.detail', post_id=post_id))
