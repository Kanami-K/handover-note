# =============================================
# db.py：データベースの読み書きをまとめるファイル
# Javaの Repository にあたる
# =============================================
from models import Handover, Patient, Tag


def count_patients():
    """登録されている患者さんの人数を返す"""
    return Patient.query.count()


def count_tags():
    """登録されている項目の数を返す"""
    return Tag.query.count()


def count_handovers():
    """登録されている申し送りの件数を返す"""
    return Handover.query.count()