# =============================================
# app.py：アプリの入り口
# Javaの Controller にあたる。
# 「どのURLに来たら、どの画面を表示するか」を書く
# =============================================
import os
from datetime import date

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

import db as repo          # Repository（db.py）。models の db と名前がぶつからないように repo と呼ぶ
import services            # Service（services.py）
from forms import HandoverForm, PatientForm
from models import db
from seed import seed_data

# .env ファイルを読み込む（SECRET_KEY などの秘密の値が入っている）
load_dotenv()

# Flask のアプリを作る（Spring Boot のアプリ本体にあたる）
app = Flask(__name__)

# 秘密のキーを .env から読み込む（フォームの安全チェックなどに使う）
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")

# .env を作り忘れていたら、分かりやすいメッセージを出して止める
if not app.config["SECRET_KEY"]:
    raise RuntimeError(".env に SECRET_KEY がありません。.env を作ってください。")

# ブラウザに保存するクッキーの名前を、このアプリ専用にする
# （ジャーナルアプリと同じ「session」という名前だと、ぶつかってしまうため）
app.config["SESSION_COOKIE_NAME"] = "handover_session"

# データベースの場所：instance フォルダの中の handover.db
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///handover.db"

# データベースの道具をアプリとつなぐ
db.init_app(app)

# マイグレーション（テーブルの作成・変更の記録）を使えるようにする（Javaの Flyway にあたる）
migrate = Migrate(app, db)

# すべての POST に安全チェック（CSRF対策）をかける
csrf = CSRFProtect(app)


# ターミナルで「python -m flask --app app seed」と打つと、初期データを入れる
@app.cli.command("seed")
def seed_command():
    seed_data()


# ===== 今日の申し送り一覧 =====
@app.route("/")
def index():
    handovers = services.get_today_handovers()
    return render_template(
        "index.html",
        handovers=handovers,
        summary=services.summarize_handovers(handovers),   # 上に出す4つの件数
        today_text=services.format_date_jp(date.today()),
    )


# ===== 患者一覧 =====
@app.route("/patients")
def patients():
    cards = services.get_patient_cards()
    return render_template(
        "patients.html",
        cards=cards,
        today_text=services.format_date_jp(date.today()),
    )


# ===== 患者詳細（申し送りの経過） =====
# Javaの @GetMapping("/patients/{id}") にあたる
@app.route("/patients/<int:patient_id>")
def patient_detail(patient_id):
    patient = repo.find_patient(patient_id)
    groups = services.group_handovers_by_date(patient.handovers)
    return render_template("patient_detail.html", patient=patient, groups=groups)


# ===== 患者さんの登録 =====
# GET：空のフォームを表示する／POST：入力された内容を保存する
@app.route("/patients/new", methods=["GET", "POST"])
def patient_new():
    form = PatientForm()

    # validate_on_submit()：POST で送られてきて、入力チェックも OK なら True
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
    # 患者さんと項目の選択肢を入れる（入力チェックより前に入れておく必要がある）
    services.set_handover_choices(form)

    if form.validate_on_submit():
        services.create_handover(form)
        flash("申し送りを保存しました")
        return redirect(url_for("index"))

    # URL に ?patient_id=3 のように付いていたら、その患者さんを最初から選んでおく
    if request.method == "GET":
        form.patient_id.data = request.args.get("patient_id", default=0, type=int)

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
        return redirect(url_for("index"))

    # 最初に開いたときは、今付いている項目にチェックを入れておく
    if request.method == "GET":
        form.tag_ids.data = [tag.id for tag in handover.tags]

    return render_template("handover_form.html", form=form, title="申し送りを編集", handover=handover)


# ===== 申し送りの削除 =====
@app.route("/handovers/<int:handover_id>/delete", methods=["POST"])
def handover_delete(handover_id):
    handover = repo.find_handover(handover_id)
    services.delete_handover(handover)
    flash("申し送りを削除しました")
    return redirect(url_for("index"))


# ===== 依頼の「対応済み」⇔「未対応」を切りかえる =====
@app.route("/handovers/<int:handover_id>/toggle-request", methods=["POST"])
def handover_toggle_request(handover_id):
    handover = repo.find_handover(handover_id)
    services.toggle_request_done(handover)

    if handover.request_done:
        flash("依頼を「対応済み」にしました")
    else:
        flash("依頼を「未対応」にもどしました")

    # ボタンを押した画面にもどる（_anchor：同じカードの位置まで自動でスクロールする）
    # back は画面から送られてくる値。決まった2つ以外の行き先にはしない（安全のため）
    anchor = f"handover-{handover.id}"
    if request.form.get("back") == "patient":
        return redirect(url_for("patient_detail", patient_id=handover.patient_id, _anchor=anchor))
    return redirect(url_for("index", _anchor=anchor))


# このファイルを直接実行したときだけ、開発用サーバーを起動する
# host を指定していないので、自分のパソコン（localhost）からしか見られない
# port=5001：ジャーナルアプリ（5000番）とぶつからないように番号を変える
if __name__ == "__main__":
    app.run(debug=True, port=5001)