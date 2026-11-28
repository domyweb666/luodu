# 蘿蔔小孩繪本

給 2 到 5 歲孩子的自製繪本工具（範本是 2 歲版）。寫好劇本，用 AI 畫圖，腳本把字和注音排上去，輸出影印店可以直接印的 PDF。印出來裁成 A5、護貝、打洞串活頁環，就是一本翻不爛的書。

這個資料夾裡有五本我做過的書，《誰的尾巴？》是目前定版的範本，做新書就複製它來改。

## 用 Claude Code 的快速開始

有 [Claude Code](https://claude.com/claude-code) 的話，不用看下面的手動步驟，Claude 會帶你做。

1. **下載這個 repo**：在 GitHub 頁面按綠色的「Code」→「Download ZIP」，解壓縮到你找得到的地方。會用 git 的話，`git clone` 也可以。
2. **在下載的資料夾開 Claude Code**：要開在最外層、看得到 `繪本` 資料夾的那一層（同一層還有一個 `.claude` 資料夾，Mac 預設會隱藏它，看不到沒關係），繪本 skill 才會自動載入。
3. **跟 Claude 說「幫我做繪本」**。

第一次用時，Claude 會先檢查電腦缺什麼，帶你補齊：

- 裝 Python 套件，提醒你裝思源黑體
- 問你幾個問題：怎麼稱呼你、孩子在書裡叫什麼、幾歲、誰念書給孩子聽。答案存成 `繪本/我的設定.md`，只留在你的電腦
- 選產圖方式：OpenAI API（照張數付費，設定最簡單）或 Codex CLI（用 ChatGPT 帳號，要另外裝 Node.js 和 Codex）。用 OpenAI API 的話，Claude 會幫你建好 `繪本/.env`、打開記事本，你把 API key 貼在 `OPENAI_API_KEY=` 後面存檔就好（申請方式見下面「設定 API key」）

設定好之後，一本書大概是這樣進行：Claude 先跟你確認孩子的程度，寫劇本給你看。你點頭才開始產圖，產角色母版給你看，你點頭才產每一頁，最後組成 PDF。每一關都要你確認，因為產圖要花錢，劇本改兩次就白花好幾張圖。

## 你需要準備

（以下是不用 Claude Code、自己手動操作的說明。指令都在 `繪本` 資料夾裡跑；Mac 把 `python` 換成 `python3`。）

1. **Python 3.10 以上**，再裝兩個套件：
   ```powershell
   python -m pip install -r requirements.txt
   ```
2. **字型**：思源黑體繁體版 Bold（`SourceHanSansTC-Bold.otf`）。到 [Adobe 的下載頁](https://github.com/adobe-fonts/source-han-sans/releases) 下載 TC 版裝進電腦，或直接把字型檔放進這裡的 `fonts/` 資料夾（自己建）。
3. **畫圖用的帳號**，二選一：
   - **OpenAI API key**：到 [OpenAI 平台](https://platform.openai.com/api-keys) 建立，帳號要先儲值。照張數計費，一本 10 面的書加上角色母版大約 11 張，重畫的另外算。
   - **Codex CLI**：用 ChatGPT 帳號登入，不另外計費，但每天能產的張數有限（Go 方案一天大約 15 張）。

## 設定 API key

1. 到 [OpenAI API keys 頁面](https://platform.openai.com/api-keys) 登入，按「Create new secret key」，複製那串 `sk-` 開頭的文字。key 只會顯示一次。
2. 到 OpenAI 的 Billing 頁面儲值。新帳號第一次用圖片模型，可能要先完成組織驗證（Verify Organization），不然會出現 403 錯誤。
3. 把 `繪本/.env.example` 複製一份，改名成 `.env`（放在同一個資料夾），用記事本打開，把 key 貼在等號後面，不要加引號：

   ```
   OPENAI_API_KEY=sk-你的key
   ```

4. 檢查設定對不對：

   ```powershell
   python tools/check_setup.py
   ```

   想確認 key 真的能用，加上 `--test-image` 會產一張低畫質測試圖（會花一點錢）。

`.env` 只存在你的電腦，不會被上傳。沒填 key 的話，腳本會改用 Codex CLI。

想先省錢試構圖，可以把 `OPENAI_IMAGE_QUALITY` 改成 `low`，構圖確定了再改回 `high` 重產。

## 做一本新書

以下指令都在書的資料夾裡跑（例如 `cd 誰的尾巴`）。

1. **複製範本**：把 `誰的尾巴/` 整個資料夾複製一份，改成新書名。
2. **寫劇本**：改 `劇本.md`。一句 3 到 6 個字，每面 1 到 2 句。要讓小孩猜的那一面排在奇數面（右頁），答案放下一面，翻過去才看得到。
3. **改產圖腳本**：打開 `ai/gen.py`，改角色描述（`CHARS`）、角色母版（`MASTER`）和每一面的畫面（`PAGES`）。prompt 用英文寫。
4. **先產角色母版**，看過滿意再往下：
   ```powershell
   python ai/gen.py master
   ```
   母版存在 `ai/master.png`。之後每一頁都會附上這張圖，讓角色長得一樣。
5. **產內頁**（一次 3 張同時跑）：
   ```powershell
   python ai/gen.py
   ```
   只想重畫某幾張，就寫檔名：`python ai/gen.py p4 p5`。
6. **放大**到印刷用的尺寸：
   ```powershell
   python ai/upscale.py
   ```
7. **改 `book.json`**：每一面的文字、注音對照表。書裡出現沒寫注音的字，組書時會跳警告。
8. **組書**：
   ```powershell
   python ../tools/make_book.py book.json
   ```
9. **檢查**：先看 `out/檢查_翻頁預覽.png`，確認懸念頁在右邊、字沒壓到角色，再打開 PDF 看字和注音。

## 輸出的檔案

在每本書的 `out/` 裡：

| 檔案 | 用途 |
|---|---|
| `印刷_A5含出血_216x154.pdf` | 給影印店的主檔 |
| `印刷_A4單面含裁切線.pdf` | 7-11 或家用印表機印，自己沿線裁 |
| `平板_A5.pdf` | 在平板上看 |
| `檢查_翻頁預覽.png` | 照翻書順序排的跨頁，送印前看這張 |

PDF 沒有放進 GitHub，下載後跑一次組書就會產生。

## 資料夾裡有什麼

| 路徑 | 內容 |
|---|---|
| `tools/make_book.py` | 組書腳本：排字、注音、出血、裁切線 |
| `tools/imagegen.py` | 產圖模組：OpenAI API 和 Codex 兩種方式都在這裡 |
| `tools/check_setup.py` | 環境檢查：套件、字型、設定檔、API key 缺什麼 |
| `tools/sync_skills.py` | 改了經驗、原書、工具之後，同步進三支 skill |
| `tools/兒童繪本-印刷規格.md` | 尺寸、出血、紙張、裝訂 |
| `繪本製作經驗.md` | 做書流程和踩過的坑，做新書前先看 |
| `書/` | 《兒童繪本》原書全文：給兩歲到五歲做繪本的原理與流程 |
| `我的設定.範本.md` | 個人設定的範本。你的 `我的設定.md` 不會上傳 |
| `../.claude/skills/` | 三支繪本 skill：總管（企劃寫稿）、製作（產圖印製）、試讀（診斷升級） |
| `誰的尾巴/` | 定版範本：10 面，三次翻頁猜謎 |
| `小雲回家/` | 16 面，兩行字的版本 |
| `小晴的小鴨/`、`小熊的紅雨傘/`、`小芽的鞋子/` | 早期版本和沒做完的稿 |

## 常見問題

**角色每頁長得不一樣？** 確認 `ai/master.png` 存在，而且 `gen.py` 的 `CHARS` 寫得跟母版一致。

**角色腳踩到字？** prompt 要寫死構圖，例如「地平線在畫面 65% 高，下方 30% 只有空草地」。已經產好的圖可以用 `小雲回家/ai/upscale.py` 的 `LIFT` 往上移，不用重畫。

**組書時說找不到字型？** 照上面「你需要準備」第 2 點安裝思源黑體。

**API 回 401、403、404、429？** 錯誤訊息後面會附上原因，多半是 key 填錯、帳號還沒完成驗證、模型名稱打錯，或額度用完。
