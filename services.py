# =============================================
# services.py：画面に出すための形にまとめるファイル
# Javaの Service にあたる
# =============================================
from datetime import date, datetime, timedelta

import db as repo
from models import DAY_TO_NIGHT, NIGHT_TO_DAY, PRIORITY_LABELS, Handover, Patient

# 曜日の漢字（月曜日が0番）
WEEKDAYS = "月火水木金土日"

# 勤務の切りかえ時刻（8時〜18時が日勤帯、18時〜翌朝8時が夜勤帯）
DAY_SHIFT_START = 8
NIGHT_SHIFT_START = 18

# 同じ日の中での勤務帯の順番（朝の申し送り → 夕方の申し送り）
SHIFT_ORDER = {NIGHT_TO_DAY: 0, DAY_TO_NIGHT: 1}


def format_date_jp(target_date):
    """日付を「2026年12月24日（木）」の形にする"""
    weekday = WEEKDAYS[target_date.weekday()]
    return f"{target_date.year}年{target_date.month}月{target_date.day}日（{weekday}）"


def parse_date(text, default):
    """「2026-12-24」のような文字を日付にする。空や形がおかしいときは default を返す"""
    if not text:
        return default
    try:
        return date.fromisoformat(text)
    except ValueError:
        return default


# =============================================
# 勤務帯（時間で自動に切りかえる）
# =============================================
def get_shift_context(now=None):
    """今の時刻から、
    ・トップ画面と患者一覧で最初に見せる申し送り（今の勤務が受けた申し送り）
    ・入力画面で最初に選んでおく申し送り（今の勤務が次に渡す申し送り）
    の勤務帯と日付を決める。
    日付は「申し送りを渡す日」にそろえる。
    now を渡せるようにしているのは、テストで好きな時刻を試すため"""
    if now is None:
        now = datetime.now()
    today = now.date()

    if DAY_SHIFT_START <= now.hour < NIGHT_SHIFT_START:
        # 日勤の時間帯（8時〜18時）
        # 見る：今朝受けた「夜勤→日勤」／書く：今日の夕方に渡す「日勤→夜勤」
        return {
            "view_shift": NIGHT_TO_DAY, "view_date": today,
            "write_shift": DAY_TO_NIGHT, "write_date": today,
        }

    if now.hour >= NIGHT_SHIFT_START:
        # 夜勤の時間帯（18時〜0時）
        # 見る：今日の夕方に受けた「日勤→夜勤」／書く：明日の朝に渡す「夜勤→日勤」
        return {
            "view_shift": DAY_TO_NIGHT, "view_date": today,
            "write_shift": NIGHT_TO_DAY, "write_date": today + timedelta(days=1),
        }

    # 夜勤の時間帯（0時〜8時）
    # 見る：前の日の夕方に受けた「日勤→夜勤」／書く：今朝渡す「夜勤→日勤」
    return {
        "view_shift": DAY_TO_NIGHT, "view_date": today - timedelta(days=1),
        "write_shift": NIGHT_TO_DAY, "write_date": today,
    }


# =============================================
# 患者さん
# =============================================
def get_patient_cards(target_date, shift):
    """患者一覧のカードに出す情報を、全員分まとめて返す
    トップ画面と同じく、選んだ日付と勤務帯の申し送りだけを見る
    （朝と夕方の頼みごとが混ざらないようにするため）"""
    patients = repo.find_all_patients()
    shift_handovers = repo.find_handovers_by_date(target_date, shift)

    # 申し送りを、患者さんごとに分ける（患者id → 申し送りのリスト）
    handovers_by_patient = {}
    for handover in shift_handovers:
        handovers_by_patient.setdefault(handover.patient_id, []).append(handover)

    cards = []
    for patient in patients:
        handovers = handovers_by_patient.get(patient.id, [])

        # いちばん重要な重要度（番号が小さいほど重要）。申し送りがなければ None
        top_priority = min((h.priority for h in handovers), default=None)

        # 申し送りに付いている項目の名前（同じ名前は1回だけ）
        tag_names = []
        for handover in handovers:
            for tag in handover.tags:
                if tag.name not in tag_names:
                    tag_names.append(tag.name)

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


# =============================================
# 申し送り
# =============================================
def get_handovers(target_date, shift):
    """指定した日付と勤務帯の申し送りを、重要度の高い順に返す"""
    return repo.find_handovers_by_date_sorted(target_date, shift)


def set_handover_choices(form):
    """申し送りフォームの「患者さん」と「項目」の選択肢を、データベースから作って入れる"""
    patients = repo.find_all_patients()
    form.patient_id.choices = [(0, "選んでください")] + [
        (p.id, f"{p.room_number}号室　{p.name}さん") for p in patients
    ]
    form.tag_ids.choices = [(t.id, t.name) for t in repo.find_all_tags()]


def _copy_form_to_handover(form, handover):
    """フォームに入力された値を、申し送りに書き写す"""
    handover.patient_id = form.patient_id.data
    handover.date = form.date.data
    handover.shift = form.shift.data
    handover.priority = form.priority.data
    handover.content = form.content.data
    handover.written_by = form.written_by.data

    # 依頼は空白だけなら「なし（None）」にする
    request_text = (form.request_text.data or "").strip()
    handover.request_text = request_text or None
    # 依頼を消したときは、「対応済み」も元にもどす
    if handover.request_text is None:
        handover.request_done = False

    # チェックされた項目を付ける（中間テーブルに自動で記録される）
    handover.tags = repo.find_tags_by_ids(form.tag_ids.data)


def create_handover(form):
    """新しい申し送りを保存する"""
    handover = Handover(request_done=False)
    _copy_form_to_handover(form, handover)
    repo.save(handover)


def update_handover(handover, form):
    """申し送りを書きかえる"""
    _copy_form_to_handover(form, handover)
    repo.save(handover)


def delete_handover(handover):
    """申し送りを削除する"""
    repo.delete(handover)


def summarize_handovers(handovers):
    """申し送りのリストから、重要度ごとの件数と、未対応の依頼の件数を数える"""
    summary = {
        "urgent": 0,         # 緊急
        "action": 0,         # 要対応
        "watch": 0,          # 経過観察
        "open_requests": 0,  # 依頼で、まだ対応していないもの
    }
    for handover in handovers:
        if handover.priority == 1:
            summary["urgent"] += 1
        elif handover.priority == 2:
            summary["action"] += 1
        elif handover.priority == 3:
            summary["watch"] += 1

        if handover.request_text and not handover.request_done:
            summary["open_requests"] += 1
    return summary


def group_handovers_by_date(handovers):
    """申し送りを日付ごとにまとめる（患者詳細で使う）
    ・新しい日付が上
    ・同じ日の中は、夕方の申し送り → 朝の申し送り（新しいほうが上）
    ・同じ勤務帯の中は、重要度の高い順 → 書いた順"""
    handovers_by_date = {}
    for handover in handovers:
        handovers_by_date.setdefault(handover.date, []).append(handover)

    groups = []
    for target_date in sorted(handovers_by_date.keys(), reverse=True):
        day_handovers = sorted(
            handovers_by_date[target_date],
            key=lambda h: (-SHIFT_ORDER.get(h.shift, 0), h.priority, h.created_at),
        )
        groups.append({
            "date_text": format_date_jp(target_date),
            "is_today": target_date == date.today(),
            "handovers": day_handovers,
        })
    return groups


def toggle_request_done(handover):
    """依頼の「対応済み」と「未対応」を切りかえる（依頼がない申し送りは何もしない）"""
    if handover.request_text:
        handover.request_done = not handover.request_done
        repo.save(handover)




# =============================================
# どの勤務からどの勤務への申し送りかを、言葉にする
# （タブや説明文で「いつの申し送りか」が分かるようにするため）
# =============================================
def _day_word(target_date, today):
    """日付を「今日」「昨日」「明日」、それ以外は「12/20」のような言葉にする"""
    if target_date == today:
        return "今日"
    if target_date == today - timedelta(days=1):
        return "昨日"
    if target_date == today + timedelta(days=1):
        return "明日"
    return f"{target_date.month}/{target_date.day}"


def describe_shift(target_date, shift, today=None):
    """申し送りの「渡す側」と「受ける側」を言葉で返す
    例：(“昨日の夜勤”, “今日の日勤”)
    ・夜勤 → 日勤：夜勤は前の日の夜に始まるので、渡す側は前の日の夜勤
    ・日勤 → 夜勤：同じ日の日勤から、同じ日の夜勤へ"""
    if today is None:
        today = date.today()

    if shift == NIGHT_TO_DAY:
        giver = _day_word(target_date - timedelta(days=1), today) + "の夜勤"
        receiver = _day_word(target_date, today) + "の日勤"
    else:
        giver = _day_word(target_date, today) + "の日勤"
        receiver = _day_word(target_date, today) + "の夜勤"
    return giver, receiver


def get_shift_tabs(target_date, today=None):
    """タブに出す名前を、勤務帯ごとに返す
    例：{"night_to_day": "朝｜昨日の夜勤 → 今日の日勤", "day_to_night": "夕方｜今日の日勤 → 今日の夜勤"}"""
    tabs = {}
    for shift, prefix in [(NIGHT_TO_DAY, "朝"), (DAY_TO_NIGHT, "夕方")]:
        giver, receiver = describe_shift(target_date, shift, today)
        tabs[shift] = f"{prefix}｜{giver} → {receiver}"
    return tabs


def get_shift_note(target_date, shift, today=None):
    """タブの下に出す説明文を返す
    例：「昨日の夜勤から、今日の日勤への申し送りを表示しています」"""
    giver, receiver = describe_shift(target_date, shift, today)
    return f"{giver}から、{receiver}への申し送りを表示しています"