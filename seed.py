# =============================================
# seed.py：最初に入れておくデータ
# 項目10個と、架空の患者さん・申し送りを入れる
# ※ 名前や内容はすべて架空のもの
# =============================================
from datetime import date

from models import DAY_TO_NIGHT, NIGHT_TO_DAY, Handover, Patient, Tag, db

# 項目（画面に並べる順番で書く）
TAG_NAMES = [
    "せん妄", "転倒・転落", "疼痛", "出血", "発熱",
    "不眠", "ドレーン", "血糖", "点滴トラブル", "その他",
]

# 架空の患者さん（部屋番号, 名前, 年齢, 主な病名, 担当看護師）
PATIENTS = [
    ("301", "渡辺 美代子", 84, "心不全", "山本"),
    ("302", "中村 一", 69, "COPD", "山本"),
    ("303", "加藤 さくら", 45, "乳がん術後1日目", "山本"),
    ("304", "吉田 勇", 80, "脳梗塞", "山本"),
    ("305", "佐藤 一郎", 78, "肺炎", "山本"),
    ("306", "山口 和子", 73, "大腿骨骨折", "田中"),
    ("307", "松本 誠", 62, "肝硬変", "田中"),
    ("308", "伊藤 健太", 54, "胃がん術後2日目", "田中"),
    ("309", "井上 文子", 88, "尿路感染症", "田中"),
    ("310", "小林 正", 71, "糖尿病", "山本"),
    ("311", "木村 陽子", 58, "大腸がん", "田中"),
    ("312", "高橋 花子", 65, "膵臓がん", "田中"),
]

# 架空の申し送り
# （部屋番号, 重要度, 項目, 内容, 依頼, 対応済みか, 書いた人, 勤務帯）
HANDOVERS = [
    # ----- 朝の申し送り（夜勤 → 日勤） -----
    ("305", 1, ["転倒・転落"],
     "2:30ごろ、ベッドサイドで転倒しているところを発見。頭部を打撲。当直医の指示で頭部CTを撮影し、異常なし。日勤でも意識レベルと手足の動きの観察をお願いします。",
     "9時に主治医へ転倒とCT結果を報告", False, "山本", NIGHT_TO_DAY),
    ("312", 2, ["疼痛", "不眠"],
     "夜間ずっと痛みが強く、ほとんど眠れず。レスキュー薬を3回使用。ナースコールも頻回でした。",
     "緩和ケアチームに鎮痛薬の調整を相談", False, "田中", NIGHT_TO_DAY),
    ("308", 2, ["出血", "ドレーン"],
     "創部から少量の出血があり、当直医が診察。ガーゼ交換で様子を見ています。ドレーン排液は淡血性で、夜間に80mL。",
     "回診で主治医に創部を見てもらう", True, "田中", NIGHT_TO_DAY),
    ("301", 3, ["せん妄"],
     "0時ごろ落ち着かず、点滴を触る様子あり。声かけで落ち着き、薬は使っていません。",
     None, False, "山本", NIGHT_TO_DAY),
    ("310", 3, ["血糖"],
     "22時の血糖が245で、指示どおりインスリンを追加。朝食前の値を日勤で確認してください。",
     None, False, "山本", NIGHT_TO_DAY),

    # ----- 夕方の申し送り（日勤 → 夜勤） -----
    ("303", 2, ["疼痛"],
     "術後1日目。創部の痛みが強く、日中に鎮痛薬を2回使用。夕方からは落ち着いています。",
     "21時に鎮痛薬の効果を確認", False, "佐々木", DAY_TO_NIGHT),
    ("309", 3, ["発熱"],
     "14時に38.2℃。指示どおりクーリングをして、17時には37.6℃まで下がりました。",
     None, False, "佐々木", DAY_TO_NIGHT),
]


def seed_data():
    """初期データを入れる。すでに入っていたら何もしない"""

    # 項目が1つでもあれば、もう入れたことがあるので止める（2回入らないように）
    if Tag.query.count() > 0:
        print("初期データはすでに入っています。何もしませんでした。")
        return

    # --- 項目を入れる ---
    tags = {}  # 項目名 → Tag の対応
    for order, tag_name in enumerate(TAG_NAMES, start=1):
        tag = Tag(name=tag_name, sort_order=order)
        db.session.add(tag)
        tags[tag_name] = tag

    # --- 患者さんを入れる ---
    patients = {}  # 部屋番号 → Patient の対応
    for room, name, age, diagnosis, nurse in PATIENTS:
        patient = Patient(
            room_number=room, name=name, age=age,
            diagnosis=diagnosis, nurse_name=nurse,
        )
        db.session.add(patient)
        patients[room] = patient

    # --- 申し送りを入れる（日付は今日） ---
    for room, priority, tag_names, content, request_text, done, writer, shift in HANDOVERS:
        handover = Handover(
            patient=patients[room],
            date=date.today(),
            shift=shift,
            priority=priority,
            content=content,
            request_text=request_text,
            request_done=done,
            written_by=writer,
            tags=[tags[t] for t in tag_names],
        )
        db.session.add(handover)

    # まとめて保存する
    db.session.commit()
    print(f"初期データを入れました：項目{len(TAG_NAMES)}個、患者さん{len(PATIENTS)}人、申し送り{len(HANDOVERS)}件")