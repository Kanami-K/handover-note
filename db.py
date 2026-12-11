# =============================================
# db.py：データベースの読み書きをまとめるファイル
# Javaの Repository にあたる
# =============================================
from models import Handover, Patient, Tag, db


# ----- 患者さん -----
def find_all_patients():
    """患者さん全員を、部屋番号の順に返す（Javaの findAll(Sort) にあたる）"""
    return Patient.query.order_by(Patient.room_number).all()


def find_patient(patient_id):
    """id で患者さんを1人探す。いなければ「ページが見つかりません（404）」にする
    （Javaの findById(id).orElseThrow() にあたる）"""
    return db.get_or_404(Patient, patient_id)


# ----- 項目 -----
def find_all_tags():
    """項目を、画面に並べる順番で全部返す"""
    return Tag.query.order_by(Tag.sort_order).all()


def find_tags_by_ids(tag_ids):
    """選ばれた id の項目だけを返す（何も選ばれていなければ空のリスト）"""
    if not tag_ids:
        return []
    return Tag.query.filter(Tag.id.in_(tag_ids)).order_by(Tag.sort_order).all()


# ----- 申し送り -----
def find_handover(handover_id):
    """id で申し送りを1件探す。なければ404にする"""
    return db.get_or_404(Handover, handover_id)


def find_handovers_by_date(target_date):
    """指定した日付の申し送りをすべて返す（並び順は気にしない）"""
    return Handover.query.filter_by(date=target_date).all()


def find_handovers_by_date_sorted(target_date):
    """指定した日付の申し送りを、重要度の高い順 → 部屋番号の順に並べて返す
    join(Patient)：部屋番号で並べるために、患者テーブルとくっつける"""
    return (
        Handover.query.filter_by(date=target_date)
        .join(Patient)
        .order_by(Handover.priority, Patient.room_number, Handover.created_at)
        .all()
    )


# ----- 保存と削除 -----
def save(obj):
    """新しく作ったもの・変えたものを保存する（Javaの save() にあたる）"""
    db.session.add(obj)
    db.session.commit()


def delete(obj):
    """削除する（Javaの delete() にあたる）
    申し送りを消すと、中間テーブルの「項目とのつながり」も自動で消える"""
    db.session.delete(obj)
    db.session.commit()