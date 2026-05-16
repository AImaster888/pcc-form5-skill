# Changelog

本檔案記錄專案版本變更。版本號遵循 [Semantic Versioning](https://semver.org/lang/zh-TW/)：
`主版本.次版本.修訂版本`（不相容改動 / 新功能 / bug 修復）。

## [Unreleased]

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

## [0.1.0] - 2026-05-16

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

[Unreleased]: https://github.com/<user>/pcc-form5-skill/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/<user>/pcc-form5-skill/releases/tag/v0.2.0
[0.1.0]: https://github.com/<user>/pcc-form5-skill/releases/tag/v0.1.0
