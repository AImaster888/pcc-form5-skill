# 維護協議：怎麼安全地改這個 repo

> 適用：任何不是「填當日報表」的修改——改設定、改文件、改程式、改範本。
> 本 repo 是**公開 repo**，每個 commit 全網可見。動手前先讀「資料紅線」一節。
> （日常填表產生的 `project.json`、`projects/*.json`、`daily/` 輸入與產出都被
> `.gitignore` 擋掉，只留在本機——這是刻意設計，不要「幫忙」把它們加進版控。）

## 0. 權限分級

### 可以自行改（改完跑對應驗證即可）

| 對象 | 驗證方式 |
|---|---|
| 本機 `daily/`、`projects/` 新增當日檔案（正常填表，gitignored 不入庫） | docs/verification.md |
| `docs/*.md` 修錯字、補教訓紀錄 | 讀回確認、路徑引用沒寫錯 |
| `tests/` 新增測試 | `python -m pytest tests/ -q` 全綠 |
| `.gitignore` 追加規則 | `git status` 確認效果 |

### 先問使用者，同意後才改

| 對象 | 為什麼 |
|---|---|
| 本機 `project.json`／`projects/<id>.json` 的欄位值 | 契約資料，錯了整批報表跟著錯 |
| `scripts/*.py` 的行為（輸入格式、輸出格式、驗證規則） | 下游 SKILL.md、測試、使用者資料都依賴它 |
| `templates/*.docx`、`build_template.py` | 範本壞了所有產出跟著壞 |
| SKILL.md 的工作流程步驟 | 這是使用者核可的作業程序 |
| `example-*` 示範檔 | 是公開文件的一部分，且必須維持假資料 |
| 刪除任何已追蹤的檔案 | 教訓：曾有「清理範例檔」刪掉測試依賴，CI 紅一個月（見 docs/pitfalls.md） |

### 一律禁止

- 把紅線資料 commit 進 repo（見下方紅線清單）。
- 直接 push main／自行 merge。一律開 feature branch 等使用者 review。
- 改本機資料檔來「讓驗證通過」——驗證失敗要修的是流程，不是資料。
- 填寫或模擬簽章欄。

## 1. 改工程設定檔（`project.json` / `projects/<id>.json`）的安全步驟

1. 先問使用者、拿到明確的新值（哪個欄位、改成什麼）。
2. 改 `contract_days` 或 `start_date` 時，**同步重算 `planned_end_date`＝開工日＋工期−1 天**，兩者一起改（腳本不會自動重算）。
3. 改完跑一次 `python scripts/verify_report.py <該案最新的 daily JSON>`——會失敗是正常的（docx 是舊設定產的），重點是看**新值有沒有被正確讀到**；使用者若要，重產當日報表。
4. 這些檔是 gitignored 本機資料，**不要**試圖 commit。

## 2. 改範本的安全步驟

1. 先問使用者，說清楚要改什麼、為什麼。
2. 原始空白表是 `templates/附表五_公共工程監造報表.docx`；Jinja 範本 `templates/監造報表_範本.docx` 是由 `python scripts/build_template.py` 生成的（gitignored）——**不要手動編輯生成物**，要改就改 `build_template.py` 再重跑它。
3. 重建後必跑 `python -m pytest tests/ -q`（測試會實際渲染並逐欄檢查）。
4. 拿 `daily/example-2026-05-17.json` 重產＋`verify_report.py` 過一遍才算完成。

## 3. 改 SKILL.md 之後（本機限定的隱藏步驟）

本機 Claude Code 實際載入的是 `~/.claude/skills/pcc-form5-skill/SKILL.md`
（`setup.ps1` 產生的副本，`<PROJECT_PATH>` 已替換成絕對路徑）。
**改了 repo 的 SKILL.md 卻沒重跑 `.\setup.ps1`，等於什麼都沒改。**
所以：改 SKILL.md → 提醒使用者（或經同意後自己）在 repo 根目錄重跑 `.\setup.ps1`，重啟 Claude Code 生效。

## 4. 踩坑教訓怎麼記

- 寫進 `docs/pitfalls.md` 的「教訓紀錄」段，格式：`日期｜現象｜根因｜修法/防線`，一條 ≤5 行。
- 只記「下次會再踩」的坑；一次性的手滑不記。
- 超過 15 條 → 把同類合併、過時的刪掉，合併前先問使用者哪些還有效。
- 若教訓大到影響流程（例如新增必做步驟），除了記錄，還要提議改 SKILL.md（走「先問使用者」流程）。

## 5. 資料紅線清單（公開 repo，逐項比對後才 commit）

**可以入庫**：
程式碼、測試（假資料）、文件、範本（政府公開表格）、`example-*` 示範檔（**必須是假資料**：
虛構案號、虛構工程名稱、示範用金額與進度）。

**絕對禁止入庫**：

| 類別 | 例子 |
|---|---|
| 真實工程資料 | 真實案號、真實工程名稱、真實契約金額/工期/日期、真實施工紀錄與缺失描述 |
| 個人身分 | 身分證字號、姓名（職稱可以）、電話、住址、email、車牌 |
| 機關內部 | 內部簽核意見、未公開的公文字號與內文、長官批示 |
| 憑證 | 任何 API key、token、密碼、連線字串 |
| 無關檔案 | 其他專案/私人檔案殘留 |

**自查步驟（每次 commit 前）**：

1. `git status` + `git diff --cached --stat`：確認沒有無關檔案或 gitignored 資料被 `git add -f` 夾帶。
2. 對每個新增/修改的檔案，逐項掃上表禁止類別；身分證字號可用
   `Grep pattern:[A-Z][12]\d{8}` 掃一次，電話可掃 `09\d{2}[- ]?\d{3}[- ]?\d{3}`。
3. 新增或修改 `example-*` 檔時，逐欄確認是虛構資料，不是從某個真實案子複製來的。
   拿不準「這段示範文字是不是抄自真實報表」→ 先問使用者再 commit。

## 6. commit 前 checklist（逐項照做）

1. `python -m pytest tests/ -q` 全綠（若改過 scripts/templates/tests）。
2. 紅線自查（上一節三步）。
3. `git status` 沒有意料之外的檔案。
4. commit 訊息：第一行做了什麼，內文為什麼＋影響範圍。
5. 在 feature branch 上，不在 main 上。
