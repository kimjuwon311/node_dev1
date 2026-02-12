from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, EmailField
from wtforms.validators import DataRequired, Length, EqualTo, Email, Optional
from wtforms import ValidationError
from .models import User
import re

RESERVED_HANDLES = {
    "settings", "post", "auth", "admin", "static", "api", "profile", "search", "explore"
}

from flask_wtf.file import FileField


class PostForm(FlaskForm):
    title = StringField('제목', validators=[DataRequired('제목은 필수입력 항목입니다.'), Length(max=200)])
    content = TextAreaField('내용', validators=[DataRequired('내용은 필수입력 항목입니다.')])
    thumbnail = FileField('썸네일(선택)')
    tags = StringField("태그", validators=[Optional(), Length(max=200)])


class EmailRequestForm(FlaskForm):
    email = EmailField('이메일', validators=[DataRequired(), Email()])


class SignupCompleteForm(FlaskForm):
    username = StringField('프로필 이름', validators=[DataRequired(), Length(min=2, max=32)])
    handle = StringField('사용자 ID(핸들)', validators=[DataRequired(), Length(min=3, max=20)])

    def validate_handle(self, field):
        h = (field.data or "").strip().lower()

        if h in RESERVED_HANDLES:
            raise ValidationError("사용할 수 없는 핸들입니다.")

        if not re.fullmatch(r"[a-z0-9_-]+", h):
            raise ValidationError("핸들은 영문 소문자, 숫자, 언더스코어(_), 하이픈(-)만 사용할 수 있어요.")

        # 핸들 중복 체크
        if User.query.filter_by(handle=h).first():
            raise ValidationError("이미 사용 중인 사용자 ID(핸들)입니다.")

        field.data = h


class CommentForm(FlaskForm):
    content = TextAreaField('내용', validators=[DataRequired(), Length(min=1)])

class LikeForm(FlaskForm):
    pass


class ProfileEditForm(FlaskForm):
    handle = StringField("핸들", validators=[DataRequired(), Length(min=3, max=20)])
    username = StringField("프로필 이름", validators=[DataRequired(), Length(min=2, max=32)])
    bio = TextAreaField("소개", validators=[Optional(), Length(max=160)])
    avatar = FileField("프로필 이미지")

    def validate_handle(self, field):
        h = (field.data or "").strip().lower()

        if h in RESERVED_HANDLES:
            raise ValidationError("사용할 수 없는 핸들입니다.")

        if not re.fullmatch(r"[a-z0-9_-]+", h):
            raise ValidationError("핸들은 영문 소문자/숫자/_/- 만 사용할 수 있습니다.")

        # 중복 체크: 본인 제외
        exists = User.query.filter(User.handle == h, User.id != self._user_id).first()
        if exists:
            raise ValidationError("이미 사용 중인 핸들입니다.")
