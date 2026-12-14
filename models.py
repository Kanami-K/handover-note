# =============================================
# models.py：テーブルの形を決めるファイル
# Javaの Entity（@Entity を付けたクラス）にあたる
# =============================================
from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy

# データベースを操作する道具（app.py でアプリとつなぐ）
db = SQLAlchemy()

# 重要度の番号と名前の対応（番号が小さいほど重要）
PRIORITY_LABELS = {
    1: "緊急",
    2: "要対応",
    3: "経過観察",
}

# ----- 勤務帯（申し送りの向き） -----
# データベースには英語の短い名前で保存し、画面には日本語で出す
NIGHT_TO_DAY = "night_to_day"   # 夜勤 → 日勤（朝の申し送り）
DAY_TO_NIGHT = "day_to_night"   # 日勤 → 夜勤（夕方の申し送り）

# カードに出す短い名前
SHIFT_LABELS = {
    NIGHT_TO_DAY: "夜勤 → 日勤",
    DAY_TO_NIGHT: "日勤 → 夜勤",
}

# タブやボタンに出す名前（朝・夕方を付けて分かりやすく）
SHIFT_TAB_LABELS = {
    NIGHT_TO_DAY: "朝（夜勤 → 日勤）",
    DAY_TO_NIGHT: "夕方（日勤 → 夜勤）",
}

# 依頼の名前（申し送りを受ける勤務に合わせる）
REQUEST_LABELS = {
    NIGHT_TO_DAY: "日勤への依頼",
    DAY_TO_NIGHT: "夜勤への依頼",
}


# ----- 中間テーブル：申し送りと項目をつなぐ -----
# Javaの @ManyToMany で裏に作られていたテーブルにあたる
handover_tags = db.Table(
    "handover_tags",
    db.Column("handover_id", db.Integer, db.ForeignKey("handovers.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
)


# ----- 患者テーブル -----
class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)              # 番号（自動）
    room_number = db.Column(db.String(10), nullable=False)    # 部屋番号
    name = db.Column(db.String(50), nullable=False)           # 名前（架空）
    age = db.Column(db.Integer, nullable=False)               # 年齢
    diagnosis = db.Column(db.String(100), nullable=False)     # 主な病名
    nurse_name = db.Column(db.String(50), nullable=False)     # 担当看護師

    # この患者さんの申し送りの一覧（新しい日付が先）
    # 患者さんを消したら、その人の申し送りも一緒に消える
    handovers = db.relationship(
        "Handover",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="Handover.date.desc()",
    )


# ----- 項目テーブル（せん妄、転倒・転落 など） -----
class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), nullable=False, unique=True)  # 項目名（同じ名前は禁止）
    sort_order = db.Column(db.Integer, nullable=False)            # 画面に並べる順番


# ----- 申し送りテーブル -----
class Handover(db.Model):
    __tablename__ = "handovers"

    id = db.Column(db.Integer, primary_key=True)
    # どの患者さんの申し送りか（患者テーブルの id を指す）
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)      # 日付（申し送りを渡す日）
    priority = db.Column(db.Integer, nullable=False)                    # 重要度（1〜3）
    content = db.Column(db.Text, nullable=False)                        # 内容
    request_text = db.Column(db.String(200))                            # 次の勤務への依頼（なくてもOK）
    request_done = db.Column(db.Boolean, nullable=False, default=False) # 依頼が対応済みか
    written_by = db.Column(db.String(50), nullable=False)               # 書いた人
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)  # 作成日時

    # 追加：勤務帯（夜勤→日勤 か 日勤→夜勤 か）
    # server_default：すでに入っている申し送りには「夜勤→日勤」が入る
    shift = db.Column(
        db.String(20),
        nullable=False,
        default=NIGHT_TO_DAY,
        server_default=NIGHT_TO_DAY,
    )

    # この申し送りの患者さん（Javaの @ManyToOne にあたる）
    patient = db.relationship("Patient", back_populates="handovers")

    # この申し送りに付いている項目の一覧（中間テーブルを通してつながる）
    tags = db.relationship("Tag", secondary=handover_tags, order_by="Tag.sort_order")

    # 重要度の名前（「緊急」など）。画面で handover.priority_label と書ける
    @property
    def priority_label(self):
        return PRIORITY_LABELS.get(self.priority, "")

    # 勤務帯の名前（「夜勤 → 日勤」など）
    @property
    def shift_label(self):
        return SHIFT_LABELS.get(self.shift, "")

    # 依頼の名前（「日勤への依頼」か「夜勤への依頼」）
    @property
    def request_label(self):
        return REQUEST_LABELS.get(self.shift, "次の勤務への依頼")