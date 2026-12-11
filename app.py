# =============================================
# app.py：アプリの入り口
# Javaの Controller にあたる。
# 「どのURLに来たら、どの画面を表示するか」を書く
# =============================================
import os

from dotenv import load_dotenv
from flask import Flask, render_template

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


# 「/」（トップページ）に来たら、今日の申し送り一覧を表示する
# Javaの @GetMapping("/") にあたる
@app.route("/")
def index():
    # templates/index.html を画面として返す（Javaの return "index"; にあたる）
    return render_template("index.html")


# このファイルを直接実行したときだけ、開発用サーバーを起動する
# host を指定していないので、自分のパソコン（localhost）からしか見られない
# port=5001：ジャーナルアプリ（5000番）とぶつからないように番号を変える
# Javaの application.properties の server.port=5001 にあたる
if __name__ == "__main__":
    app.run(debug=True, port=5001)