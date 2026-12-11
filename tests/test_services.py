# =============================================
# test_services.py：services.py の計算が正しいかを確かめるテスト
# Javaの JUnit のテストクラスにあたる
# データベースは使わず、テスト用の「にせの申し送り」で確かめる
# =============================================
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import services


def make_handover(priority, request_text=None, request_done=False,
                  target_date=None, created_at=None):
    """テスト用の、にせの申し送りを作る
    SimpleNamespace：好きな名前の値を持たせられる、かんたんな入れ物"""
    return SimpleNamespace(
        priority=priority,
        request_text=request_text,
        request_done=request_done,
        date=target_date or date.today(),
        created_at=created_at or datetime(2026, 12, 11, 8, 0),
    )


# ----- summarize_handovers のテスト -----
def test_重要度ごとの件数を数える():
    handovers = [
        make_handover(1),
        make_handover(2),
        make_handover(2),
        make_handover(3),
    ]
    summary = services.summarize_handovers(handovers)

    # assert：「こうなっているはず」を確かめる（Javaの assertEquals にあたる）
    assert summary["urgent"] == 1
    assert summary["action"] == 2
    assert summary["watch"] == 1


def test_未対応の依頼だけを数える():
    handovers = [
        make_handover(1, request_text="主治医へ報告", request_done=False),  # 未対応 → 数える
        make_handover(2, request_text="緩和ケアに相談", request_done=True),  # 対応済み → 数えない
        make_handover(3),                                                    # 依頼なし → 数えない
    ]
    summary = services.summarize_handovers(handovers)
    assert summary["open_requests"] == 1


def test_申し送りがなければ全部0():
    summary = services.summarize_handovers([])
    assert summary == {"urgent": 0, "action": 0, "watch": 0, "open_requests": 0}


# ----- group_handovers_by_date のテスト -----
def test_日付ごとにまとめて新しい日付が上():
    today = date.today()
    yesterday = today - timedelta(days=1)
    handovers = [
        make_handover(3, target_date=yesterday),
        make_handover(2, target_date=today),
    ]
    groups = services.group_handovers_by_date(handovers)

    assert len(groups) == 2
    assert groups[0]["is_today"] is True      # 1つ目が今日
    assert groups[1]["is_today"] is False     # 2つ目が昨日


def test_同じ日の中は重要度の高い順():
    handovers = [
        make_handover(3),
        make_handover(1),
        make_handover(2),
    ]
    groups = services.group_handovers_by_date(handovers)
    priorities = [h.priority for h in groups[0]["handovers"]]
    assert priorities == [1, 2, 3]