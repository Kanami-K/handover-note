# =============================================
# app.py：アプリの入り口
# Javaの Controller にあたる。
# 「どのURLに来たら、どの画面を表示するか」を書く
# =============================================
import os

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_migrate import Migrate

import db as repo          # Repository（db.py）。models の db と名前がぶつからないように repo と呼ぶ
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
# Javaの application.properties の spring.datasource.url にあたる
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///handover.db"

# データベースの道具をアプリとつなぐ
db.init_app(app)

# マイグレーション（テーブルの作成・変更の記録）を使えるようにする
# Javaの Flyway にあたる
migrate = Migrate(app, db)


# ターミナルで「flask --app app seed」と打つと、初期データを入れる
@app.cli.command("seed")
def seed_command():
    seed_data()


# 「/」（トップページ）に来たら、今日の申し送り一覧を表示する
# Javaの @GetMapping("/") にあたる
@app.route("/")
def index():
    # 確認用に、データベースに入っている件数を数える（段階5で消す）
    counts = {
        "patients": repo.count_patients(),
        "tags": repo.count_tags(),
        "handovers": repo.count_handovers(),
    }
    # templates/index.html に counts を渡して表示する
    # Javaの model.addAttribute("counts", counts) にあたる
    return render_template("index.html", counts=counts)


# このファイルを直接実行したときだけ、開発用サーバーを起動する
# host を指定していないので、自分のパソコン（localhost）からしか見られない
# port=5001：ジャーナルアプリ（5000番）とぶつからないように番号を変える
if __name__ == "__main__":
    app.run(debug=True, port=5001)