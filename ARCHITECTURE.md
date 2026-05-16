# 技術架構 (ARCHITECTURE)

本文件記錄 pcc-form5-skill 的設計決策與內部運作，供想 fork / 改造 / 維護的開發者參考。
日常使用請看 [README.md](README.md) 與 [使用說明.md](使用說明.md)。

---

## 整體分層

```
┌──────────────────────────────────────────────────┐
│  AI 對話層（人 ↔ AI）                            │
│  ├── SKILL.md     (Claude Code 用，含 frontmatter) │
│  └── AGENTS.md    (Codex CLI 用，純 markdown)     │
└────────────────────┬─────────────────────────────┘
                     │ AI 寫 JSON、呼叫 Python
                     ▼
┌──────────────────────────────────────────────────┐
│  資料層（JSON）                                   │
│  ├── projects/<id>.json   ← 每案的固定資料        │
│  └── daily/<id>/YYYY-MM-DD.json ← 每日變動資料    │
└────────────────────┬─────────────────────────────┘
                     │ fill_report.py 合併、渲染
                     ▼
┌──────────────────────────────────────────────────┐
│  範本層（docx）                                   │
│  ├── 附表五_公共工程監造報表.docx ← 政府原始空白表 │
│  └── 監造報表_範本.docx ← build_template.py 處理過  │
│                            插入 Jinja 佔位符      │
└────────────────────┬─────────────────────────────┘
                     │ docxtpl 套版
                     ▼
        daily/<id>/監造報表_YYYY-MM-DD.docx
```

---

## 為什麼這樣設計

### 1. 為什麼分「附表五」和「監造報表_範本」兩個 docx？

- **附表五.docx** = 工程會公開的原始表格，零佔位符，可隨時下載最新版覆蓋
- **監造報表_範本.docx** = `build_template.py` 從附表五產生、加上 `{{project_name}}` 等 Jinja 佔位符的填表範本

好處：機關更新表格時，使用者只需替換附表五原始檔、重跑 `build_template.py`，不用手動編輯佔位符。

### 2. 為什麼有些欄位用 `append()`、有些用 `replace_paragraph()`？

範本內欄位有兩種型態：

| 型態 | 範例 | 處理函式 |
|---|---|---|
| 空白格（值單獨成 run） | 開工日期、工程名稱 | `append()` — 直接追加新 run |
| 含固定文字的格（如「90 天」要在「天」前插值） | 契約工期、契約變更次數 | `replace_paragraph()` — 整段清空重寫 |

`replace_paragraph` 會保留第一個 run 的字型樣式（顏色除外），避免字體跑掉。

### 3. 為什麼分 PROJECT_COLOR / DAILY_COLOR 兩色？

純粹是**demo 用**，讓人一眼看出哪些欄位是設定檔帶入、哪些是當日打字。實際監造工程師交付前可改回黑色（編輯 `build_template.py` 把兩個 `RGBColor` 設成 `RGBColor(0,0,0)`）。

### 4. 為什麼簽章欄不能由 JSON 填？

`build_template.py` 中 R14 那行**完全沒有插入佔位符**：

```python
# R14 監造單位簽章：永遠保持空白，使用者列印後手簽，不接受任何 JSON 輸入
```

這是**設計上的故意**——監造責任要靠手簽落實，不能被自動化繞過。即使 JSON 有 `"signature": "XXX"`，因為範本沒佔位符，根本不會渲染。

### 5. 為什麼多工程用「路徑偵測」而不是 CLI 旗標？

`fill_report.py` 收到 daily JSON 路徑後檢查父資料夾：

```python
if daily_path.parent.parent == OUT_DIR.resolve():
    project_id = daily_path.parent.name  # daily/<id>/YYYY-MM-DD.json
    project_cfg = ROOT / "projects" / f"{project_id}.json"
else:
    project_cfg = PROJECT  # daily/YYYY-MM-DD.json，向後相容
```

好處：
- AI 不用記得加 `--project XXX` 旗標
- 「daily 跟 docx 永遠在同一層」的承諾不會破
- 單工程使用者完全不感知多工程功能

### 6. 為什麼 SKILL.md 用 `<PROJECT_PATH>` 占位符、AGENTS.md 用相對路徑？

| | SKILL.md | AGENTS.md |
|---|---|---|
| 載入位置 | `~/.claude/skills/pcc-form5-skill/SKILL.md` | repo 根目錄 |
| Claude 啟動時的 CWD | 不固定 | 不固定 |
| Codex 啟動時的 CWD | — | repo 根目錄（強制） |
| 路徑解法 | `<PROJECT_PATH>` 由 setup.ps1 替換成絕對路徑 | 直接用相對路徑 |

Codex 強制在 repo 根目錄啟動，可以信任 `cd` 已經 ok，所以相對路徑安全。Claude 不保證 CWD，所以全部要絕對路徑。

### 7. 為什麼 `setup.ps1` 不直接改 repo 內的 SKILL.md？

如果直接改，使用者執行完 setup 後，repo 內的 SKILL.md 會帶他本機路徑（如 `D:\me\stuff\...`），他 `git commit` 不小心就把私人路徑推上去。

設計成「只改部署副本 `~/.claude/skills/.../SKILL.md`」就避開這問題。Repo 永遠保持 `<PROJECT_PATH>` 占位符狀態。

### 8. 為什麼日期同時接受民國年和西元年？

監造慣例多用民國年（115/05/17），但西元年（2026-05-17）對程式更友善、檔案排序也對。腳本邏輯：

```python
y, mo, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
if y >= 1911:
    roc_y = y - 1911  # 西元 → 民國（顯示用）
    ad_y = y
else:
    roc_y = y  # 民國
    ad_y = y + 1911  # 民國 → 西元（算星期用）
```

**輸出檔名一律西元**（檔案排序、跨年比較才不會亂）。範本內顯示一律民國（符合公文慣例）。

---

## 重要檔案職責

| 檔案 | 職責 |
|---|---|
| `scripts/build_template.py` | 一次性。讀附表五原檔 → 插佔位符 → 寫範本檔。重跑會覆蓋範本。 |
| `scripts/fill_report.py` | 每日。讀 daily JSON + project JSON → docxtpl 渲染 → 寫產出 docx。 |
| `setup.ps1` | 一鍵安裝：pip → init project.json → 自動建範本 → 部署 SKILL.md。 |
| `SKILL.md` / `AGENTS.md` | AI 對話流程定義（哪些欄位、怎麼問、如何收尾）。 |
| `tests/test_fill_report.py` | pytest 回歸測試，覆蓋 5 個關鍵場景。 |
| `.github/workflows/test.yml` | CI：push 時自動跑 pytest + smoke test。 |

---

## 擴充指南

### 想新增欄位（例如「廠商代表」）

1. 在 `templates\附表五_公共工程監造報表.docx` 找到對應位置（如果還沒有就要先在 Word 加上）
2. 編 `scripts/build_template.py`，用 `append()` 或 `replace_paragraph()` 插入 `{{contractor_rep}}`
3. 編 `scripts/fill_report.py`，把 `contractor_rep` 加進 `ALL_KEYS` 與預設邏輯
4. 編 `SKILL.md` / `AGENTS.md` 的欄位表 + 問答流程
5. 在 `tests/test_fill_report.py` 加測試
6. 重跑 `python scripts/build_template.py` 重建範本
7. push → CI 自動驗證

### 想加 PDF 輸出

最簡單：`fill_report.py` 結尾加 `docx2pdf.convert(out_path)`，需要 Windows + Word。
若要跨平台：用 LibreOffice headless，但字型風險較高。

### 想拆分多人協作

`projects/*.json` 可以放共用 Git repo 各案資料，`daily/<id>/*.json` 放個人本機（git ignored）。或反過來。視團隊作業習慣。

---

## 已知限制

- **僅 Windows**：`setup.ps1` 是 PowerShell。Mac/Linux 要自己寫 `setup.sh` + 改 Word 鎖檔處理。
- **依賴 MS Word**：範本本身是 docx，python-docx 可建可改但不能轉 PDF。
- **單頁報表**：附表五就是一張表，本工具沒處理多頁／附件／照片黏貼。
- **AI 解讀靠提示**：使用者亂打或語意模糊時，AI 可能把欄位塞錯。pytest 只測程式邏輯、不測 AI 行為。
