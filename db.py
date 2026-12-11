# =============================================
# db.py：データベースの読み書きをまとめるファイル
# Javaの Repository にあたる
# =============================================
from models import Handover, Patient, Tag, db


# ----- 件数を数える（トップ画面の確認用。段階5で使わなくなる） -----
def count_patients():
    """登録されている患者さんの人数を返す"""
    return Patient.query.count()


def count_tags():
    """登録されている項目の数を返す"""
    return Tag.query.count()


def count_handovers():
    """登録されている申し送りの件数を返す"""
    return Handover.query.count()


# ----- 患者さん -----
def find_all_patients():
    """患者さん全員を、部屋番号の順に返す（Javaの findAll(Sort) にあたる）"""
    return Patient.query.order_by(Patient.room_number).all()


def find_patient(patient_id):
    """id で患者さんを1人探す。いなければ「ページが見つかりません（404）」にする
    （Javaの findById(id).orElseThrow() にあたる）"""
    return db.get_or_404(Patient, patient_id)


# ----- 申し送り -----
def find_handovers_by_date(target_date):
    """指定した日付の申し送りをすべて返す"""
    return Handover.query.filter_by(date=target_date).all()


# ----- 保存 -----
def save(obj):
    """新しく作ったもの・変えたものを保存する（Javaの save() にあたる）"""
    db.session.add(obj)
    db.session.commit()