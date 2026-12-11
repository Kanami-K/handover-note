// =============================================
// app.js：ブラウザの中で動くプログラム（JavaScript）
// Python はサーバー側で画面を作る係、
// JavaScript はできあがった画面の上で「押したとき」などに動く係
// =============================================


// ----- ① 削除の前に確認する -----

// data-confirm という印が付いたフォームを、画面の中から全部探す
// （Javaの「リストの中から条件に合うものを集める」にあたる）
document.querySelectorAll("form[data-confirm]").forEach((form) => {

  // フォームが送信されそうになったら、この中が動く
  // （Javaの addActionListener にあたる）
  form.addEventListener("submit", (event) => {
    const message = form.dataset.confirm;   // data-confirm="…" に書いた文を取り出す

    // confirm()：「OK」と「キャンセル」のある小さな画面を出す
    // キャンセルを押したら false になるので、送信を止める
    if (!window.confirm(message)) {
      event.preventDefault();               // 送信を止める（削除されない）
    }
  });
});


// ----- ② 患者一覧の絞り込みボタン -----

// data-filter が付いたボタンと、患者さんのカードを全部探す
const filterButtons = document.querySelectorAll("[data-filter]");
const patientCards = document.querySelectorAll(".patient-card");

filterButtons.forEach((button) => {

  // ボタンが押されたら、この中が動く
  button.addEventListener("click", () => {
    const filter = button.dataset.filter;   // "all"／"handover"／"open-request" のどれか

    // カードを1枚ずつ見て、表示するか隠すかを決める
    patientCards.forEach((card) => {
      let show = true;                      // まずは「表示する」にしておく

      if (filter === "handover") {
        // 今日の申し送りがある人だけ
        show = card.dataset.hasHandover === "yes";
      } else if (filter === "open-request") {
        // 日勤への依頼が未対応の人だけ
        show = card.dataset.openRequest === "yes";
      }

      card.hidden = !show;                  // hidden = true でカードを隠す
    });

    // 押したボタンだけ色を変える（ほかのボタンは元にもどす）
    filterButtons.forEach((otherButton) => {
      const selected = otherButton === button;
      otherButton.classList.toggle("is-selected", selected);
      otherButton.setAttribute("aria-pressed", selected ? "true" : "false");
    });
  });
});