# =============================================
# forms.py：入力フォームと入力チェック
# Javaの Form クラス + @NotBlank や @Size などのバリデーションにあたる
# =============================================
from flask_wtf import FlaskForm
from wtforms import IntegerField, StringField, SubmitField
from wtforms.validators import InputRequired, Length, NumberRange


class PatientForm(FlaskForm):
    """患者さんの登録・編集で使うフォーム"""

    # StringField = 文字の入力欄、IntegerField = 数字の入力欄
    # validators の中が入力チェック（Javaの @NotBlank、@Size にあたる）
    room_number = StringField(
        "部屋番号",
        validators=[
            InputRequired(message="部屋番号を入力してください"),
            Length(max=10, message="10文字以内で入力してください"),
        ],
    )
    name = StringField(
        "名前（架空）",
        validators=[
            InputRequired(message="名前を入力してください"),
            Length(max=50, message="50文字以内で入力してください"),
        ],
    )
    age = IntegerField(
        "年齢",
        validators=[
            InputRequired(message="年齢を入力してください"),
            NumberRange(min=0, max=120, message="0〜120の数字で入力してください"),
        ],
    )
    diagnosis = StringField(
        "主な病名",
        validators=[
            InputRequired(message="主な病名を入力してください"),
            Length(max=100, message="100文字以内で入力してください"),
        ],
    )
    nurse_name = StringField(
        "担当看護師",
        validators=[
            InputRequired(message="担当看護師を入力してください"),
            Length(max=50, message="50文字以内で入力してください"),
        ],
    )
    submit = SubmitField("保存する")