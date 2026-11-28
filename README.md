# 蘿讀：給 2 到 5 歲孩子的自製繪本

用 AI 畫圖，替家裡的孩子做紙本繪本。字和注音由腳本排上去，輸出影印店可以直接印的 PDF，印出來護貝、串活頁環。

## 用 Claude Code 的快速開始

1. 按綠色的「Code」→「Download ZIP」，解壓縮。
2. 在解壓縮出來的資料夾開 [Claude Code](https://claude.com/claude-code)（看得到 `繪本` 資料夾的那一層）。
3. 跟 Claude 說「幫我做繪本」。

第一次用時，Claude 會帶你裝好需要的東西、設定產圖方式（OpenAI API key 放在 `繪本/.env`，或用 ChatGPT 帳號的 Codex），再問孩子幾歲、誰念書給孩子聽，接著開始寫劇本。

完整說明、手動操作步驟、API key 申請方式：[繪本/README.md](繪本/README.md)

這個 repo 的 `index.html` 和 `ios-swiftui` 分支是「蘿讀」閱讀 app 的原型，跟做書無關。
