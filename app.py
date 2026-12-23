# =============================================
# app.py：アプリの入り口
# Javaの Controller にあたる
# =============================================
import os
from datetime import timedelta

import click               # ターミナルのコマンドで「本当にいいですか？」と聞くための道具（Flask に入っている）
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

import db as repo          # Repository（db.py）
import services            # Service（services.py）
from forms import HandoverForm, PatientForm
from models import REQUEST_LABELS, SHIFT_TAB_LABELS, db
from seed import reset_demo_data, seed_data

# .env ファイルを読み込む（SECRET_KEY などの秘密の値が入っている）
load_dotenv()

app = Flask(__name__)

# 秘密のキーを .env から読み込む
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError(".env に SECRET_KEY がありません。.env を作ってください。")

# クッキーの名前をこのアプリ専用にする（ジャーナルアプリとぶつからないように）
app.config["SESSION_COOKIE_NAME"] = "handover_session"

# データベースの場所：instance フォルダの中の handover.db
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///handover.db"

db.init_app(app)
migrate = Migrate(app, db)   # マイグレーション（Javaの Flyway にあたる）
csrf = CSRFProtect(app)      # すべての POST に安全チェック


# ターミナルで「python -m flask --app app seed」と打つと、初期データを入れる
@app.cli.command("seed")
def seed_command():
    seed_data()


# ターミナルで「python -m flask --app app reset-demo」と打つと、
# 今のデータを全部消して、デモ用のデータを入れ直す（発表の前に使う）
@app.cli.command("reset-demo")
@click.confirmation_option(prompt="今のデータを全部消して、デモ用のデータを入れ直します。よろしいですか？")
def reset_demo_command():
    reset_demo_data()


def get_shift_and_date():
    """URL で指定された勤務帯と日付を取り出す。
    指定がなければ、今の時刻に合わせた勤務帯と日付にする
    （トップ画面と患者一覧の両方で使う）"""
    context = services.get_shift_context()

    # 勤務帯：URL で指定があればそれ、なければ今の時刻に合わせる
    shift = request.args.get("shift", context["view_shift"])
    if shift not in SHIFT_TAB_LABELS:
        shift = context["view_shift"]

    # 日付：URL で指定があればそれ、なければ今の時刻に合わせる
    target_date = services.parse_date(request.args.get("date"), context["view_date"])

    return shift, target_date, context


def redirect_to_handovers(shift, target_date, anchor=None):
    """申し送り一覧の、指定した勤務帯と日付の画面にもどる"""
    return redirect(url_for("index", shift=shift, date=target_date.isoformat(), _anchor=anchor))


# ===== 申し送り一覧（トップ） =====
@app.route("/")
def index():
    shift, target_date, context = get_shift_and_date()
    handovers = services.get_handovers(target_date, shift)

    return render_template(
        "index.html",
        handovers=handovers,
        summary=services.summarize_handovers(handovers),
        shift=shift,
        # タブの名前（例：朝｜昨日の夜勤 → 今日の日勤）
        shift_tabs=services.get_shift_tabs(target_date),
        # タブの下の説明文（例：昨日の夜勤から、今日の日勤への申し送りを表示しています）
        shift_note=services.get_shift_note(target_date, shift),
        request_label=REQUEST_LABELS[shift],
        target_date=target_date,
        date_text=services.format_date_jp(target_date),
        prev_date=target_date - timedelta(days=1),
        next_date=target_date + timedelta(days=1),
        # 今の時刻に合った画面を見ているかどうか（違うときは「今の申し送りにもどる」を出す）
        is_current=(shift == context["view_shift"] and target_date == context["view_date"]),
    )


# ===== 患者一覧 =====
# トップ画面と同じく、開いた時間に合わせた勤務帯の申し送りで表示する
@app.route("/patients")
def patients():
    shift, target_date, context = get_shift_and_date()
    cards = services.get_patient_cards(target_date, shift)

    return render_template(
        "patients.html",
        cards=cards,
        shift=shift,
        shift_tabs=services.get_shift_tabs(target_date),
        shift_note=services.get_shift_note(target_date, shift),
        target_date=target_date,
        date_text=services.format_date_jp(target_date),
    )


# ===== 患者詳細（申し送りの経過） =====
@app.route("/patients/<int:patient_id>")
def patient_detail(patient_id):
    patient = repo.find_patient(patient_id)
    groups = services.group_handovers_by_date(patient.handovers)
    return render_template("patient_detail.html", patient=patient, groups=groups)


# ===== 患者さんの登録 =====
@app.route("/patients/new", methods=["GET", "POST"])
def patient_new():
    form = PatientForm()
    if form.validate_on_submit():
        services.create_patient(form)
        flash("患者さんを登録しました")
        return redirect(url_for("patients"))
    return render_template("patient_form.html", form=form, title="患者さんを登録")


# ===== 患者さんの編集 =====
@app.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
def patient_edit(patient_id):
    patient = repo.find_patient(patient_id)
    form = PatientForm(obj=patient)
    if form.validate_on_submit():
        services.update_patient(patient, form)
        flash(f"{patient.name}さんの情報を保存しました")
        return redirect(url_for("patient_detail", patient_id=patient.id))
    return render_template("patient_form.html", form=form, title="患者さんの情報を編集")


# ===== 申し送りを書く =====
@app.route("/handovers/new", methods=["GET", "POST"])
def handover_new():
    form = HandoverForm()
    services.set_handover_choices(form)

    if form.validate_on_submit():
        services.create_handover(form)
        flash("申し送りを保存しました")
        return redirect_to_handovers(form.shift.data, form.date.data)

    if request.method == "GET":
        # URL に ?patient_id=3 のように付いていたら、その患者さんを最初から選んでおく
        form.patient_id.data = request.args.get("patient_id", default=0, type=int)
        # 今の時刻に合わせて、「次に渡す申し送り」の勤務帯と日付を最初から選んでおく
        context = services.get_shift_context()
        form.shift.data = context["write_shift"]
        form.date.data = context["write_date"]

    return render_template("handover_form.html", form=form, title="申し送りを書く", handover=None)


# ===== 申し送りの編集 =====
@app.route("/handovers/<int:handover_id>/edit", methods=["GET", "POST"])
def handover_edit(handover_id):
    handover = repo.find_handover(handover_id)
    form = HandoverForm(obj=handover)
    services.set_handover_choices(form)

    if form.validate_on_submit():
        services.update_handover(handover, form)
        flash("申し送りを保存しました")
        return redirect_to_handovers(handover.shift, handover.date)

    if request.method == "GET":
        form.tag_ids.data = [tag.id for tag in handover.tags]

    return render_template("handover_form.html", form=form, title="申し送りを編集", handover=handover)


# ===== 申し送りの削除 =====
@app.route("/handovers/<int:handover_id>/delete", methods=["POST"])
def handover_delete(handover_id):
    handover = repo.find_handover(handover_id)
    shift, target_date = handover.shift, handover.date
    services.delete_handover(handover)
    flash("申し送りを削除しました")
    return redirect_to_handovers(shift, target_date)


# ===== 依頼の「対応済み」⇔「未対応」を切りかえる =====
@app.route("/handovers/<int:handover_id>/toggle-request", methods=["POST"])
def handover_toggle_request(handover_id):
    handover = repo.find_handover(handover_id)
    services.toggle_request_done(handover)

    if handover.request_done:
        flash("依頼を「対応済み」にしました")
    else:
        flash("依頼を「未対応」にもどしました")

    anchor = f"handover-{handover.id}"
    if request.form.get("back") == "patient":
        return redirect(url_for("patient_detail", patient_id=handover.patient_id, _anchor=anchor))
    return redirect_to_handovers(handover.shift, handover.date, anchor)


# 自分のパソコン（localhost）の5001番で起動する
if __name__ == "__main__":
    app.run(debug=True, port=5001)