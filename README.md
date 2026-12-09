# 公共工程監造報表自動填表 (pcc-form5-skill)

![CI](https://img.shields.io/github/actions/workflow/status/AImaster888/pcc-form5-skill/test.yml?branch=main&label=tests)
![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

> PCC Form 5 = 行政院公共工程委員會《公共工程監造報表》附表五
> Skill 對內對外都叫 `pcc-form5-skill`（觸發字保持「監造報表」等中文關鍵詞）

把語音轉文字或日報摘要丟給 AI，自動產生**附表五《公共工程監造報表》** docx 檔。
支援 **Claude Code** 與 **OpenAI Codex CLI** 兩個 AI 平台。

![預覽](assets/preview.jpg)

> 🎬 **一分鐘影片教學**：[講一段話，AI 幫你填好附表五](https://youtube.com/shorts/iTg5abx_8jg)（見〈[影片教學](#影片教學64-秒)〉）

> **版本**：v0.4.0（2026-12-09）｜版本歷程見 [CHANGELOG.md](CHANGELOG.md)
> **平台**：兩種用法——①**雲端**：手機、平板、Mac、PC 都能用（Claude App 或瀏覽器開 claude.ai/code），見〈[在工地用手機寫（雲端）](#在工地用手機寫雲端任何裝置)〉；②**裝在自己電腦**：目前只支援 Windows（PowerShell + Python 3.10+）。
> **授權**：MIT License — 請見 [LICENSE](LICENSE)。
> **範本來源**：附表五為**行政院公共工程委員會**公開表格，本專案僅做欄位佔位符化處理。
> **採用版次**：工程會 **[112.5.11 公共工程施工品質管理作業要點](https://www.pcc.gov.tw/content/index?eid=9077&type=C&lang=1)（現行最新版）附表五**。該頁沒有單獨列附表檔案，附表五收在「03-1120511-公共工程施工品質管理作業要點(完整版)」PDF 第 17 頁；112.5.11 修正對照表只動到附表二，附表五欄位與註 1～5 已和完整版逐字比對一致（查核日期 2026-12-08，另見[法規沿革](https://lawweb.pcc.gov.tw/LawContentSource.aspx?id=FL003734)）。工程會日後若改版附表五，以最新版為準。

---

## 影片教學（64 秒）

<a href="https://youtube.com/shorts/iTg5abx_8jg"><img src="assets/video-cover.jpg" width="240" alt="影片教學：公共工程監造報表講一段話就填好"></a>

▶️ **[【工程白話】公共工程監造報表不用再手打？講一段話，AI 幫你填好附表五](https://youtube.com/shorts/iTg5abx_8jg)**（YouTube Shorts，有中文字幕）

一分鐘看完每天怎麼用：

| 影片時間 | 內容 | 文件對照 |
|---|---|---|
| 0:00 | 收工不用手打，講一段話報表就出來 | [開始用](#4-開始用) |
| 0:06 | 口述示範：日期、天氣、預定／實際進度、施工項目、查驗 | [範例對話](#範例對話) |
| 0:18 | 拆進附表五欄位；沒講到的一項一項問，說「略過」就留空 | [範例對話](#範例對話) |
| 0:29 | 產出 Word 檔，再逐欄讀回核對，列出已填／未填 | [功能](#功能) |
| 0:36 | 不編造：進度沒講不推算、簽章欄印出來自己簽 | [功能](#功能) |
| 0:44 | 休息日一句「今天休息」 | [休息日只要一句話](#休息日只要一句話) |
| 0:50 | 這是 Claude Code 技能，到 GitHub 下載安裝就能用 | [快速安裝](#快速安裝windows-電腦) |

> 影片只講日常用法。第一次安裝請照下方〈快速安裝〉三步（clone → `setup.ps1` → 編輯 `project.json`）；想在工地用手機寫，看〈[在工地用手機寫（雲端）](#在工地用手機寫雲端任何裝置)〉。片中示範資料為虛構。

---

## 功能

- 🤖 把日報口述／摘要丟給 AI，自動抽欄位、填表、產 docx
- 🕘 一天分次講：早上、中午、下午隨時口述，AI 併成同一天一份；同一天重產另存 `_v2`、`_v3`，收工那份就是最終版，舊版保留
- ✅ 產出後自動逐欄驗證（`verify_report.py`）——AI 驗證通過才回報完成
- 🗓️ 固定欄位（工程名稱、契約金額、工期）一次設定，每日只問變動內容
- 🚫 休息日／國定假日一鍵生成（不用回答任何問題）
- 🛡️ 輸入驗證：key 打錯字、日期民國/西元混寫、進度超界都會被擋下並給修正指引
- 📋 本週工作表（weekly-progress）：口述「日期＋工項」直接產出週進度 markdown
- ✍️ 簽章欄保留空白，列印後手簽
- 🔄 民國年／西元年自動換算

---

## 快速安裝（Windows 電腦）

### 1. Clone repo

```powershell
git clone https://github.com/AImaster888/pcc-form5-skill.git C:\path\to\pcc-form5-skill
cd C:\path\to\pcc-form5-skill
```

> 路徑可自選；建議放在沒有空白、沒有中文字的位置。

### 2. 跑安裝腳本

```powershell
.\setup.ps1
```

此腳本會：
1. `pip install -r requirements.txt`（安裝 `python-docx`、`docxtpl`）
2. 複製 `project.example.json` → `project.json`（若不存在）
3. 缺 `templates\監造報表_範本.docx` 時自動重建
4. 把 `SKILL.md`（替換 `<PROJECT_PATH>` 為實際路徑後）安裝到 `C:\Users\<帳號>\.claude\skills\pcc-form5-skill\`

> 腳本**不會修改 repo 內任何檔案**，保留乾淨可發布狀態。

> 如果 PowerShell 擋執行：先跑 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`。

### 3. 編輯 project.json

填入你的工程資料：

```json
{
  "project_name": "OO 室內裝修案",
  "contract_days": "90",
  "start_date": "115/06/01",
  "planned_end_date": "115/08/29",
  "actual_end_date": "",
  "change_count": "0",
  "extend_days": "0",
  "contract_amount_original": "新臺幣 1,900,000 元整",
  "contract_amount_changed": ""
}
```

### 4. 開始用

**Claude Code 使用者**：
1. 重啟 Claude Code（讓新的 skill 載入）
2. 輸入「監造報表」即觸發

**Codex CLI 使用者**：
1. 在 repo 目錄執行 `codex`（Codex 會自動讀取 `AGENTS.md`）
2. 輸入「監造報表」即觸發

---

## 在工地用手機寫（雲端，任何裝置）

不用帶電腦：在工地拿手機口述，雲端跑完給你 Word 檔下載，回辦公室再列印、簽名。

**原理**：程式不在你的手機上跑，而是 Claude 的雲端電腦從 GitHub 抓你的 repo 來跑。
所以手機、平板、Mac、PC 都能用，只要能開 Claude App 的 **Code** 分頁，或用瀏覽器開 claude.ai/code。

**要同時具備四個條件**：

1. 你的工程設定檔已經放在 **GitHub** 上（雲端只讀得到 GitHub 上的東西）
2. 那個 repo 是**私有**的（裡面有真實工程資料）
3. Claude 付費方案，並在 Claude Code 連好 GitHub
4. 工地有網路

> 本 repo 是公開的，**工程設定檔刻意不上傳**（`.gitignore` 擋掉），所以直接用本 repo 在雲端會讀不到你的工程資料。要照下面做一份私有副本。

### 一次性設定

1. **建私有副本**：GitHub 右上角 **+** → **Import repository**，來源填
   `https://github.com/AImaster888/pcc-form5-skill.git`，可見性選 **Private**。
   （不要用 Fork：公開 repo 的 Fork 一定是公開的。）
2. **放工程設定檔**：在你的私有 repo 網頁上 **Add file → Create new file**，檔名 `project.json`，
   內容照上面〈3. 編輯 project.json〉的格式填，按 Commit。
   （用網頁新增不受 `.gitignore` 影響；用 git 指令的話要 `git add -f project.json`。）
3. **確認是私有**：repo 頁面名稱旁邊要顯示 **Private**。之後也一直維持私有。

### 每天使用

1. 手機開 Claude App → **Code** → 選你的私有 repo
2. 口述當日內容（例如「監造報表，5/19，上下午都晴……」），照 AI 追問回答
3. 第一次跑會先安裝套件（`pip install`），等它跑完
4. 產出後點 App 給的下載連結，把 docx 存到手機；回辦公室列印、簽名

**注意**：

- 雲端主機時區不是台灣，AI 會先跟你確認日期，照實回答即可
- 雲端每次都是全新環境，產出的檔案不會自動存回你的電腦，**記得下載**
- 改了工程設定（例如契約變更後金額），要改 GitHub 上那份，雲端才看得到

---

## 範例對話

```
你：監造報表 5/19
AI：日期確認：115/05/19（星期二）。請逐項提供：
    1. 一、工程進行情況：
    2. 天氣（上午/下午）：
    3. 進度% / 報表編號：
    ...
你：垃圾清運，上下午都晴，工人安全配備齊全
AI：[抽欄位 → 寫 daily/2026-05-19.json → 跑腳本 → 產出 docx]
    ✓ 產出 daily\監造報表_2026-05-19.docx
```

### 休息日只要一句話

```
你：0519 休息
AI：[自動填入「本日休息，無施工」等預設值 → 產出 docx]
```

---

## 專案結構

```
pcc-form5-skill/
├── README.md                            ← 本文件（快速上手）
├── 使用說明.md                          ← 詳細操作手冊（給日常使用者）
├── ARCHITECTURE.md                      ← 技術架構（給 fork / 維護者）
├── CHANGELOG.md                         ← 版本變更記錄
├── LICENSE                              ← MIT License
├── requirements.txt                     ← Python 執行依賴
├── requirements-dev.txt                 ← 開發/測試額外依賴（pytest）
├── setup.ps1                            ← Windows 一鍵安裝
├── .gitignore
├── .github/
│   └── workflows/test.yml               ← GitHub Actions CI（push 自動跑測試）
├── SKILL.md                             ← Claude Code skill 定義（流程＋路由）
├── AGENTS.md                            ← Codex CLI 入口（指向 SKILL.md）
├── docs/                                ← AI session 協議
│   ├── verification.md                  ← 驗收協議：什麼狀態才能回報完成
│   ├── judgment.md                      ← 判斷準則：進度%、文字底線、問還是猜
│   ├── maintenance.md                   ← 維護協議＋資料紅線清單
│   └── pitfalls.md                      ← 已知陷阱與教訓紀錄
├── project.example.json                 ← 工程設定範本（單工程模式）
├── project.json                         ← 本機工程設定（gitignored）
├── projects/                            ← 多工程模式：每個案子一個 json
│   └── example-project.json
├── templates/
│   ├── 附表五_公共工程監造報表.docx     ← 政府原始空白表
│   └── 監造報表_範本.docx               ← 帶 Jinja 佔位符的填表範本
├── scripts/
│   ├── build_template.py                ← 一次性產生 Jinja 範本
│   ├── fill_report.py                   ← 每日填表執行檔（含輸入驗證）
│   └── verify_report.py                 ← 產出後逐欄 read-back 驗證
├── tests/                               ← pytest 回歸測試（自給自足，23 個案例）
├── assets/                              ← README 截圖、demo 動畫
└── daily/
    ├── example-2026-05-17.json          ← 示範輸入（可下載直接測試）
    ├── <project_id>/                    ← 多工程模式：每個案子一個子資料夾
    │   └── YYYY-MM-DD.json
    └── (使用者產生的每日 docx，gitignored)
```

---

## 詳細用法 / 文件

- [使用說明.md](使用說明.md) — 日常使用者操作手冊（JSON 欄位表、休息日、換新工程、常見問題、流程圖）
- [ARCHITECTURE.md](ARCHITECTURE.md) — 技術架構（給 fork / 維護者：為什麼這樣設計、怎麼擴充欄位、已知限制）
- [docs/](docs/) — 給 AI session 的協議：[驗收](docs/verification.md)、[判斷準則](docs/judgment.md)、[維護＋資料紅線](docs/maintenance.md)、[陷阱與教訓](docs/pitfalls.md)
- [CHANGELOG.md](CHANGELOG.md) — 版本變更記錄

---

## 兩個 AI 平台的差別

| | Claude Code | Codex CLI |
|---|---|---|
| skill 檔 | `SKILL.md`（含 YAML frontmatter） | `AGENTS.md` |
| 安裝位置 | `~/.claude/skills/pcc-form5-skill/` | repo 根目錄（Codex 自動讀取） |
| 問答介面 | 結構化選項（`AskUserQuestion`） | 純文字一問一答 |
| 共用 | ✓ 同一套 Python 腳本、JSON、docx 範本 | |

功能完全等價，挑你習慣的平台用即可。

---

## 測試 / 試跑

### Smoke test

下載 repo 後，跑完 `setup.ps1`，可以直接跑：

```powershell
python scripts\fill_report.py daily\example-2026-05-17.json
```

應該會在 `daily\` 產出 `監造報表_2026-05-17.docx`。接著可跑逐欄驗證：

```powershell
python scripts\verify_report.py daily\example-2026-05-17.json
```

全部 ✓ 且 exit 0 代表產出內容與輸入一致。

### 自動化測試（pytest）

```powershell
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

28 個測試案例覆蓋：一般施工日、休息日、section5 預設值、民國年換算、勾選欄狀態、
輸入驗證（key 打錯字、日期範圍、進度數字）、同一天另存 `_vN`／`--force` 覆蓋、
verify_report 的通過/過期/不符/驗最新版路徑。
測試完全自給自足（假資料寫進 pytest tmp_path），不依賴 repo 內任何設定。
每次 push 到 GitHub，CI 也會自動跑這些（見 `.github/workflows/test.yml`）。

---

## 多工程模式

同時監造多個案子？skill 自動處理：

### AI 互動流程

打「監造報表」時，AI 會掃 `projects/`：

- **0 個** → 用根目錄 `project.json`（單工程模式，向後相容）
- **1 個** → 直接套用該唯一案子，不問
- **2+ 個** → 跳選單：「這份是哪個案子？○ 30024 / ○ 5024 / ○ 新建一個」
- **直接點名**（你打「監造報表 5024」）→ 直接套用 `projects/5024.json`
- **點到不存在的案號** → 問「找不到 X 案，要新建嗎？」
- **選「新建一個」** → 依序問 5 個欄位（案號、工程名稱、工期、開工日、契約金額），自動算預定完工日，寫入 `projects/<id>.json` 後接著填當日報表

### 檔案結構

```
projects/
├── 30024.json      ← 30024 案的固定資料
└── 5024.json       ← 5024 案的固定資料
daily/
├── 30024/
│   ├── 2026-05-18.json     ← 30024 案的當日輸入
│   └── 監造報表_2026-05-18.docx  ← 產出，自動進對應子資料夾
└── 5024/
    └── ...
```

`fill_report.py` 偵測 daily JSON 的父資料夾名稱 → 套用對應 `projects/<id>.json`、產出 docx 進同一層。完全零旗標、零設定。

---

## 貢獻

歡迎 PR：

- 加 macOS / Linux 安裝腳本（`setup.sh`）
- 補強欄位驗證
- 廠商版「施工日誌」skill（可開新 repo 或併入此 repo）

詳細變更請看 [CHANGELOG.md](CHANGELOG.md)。

---

## 免責聲明

本工具僅協助填表，不保證內容符合**所有機關**的監造報表審查標準。各機關可能有額外欄位要求，請依實際契約規定調整 `templates\附表五_公共工程監造報表.docx` 後重建範本（`python scripts\build_template.py`）。

正式報表的內容正確性由監造工程師負責。
