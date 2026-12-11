# =============================================
# models.py：テーブルの形を決めるファイル
# Javaの Entity（@Entity を付けたクラス）にあたる
# =============================================
from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy

# データベースを操作する道具（app.py でアプリとつなぐ）
db = SQLAlchemy()

# 重要度の番号と名前の対応
# 番号が小さいほど重要。並べかえるときに番号を使う
PRIORITY_LABELS = {
    1: "緊急",
    2: "要対応",
    3: "経過観察",
}


# ----- 中間テーブル：申し送りと項目をつなぐ -----
# 「どの申し送りに、どの項目が付いているか」だけを記録する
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
    # Javaの @OneToMany(cascade = CascadeType.ALL) にあたる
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
    date = db.Column(db.Date, nullable=False, default=date.today)      # 日付
    priority = db.Column(db.Integer, nullable=False)                    # 重要度（1〜3）
    content = db.Column(db.Text, nullable=False)                        # 内容
    request_text = db.Column(db.String(200))                            # 日勤への依頼（なくてもOK）
    request_done = db.Column(db.Boolean, nullable=False, default=False) # 依頼が対応済みか
    written_by = db.Column(db.String(50), nullable=False)               # 書いた人
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)  # 作成日時

    # この申し送りの患者さん（Javaの @ManyToOne にあたる）
    patient = db.relationship("Patient", back_populates="handovers")

    # この申し送りに付いている項目の一覧（中間テーブルを通してつながる）
    tags = db.relationship("Tag", secondary=handover_tags, order_by="Tag.sort_order")

    # 重要度の名前（「緊急」など）を返す。画面で handover.priority_label と書ける
    @property
    def priority_label(self):
        return PRIORITY_LABELS.get(self.priority, "")