# =============================================
# app.py：アプリの入り口
# Javaの Controller にあたる。
# 「どのURLに来たら、どの画面を表示するか」を書く
# =============================================
import os
from datetime import date

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, url_for
from flask_migrate import Migrate

import db as repo          # Repository（db.py）。models の db と名前がぶつからないように repo と呼ぶ
import services            # Service（services.py）
from forms import PatientForm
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


# ターミナルで「python -m flask --app app seed」と打つと、初期データを入れる
@app.cli.command("seed")
def seed_command():
    seed_data()


# ===== 今日の申し送り一覧 =====
@app.route("/")
def index():
    # 確認用に、データベースに入っている件数を数える（段階5で消す）
    counts = {
        "patients": repo.count_patients(),
        "tags": repo.count_tags(),
        "handovers": repo.count_handovers(),
    }
    return render_template("index.html", counts=counts)


# ===== 患者一覧 =====
# Javaの @GetMapping("/patients") にあたる
@app.route("/patients")
def patients():
    cards = services.get_patient_cards()
    return render_template(
        "patients.html",
        cards=cards,
        today_text=services.format_date_jp(date.today()),
    )


# ===== 患者さんの登録 =====
# GET：空のフォームを表示する／POST：入力された内容を保存する
# Javaの @GetMapping と @PostMapping を1つにまとめた形
@app.route("/patients/new", methods=["GET", "POST"])
def patient_new():
    form = PatientForm()

    # validate_on_submit()：POST で送られてきて、入力チェックも OK なら True
    # Javaの if (!result.hasErrors()) { ... } にあたる
    if form.validate_on_submit():
        services.create_patient(form)
        flash("患者さんを登録しました")   # 次の画面に1回だけ出すメッセージ
        return redirect(url_for("patients"))  # 一覧にもどる（Javaの "redirect:/patients"）

    # 最初の表示、または入力チェックでエラーがあったときは、フォームを表示する
    return render_template("patient_form.html", form=form, title="患者さんを登録")


# ===== 患者さんの編集 =====
# <int:patient_id>：URL の数字を patient_id として受け取る（Javaの @PathVariable にあたる）
@app.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
def patient_edit(patient_id):
    patient = repo.find_patient(patient_id)

    # obj=patient：今の情報をフォームに最初から入れておく
    form = PatientForm(obj=patient)

    if form.validate_on_submit():
        services.update_patient(patient, form)
        flash(f"{patient.name}さんの情報を保存しました")
        return redirect(url_for("patients"))

    return render_template("patient_form.html", form=form, title="患者さんの情報を編集")


# このファイルを直接実行したときだけ、開発用サーバーを起動する
# host を指定していないので、自分のパソコン（localhost）からしか見られない
# port=5001：ジャーナルアプリ（5000番）とぶつからないように番号を変える
if __name__ == "__main__":
    app.run(debug=True, port=5001)