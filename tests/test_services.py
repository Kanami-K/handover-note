# =============================================
# test_services.py：services.py の計算が正しいかを確かめるテスト
# Javaの JUnit のテストクラスにあたる
# =============================================
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import services
from models import DAY_TO_NIGHT, NIGHT_TO_DAY


def make_handover(priority, request_text=None, request_done=False,
                  target_date=None, created_at=None, shift=NIGHT_TO_DAY):
    """テスト用の、にせの申し送りを作る"""
    return SimpleNamespace(
        priority=priority,
        request_text=request_text,
        request_done=request_done,
        date=target_date or date.today(),
        created_at=created_at or datetime(2026, 12, 11, 8, 0),
        shift=shift,
    )


# ----- summarize_handovers のテスト -----
def test_重要度ごとの件数を数える():
    handovers = [make_handover(1), make_handover(2), make_handover(2), make_handover(3)]
    summary = services.summarize_handovers(handovers)
    assert summary["urgent"] == 1
    assert summary["action"] == 2
    assert summary["watch"] == 1


def test_未対応の依頼だけを数える():
    handovers = [
        make_handover(1, request_text="主治医へ報告", request_done=False),  # 数える
        make_handover(2, request_text="緩和ケアに相談", request_done=True),  # 数えない
        make_handover(3),                                                    # 数えない
    ]
    summary = services.summarize_handovers(handovers)
    assert summary["open_requests"] == 1


def test_申し送りがなければ全部0():
    summary = services.summarize_handovers([])
    assert summary == {"urgent": 0, "action": 0, "watch": 0, "open_requests": 0}


# ----- group_handovers_by_date のテスト -----
def test_日付ごとにまとめて新しい日付が上():
    today = date.today()
    handovers = [
        make_handover(3, target_date=today - timedelta(days=1)),
        make_handover(2, target_date=today),
    ]
    groups = services.group_handovers_by_date(handovers)
    assert len(groups) == 2
    assert groups[0]["is_today"] is True
    assert groups[1]["is_today"] is False


def test_同じ日の中は重要度の高い順():
    handovers = [make_handover(3), make_handover(1), make_handover(2)]
    groups = services.group_handovers_by_date(handovers)
    assert [h.priority for h in groups[0]["handovers"]] == [1, 2, 3]


def test_同じ日の中は夕方の申し送りが上():
    handovers = [
        make_handover(1, shift=NIGHT_TO_DAY),   # 朝の申し送り（緊急）
        make_handover(3, shift=DAY_TO_NIGHT),   # 夕方の申し送り（経過観察）
    ]
    groups = services.group_handovers_by_date(handovers)
    # 重要度より勤務帯が先：新しい夕方の申し送りが上に来る
    assert [h.shift for h in groups[0]["handovers"]] == [DAY_TO_NIGHT, NIGHT_TO_DAY]


# ----- get_shift_context のテスト（時刻で切りかえる） -----
def test_日勤帯は夜勤から受けた申し送りを見て夜勤へ渡す申し送りを書く():
    context = services.get_shift_context(datetime(2026, 12, 14, 10, 0))   # 10時
    assert context["view_shift"] == NIGHT_TO_DAY
    assert context["view_date"] == date(2026, 12, 14)
    assert context["write_shift"] == DAY_TO_NIGHT
    assert context["write_date"] == date(2026, 12, 14)


def test_8時ちょうどから日勤帯():
    context = services.get_shift_context(datetime(2026, 12, 14, 8, 0))
    assert context["view_shift"] == NIGHT_TO_DAY


def test_18時ちょうどから夜勤帯で書く申し送りは翌日の日付():
    context = services.get_shift_context(datetime(2026, 12, 14, 18, 0))
    assert context["view_shift"] == DAY_TO_NIGHT
    assert context["view_date"] == date(2026, 12, 14)
    assert context["write_shift"] == NIGHT_TO_DAY
    assert context["write_date"] == date(2026, 12, 15)   # 翌朝に渡すので翌日


def test_深夜は前の日の夕方の申し送りを見る():
    context = services.get_shift_context(datetime(2026, 12, 15, 2, 0))   # 深夜2時
    assert context["view_shift"] == DAY_TO_NIGHT
    assert context["view_date"] == date(2026, 12, 14)    # 前の日の夕方に受けたもの
    assert context["write_shift"] == NIGHT_TO_DAY
    assert context["write_date"] == date(2026, 12, 15)   # 今朝渡すもの



# ----- describe_shift のテスト（どの勤務からどの勤務への申し送りか） -----
def test_朝の申し送りは昨日の夜勤から今日の日勤へ():
    today = date(2026, 12, 23)
    giver, receiver = services.describe_shift(today, NIGHT_TO_DAY, today)
    assert giver == "昨日の夜勤"
    assert receiver == "今日の日勤"


def test_夕方の申し送りは今日の日勤から今日の夜勤へ():
    today = date(2026, 12, 23)
    giver, receiver = services.describe_shift(today, DAY_TO_NIGHT, today)
    assert giver == "今日の日勤"
    assert receiver == "今日の夜勤"