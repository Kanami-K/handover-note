# =============================================
# forms.py：入力フォームと入力チェック
# Javaの Form クラス + @NotBlank や @Size などのバリデーションにあたる
# =============================================
import datetime

from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    IntegerField,
    RadioField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    AnyOf,
    DataRequired,
    InputRequired,
    Length,
    NumberRange,
    Optional,
)
from wtforms.widgets import CheckboxInput, ListWidget

from models import DAY_TO_NIGHT, NIGHT_TO_DAY, SHIFT_TAB_LABELS


class PatientForm(FlaskForm):
    """患者さんの登録・編集で使うフォーム"""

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


class MultiCheckboxField(SelectMultipleField):
    """複数選べるチェックボックスの欄（項目ボタンに使う）"""
    widget = ListWidget(prefix_label=False)
    option_widget = CheckboxInput()


class HandoverForm(FlaskForm):
    """申し送りの入力・編集で使うフォーム"""

    # 患者さんを選ぶリスト。選択肢は services.py で入れる
    patient_id = SelectField(
        "患者さん",
        coerce=int,
        validators=[NumberRange(min=1, message="患者さんを選んでください")],
    )

    # 日付（申し送りを渡す日）。最初に入れる日付は app.py で時間に合わせて決める
    date = DateField(
        "日付（申し送りを渡す日）",
        default=datetime.date.today,
        validators=[InputRequired(message="日付を入力してください")],
    )

    # 追加：勤務帯（2つから1つ選ぶ）
    shift = RadioField(
        "勤務帯",
        choices=[
            (NIGHT_TO_DAY, SHIFT_TAB_LABELS[NIGHT_TO_DAY]),
            (DAY_TO_NIGHT, SHIFT_TAB_LABELS[DAY_TO_NIGHT]),
        ],
        validate_choice=False,  # 英語のエラーが出ないように、チェックは下の2つで行う
        validators=[
            InputRequired(message="勤務帯を選んでください"),
            AnyOf([NIGHT_TO_DAY, DAY_TO_NIGHT], message="勤務帯を選んでください"),
        ],
    )

    # 重要度：3つから1つ選ぶ（番号が小さいほど重要）
    priority = RadioField(
        "重要度",
        coerce=int,
        choices=[(1, "緊急"), (2, "要対応"), (3, "経過観察")],
        validate_choice=False,
        validators=[
            InputRequired(message="重要度を選んでください"),
            AnyOf([1, 2, 3], message="重要度を選んでください"),
        ],
    )

    # 項目：いくつ選んでもOK（選ばなくてもOK）。選択肢は services.py で入れる
    tag_ids = MultiCheckboxField("項目", coerce=int)

    content = TextAreaField(
        "内容",
        validators=[DataRequired(message="内容を入力してください")],
    )

    # 次の勤務への依頼：書かなくてもOK
    request_text = StringField(
        "次の勤務への依頼",
        validators=[
            Optional(),
            Length(max=200, message="200文字以内で入力してください"),
        ],
    )

    written_by = StringField(
        "書いた人",
        validators=[
            DataRequired(message="書いた人を入力してください"),
            Length(max=50, message="50文字以内で入力してください"),
        ],
    )

    submit = SubmitField("保存する")