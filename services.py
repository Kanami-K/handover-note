# =============================================
# services.py：画面に出すための形にまとめるファイル
# Javaの Service にあたる。
# Controller（app.py）と Repository（db.py）のあいだで、計算や組み立てをする
# =============================================
from datetime import date

import db as repo
from models import PRIORITY_LABELS, Patient

# 曜日の漢字（月曜日が0番）
WEEKDAYS = "月火水木金土日"


def format_date_jp(target_date):
    """日付を「2026年12月11日（金）」の形にする"""
    weekday = WEEKDAYS[target_date.weekday()]
    return f"{target_date.year}年{target_date.month}月{target_date.day}日（{weekday}）"


def get_patient_cards():
    """患者一覧のカードに出す情報を、全員分まとめて返す"""
    patients = repo.find_all_patients()
    today_handovers = repo.find_handovers_by_date(date.today())

    # 今日の申し送りを、患者さんごとに分ける（患者id → 申し送りのリスト）
    handovers_by_patient = {}
    for handover in today_handovers:
        handovers_by_patient.setdefault(handover.patient_id, []).append(handover)

    cards = []
    for patient in patients:
        handovers = handovers_by_patient.get(patient.id, [])

        # いちばん重要な重要度（番号が小さいほど重要）。申し送りがなければ None
        top_priority = min((h.priority for h in handovers), default=None)

        # 今日の申し送りに付いている項目の名前（同じ名前は1回だけ）
        tag_names = []
        for handover in handovers:
            for tag in handover.tags:
                if tag.name not in tag_names:
                    tag_names.append(tag.name)

        # 日勤への依頼が「まだ」のものがあるか／「対応済み」のものがあるか
        has_open_request = any(h.request_text and not h.request_done for h in handovers)
        has_done_request = any(h.request_text and h.request_done for h in handovers)

        cards.append({
            "patient": patient,
            "priority": top_priority,
            "priority_label": PRIORITY_LABELS.get(top_priority, ""),
            "tag_names": tag_names,
            "has_open_request": has_open_request,
            "has_done_request": has_done_request,
        })
    return cards


def _copy_form_to_patient(form, patient):
    """フォームに入力された値を、患者さんに書き写す"""
    patient.room_number = form.room_number.data
    patient.name = form.name.data
    patient.age = form.age.data
    patient.diagnosis = form.diagnosis.data
    patient.nurse_name = form.nurse_name.data


def create_patient(form):
    """新しい患者さんを登録する"""
    patient = Patient()
    _copy_form_to_patient(form, patient)
    repo.save(patient)


def update_patient(patient, form):
    """患者さんの情報を書きかえる"""
    _copy_form_to_patient(form, patient)
    repo.save(patient)