# Changelog

本檔案記錄專案版本變更。版本號遵循 [Semantic Versioning](https://semver.org/lang/zh-TW/)：
`主版本.次版本.修訂版本`（不相容改動 / 新功能 / bug 修復）。

## [Unreleased]

## [0.4.0] - 2026-12-09

### Added

- 一天分次講：早上、中午、下午都可以講，AI 把同一天的內容併進既有 daily JSON（新增／重述／更正分開處理，四之一勾選不一致時問使用者），收工產最終版；規則見 SKILL.md〈一天分次講〉
- `fill_report.py --force`：明確要求時覆蓋當天最新那一版、不另存（更早的版本不刪）

### Changed

- `fill_report.py` 同一天已有報表時**不再覆蓋**：依序另存 `_v2`、`_v3`…（號碼越大越新，舊版保留）；先寫暫存檔，成功才放到正式檔名
- `verify_report.py` 同一天有多版時驗號碼最大的那一版
- SKILL.md 第 3 步：同日已有 JSON 改為合併或只改指定欄位，不再先問「要覆蓋重產嗎」

## [0.3.4] - 2026-12-08

### Changed

- README 註明採用工程會「112.5.11 公共工程施工品質管理作業要點」（現行最新版）附表五，附官方頁面連結；附表五收在該頁「(完整版)」PDF，欄位與註 1～5 已逐字比對一致

## [0.3.3] - 2026-12-02

### Added

- README 新增〈影片教學（64 秒）〉：YouTube Shorts 連結、封面縮圖（`assets/video-cover.jpg`）、影片時間與文件章節對照表
- 使用說明.md 開頭加影片連結

## [0.3.2] - 2026-12-02

### Added

- README〈在工地用手機寫（雲端，任何裝置）〉：說明雲端用法（手機、平板、Mac、PC 皆可）、四個前提、用 Import repository 建私有副本、放工程設定檔、每天使用步驟與注意事項
- 使用說明.md 新增「方法 A2：在工地用手機」

### Changed

- 平台說明改為兩種用法：雲端任何裝置可用；裝在自己電腦目前只支援 Windows

### Fixed

- README 範例 `project.json`：115/06/01 開工、工期 90 天，預定完工日應為 115/08/29（原寫 08/30）
- README clone 網址 `<you>` 占位符改為實際網址

## [0.3.1] - 2026-12-02

拍教學影片前的文件校正，程式行為不變。

### Fixed

- **SKILL.md 範例違反「不可編造」**：使用者只說「磁磚 200 片進場合格」，範例卻寫成「CNS 標章合格」→ 改為「查驗合格」
- **使用說明.md 安裝方式**：原本叫人手動複製 SKILL.md（`<PROJECT_PATH>` 不會被替換，技能找不到腳本）→ 改為執行 `setup.ps1`；刪除「SKILL.md 與 AGENTS.md 內容等價」的過時說法
- **`projects/example-project.json` 預定完工日**：115/06/01 開工、工期 120 天，依「開工日＋工期−1 天」應為 115/09/28（原寫 09/30）
- **`<user>` 占位符**：README CI 徽章、AGENTS.md clone 網址、CHANGELOG 連結改為實際帳號
- **`.gitignore` 補 `weekly/`**：本週工作表含真實工程內容，避免誤 commit 到公開 repo

### Added

- README、使用說明標示版本號與日期

## [0.3.0] - 2026-07-06

第三版：驗證協議、輸入防呆、AI 制度文件。目標是讓較小的模型長期操作也穩定。

### Added

- **`scripts/verify_report.py`**：產出後逐欄 read-back 驗證（表頭日期/天氣/表報編號、固定欄位、進度%、五大段、勾選框）＋docx 新鮮度檢查＋已填/未填欄位清單。AI 工作流程規定 verify exit 0 才能回報完成
- **輸入驗證（fill_report.py）**：未知 key 報錯並列出合法清單（防 typo 默默漏填）、日期年份範圍檢查（民國 100–200，擋兩位數年與民國西元混寫）、進度欄 0–100 數字驗證（容忍尾端 %）、`section4_check` 三值限制；所有錯誤訊息含「下一步」指引；exit code 語意化（1 輸入／2 環境／3 缺套件）
- **`--project` 參數**：fill/verify 可明確指定工程設定檔（測試與特殊情境用）
- **`docs/` AI 協議四件組**：`verification.md`（驗收與回報標準）、`judgment.md`（進度%與文字品質判斷、正反例）、`maintenance.md`（改動權限分級＋公開 repo 資料紅線）、`pitfalls.md`（常見陷阱與教訓紀錄）
- **weekly-progress（本週工作表）**：口述「日期＋工項」產出週進度 markdown，不需 Python
- **測試擴充至 23 條**：完全自給自足（假資料寫進 tmp_path），涵蓋輸入驗證與 verify 各路徑

### Changed

- **SKILL.md 重寫**為「流程＋路由」：0–6 步工作流程（驗證為強制第 5 步）、同日報表覆蓋前先確認、`date` 必填與雲端時區注意、常見錯誤標準處置表；細節指引移入 `docs/`
- **AGENTS.md 瘦身**為薄檔：指向 SKILL.md＋Codex 環境差異三條（原本整份複製 SKILL.md，必然 drift）
- 指令範例改正斜線寫法（PowerShell 與 bash 通用）
- stdout/stderr 改用 `reconfigure` 就地切 UTF-8（修 Windows 錯誤訊息亂碼與雙重包裝問題）

### Fixed

- **CI 缺範本紅燈**：`templates/監造報表_範本.docx` 是 gitignored 生成物，workflow 沒有重建步驟，checkout 後必失敗。補 `build_template.py` 步驟；smoke test 加跑 verify_report
- 使用說明.md 欄位表補上 `section4_check`／`section4_check_note`；修正「daily 檔案不會被覆蓋」的錯誤描述（同日重跑會覆蓋）

## [0.2.0] - 2026-05-17

第二版：強化多工程支援、視覺化、文件。

### Added

- **多工程選案 AI 工作流**：skill 啟動時自動掃 `projects/`，2+ 個案子跳選單（含「新建一個」選項），新建時依序問 5 個欄位寫入 `projects/<id>.json`，自動計算預定完工日
- **多工程路徑路由**：`fill_report.py` 偵測 daily JSON 父資料夾，自動套用對應 `projects/<id>.json` 並把產出 docx 寫進同子資料夾
- **兩色 demo 配色**：自動填入欄位用顏色區分來源——`PROJECT_COLOR`（深藍 #1F4E79）= `project.json` 固定欄位，`DAILY_COLOR`（深綠 #548235）= daily JSON 變動欄位
- **README badge**：CI 狀態、License、Python 版本
- **README screenshot 區塊**：`assets/preview.jpg` 自動產出範本預覽
- **ARCHITECTURE.md**：技術設計決策文件

### Changed

- **四之一 / 五的欄位說明**改寫，從原本的「□完成 □未完成」乾話，補充：
  - 四之一是「廠商開工前的自主安衛檢查」，當日無施工時不勾、改寫「無」
  - 五補完範圍（重要事項紀錄、主辦機關指示、通知廠商辦理、其他配合事項）
- **setup.ps1 行為**改為「只動 `~/.claude/skills/`，不動 repo 內檔案」，保留 repo 乾淨可發布狀態
- **`templates/監造報表_範本.docx` 改 gitignored**（build 出來的產物，不該入庫）
- **stdout 移除 BOM**（`fill_report.py` 從 `utf-8-sig` 改回 `utf-8`）
- **Word 鎖檔錯誤**改為友善中文訊息（不再吐 Python traceback）

### Fixed

- 移除觸發詞「工程日報」（避免與廠商「施工日誌」混淆）
- LICENSE 年份改 `2026-present`

## 0.1.0 - 2026-05-16

> 本 repo 建立前的版本（首個 commit 即 v0.2.0），沒有對應的 tag。

第一版公開釋出。

### Added

- Claude Code skill（`SKILL.md`）與 OpenAI Codex CLI skill（`AGENTS.md`），共用同一套 Python 後端
- 一鍵安裝腳本 `setup.ps1`（pip 依賴、`project.json` 初始化、Jinja 範本自動重建、SKILL.md 部署到 `~/.claude/skills/`）
- 監造報表自動填表：
  - 五大段落（一～五）逐項詢問
  - 四之一勾選欄（`☑完成` / `☑未完成` / 留白）
  - 四之一備註欄（休息日填「無」）
  - section5 沒提自動填「無」
  - 簽章欄永遠留白（列印後手簽）
- 休息日／國定假日快速模式（`rest_day: true` 一鍵填入所有無施工預設值）
- 民國年 / 西元年自動換算（輸入接受 `115/05/17` 或 `2026/05/17`，輸出檔名一律用西元）
- 自動算星期幾
- 多工程支援：daily JSON 放在 `daily/<project_id>/` 子資料夾，自動套用 `projects/<project_id>.json`；放在 `daily/` 根目錄則用 `project.json`（向後相容）
- 跨平台路徑偵測：腳本用 `Path(__file__).resolve().parent.parent` 自動找到 repo 根目錄
- Word 鎖檔友善錯誤訊息（不再吐 traceback）
- pytest 測試套件（5 個案例：一般日、休息日、section5 預設、民國年換算、勾選欄）
- GitHub Actions CI（Windows runner，pytest + smoke test）

### Repository

- MIT License
- 工程會公開附表五範本內建（`templates/附表五_公共工程監造報表.docx`）
- 中文操作手冊（`使用說明.md`）
- 公開示範 daily JSON（`daily/example-2026-05-17.json`）

### Triggers

Claude Code / Codex 觸發詞：
- 「監造報表」、「監造日報」、「填監造表」、「今日監造」、「pcc-form5-skill」

（不含「工程日報」— 避免和廠商「施工日誌」混淆。）

[Unreleased]: https://github.com/AImaster888/pcc-form5-skill/compare/v0.3.3...HEAD
[0.3.3]: https://github.com/AImaster888/pcc-form5-skill/releases/tag/v0.3.3
[0.3.2]: https://github.com/AImaster888/pcc-form5-skill/releases/tag/v0.3.2
[0.3.1]: https://github.com/AImaster888/pcc-form5-skill/releases/tag/v0.3.1
[0.3.0]: https://github.com/AImaster888/pcc-form5-skill/releases/tag/v0.3.0
[0.2.0]: https://github.com/AImaster888/pcc-form5-skill/releases/tag/v0.2.0
