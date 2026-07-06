---
name: pcc-form5-skill
description: 公共工程監造工具集。「監造報表」「監造日報」「填監造表」「今日監造」→ 產出附表五 docx；「本週工作表」「週進度」「本週工進」→ 產出本週工作進度表 markdown。「pcc-form5-skill」任意觸發。
---

# 監造報表自動填表 (pcc-form5-skill)

把使用者口述／打字的當日工地摘要，轉成 docx 監造報表（附表五）。
**這是正式工程文件：寧可留空給使用者手寫，不可編造任何內容。**

> **路徑說明**：`<PROJECT_PATH>` 是占位符，本機安裝時由 `setup.ps1` 換成 repo 絕對路徑。
> 在雲端 sandbox session 或直接讀 repo 檔案時，`<PROJECT_PATH>` 就是 repo 根目錄。

## 何時讀哪份文件（路由）

| 情境 | 讀這個 |
|---|---|
| 進度%怎麼填、段落文字怎麼寫、該問還是該猜、資料矛盾要不要停 | `<PROJECT_PATH>\docs\judgment.md` |
| 產出 docx 後怎麼驗收、什麼狀態才能回報「完成」 | `<PROJECT_PATH>\docs\verification.md` |
| 報錯了、行為怪怪的、想知道前人踩過什麼坑 | `<PROJECT_PATH>\docs\pitfalls.md` |
| 要改工程設定、範本、程式、SKILL.md 本身，或要刪檔 | `<PROJECT_PATH>\docs\maintenance.md`（**先讀再動手**） |

## 工作流程（監造報表）

總覽：`0 選案 → 1 解析摘要 → 2 逐項詢問 → 3 寫 daily JSON → 4 產出 → 5 驗證 → 6 回報`。
第 5 步不可省略：**`verify_report.py` exit 0 之前，禁止向使用者回報「完成」。**

### 0. 判斷哪一個工程

- 掃 `<PROJECT_PATH>\projects\` 內的 `*.json`（`example-*.json` 是示範檔，不算）：
  - **0 個** → 用根目錄 `project.json`（單工程模式；`setup.ps1` 會從 example 建立）。
    連 `project.json` 都沒有 → 走下方「新建案」流程。
  - **1 個** → 直接用，不要問。
  - **2+ 個** → 用 `AskUserQuestion` 問「這份是哪個案子？」，每案一個選項＋「新建一個案子」。
- 使用者摘要直接提到案號（例：「監造報表 5024」）：`projects/<id>.json` 存在就直接套用；
  不存在就問「找不到 `<id>` 這個案子，要新建嗎？」——**不要自己挑一個最像的**。
- **新建案**：依序問 5 個欄位寫入 `projects/<案號>.json`：
  1. 案號（當檔名）2. 工程名稱 3. 契約工期（天）4. 開工日期 5. 原契約金額（自由格式字串）。
  其餘欄位預設：`change_count`、`extend_days` 填 `"0"`；`actual_end_date`、`contract_amount_changed`
  填 `""`。`planned_end_date`＝開工日＋工期−1 天，**由你算好寫入**（腳本不會代算）。
- daily JSON 路徑：單工程模式 `daily\YYYY-MM-DD.json`；多工程模式 `daily\<案號>\YYYY-MM-DD.json`。
  產出 docx 進同一層資料夾。

### 1. 解析使用者摘要

把口述內容拆進欄位（欄位表見下）。沒提到的欄位標記「未填」，**不要編造、不要沿用舊 daily JSON 的內容**。

- 進度：「預定 18% 實際 17.5%」→ `"18.0"` / `"17.5"`（純數字字串，不帶 %）。
- 天氣：「上午晴下午雨」→ `weather_am: "晴"`, `weather_pm: "雨"`；整天同天氣就兩欄同值。
- section1：每項一行，前面加 `1.` `2.` 編號（JSON 內用 `\n` 分行）。
- 口語轉書面語可以，**添加事實不行**。品質底線與正反例見 `docs/judgment.md`。

### 2. 逐項詢問未填欄位

摘要裡已有的不再問；使用者回「無」「略」「跳過」就留空。順序：

1. `date` 2. `weather_am/pm`（一次問）3. `progress_planned/actual`（一次問）4. `report_no`
5. `section1` 6. `section2` 7. `section3` 8. `section4_check` 9. `section4_other` 10. `section5`

- 一～五段（含四之一、四之二）**每項都要問到**；第一次沒明確回答就換個說法再問一次，第二次仍未答才留空。
- 用 `AskUserQuestion` 把相關欄位併成同一題，每題給「無／略過」選項。
- **絕對不填簽章欄**：列印後手簽，範本沒有此欄位，使用者要求也要婉拒。
- 「進度跟昨天差不多」這類模糊回答＝沒回答，要追問數字（詳見 `docs/judgment.md`）。

### 3. 寫入 daily JSON

- **寫入前先查同日檔案**：看目標資料夾裡是否已有同日的 JSON 或 `監造報表_<西元日期>.docx`。
  已存在、且使用者這次不是明說要修改當日報表 → 先停下問「X/XX 已有報表，要覆蓋重產嗎？」。
  第 4 步會直接覆蓋同名檔，這個檢查**必須在產出之前做**。
- 檔名西元、UTF-8 無 BOM、字串內換行寫 `\n`。
- **`date` 欄位必須明確寫入**（`115/06/13` 或 `2026-06-13`，年份要完整）。
  不要依賴「沒給就用今天」：雲端容器時區非台灣，「今天」可能差一天。
  使用者只說「今天」→ 本機直接用今天日期；雲端 session 先向使用者確認日期。

### 4. 產出

```
python <PROJECT_PATH>/scripts/fill_report.py <daily_json_path>
```

（正斜線寫法在本機 PowerShell 與雲端 bash 都能跑；反斜線在 bash 會被吃掉。）

報錯的標準處置——以**錯誤訊息**為準對表，不要只看 exit code（自己做，不要丟給使用者）：

| 訊息 | 處置 |
|---|---|
| `ModuleNotFoundError`（exit 3） | `pip install -r requirements.txt` 後重跑（雲端每個新 session 都要） |
| 找不到範本（exit 2） | `python <PROJECT_PATH>/scripts/build_template.py` 重建後重跑 |
| 無法寫入 docx（exit 2） | 檔案被 Word 鎖住，請使用者關閉該 Word 視窗後你重跑 |
| 輸入資料錯誤（exit 1） | 錯誤訊息含「下一步」，照做修 daily JSON 後重跑 |
| 其他 | 查 `docs/pitfalls.md` |

### 5. 驗證（必做）

```
python <PROJECT_PATH>/scripts/verify_report.py <daily_json_path>
```

exit 0 才算成功。失敗處置、日期連續性檢查、完成的定義 → `docs/verification.md`。

### 6. 回報

輸出檔路徑用 markdown link＋**已填欄位清單＋未填欄位清單**（verify_report 已印好，照抄）。
未填的要點名，方便使用者列印後手寫。格式範本見 `docs/verification.md`。

## 欄位表

**固定欄位**（從 `project.json` 或 `projects/<id>.json` 帶入，不要問使用者）：
`project_name`、`contract_days`、`start_date`、`planned_end_date`、`contract_amount_original`。

**每日變動欄位**（daily JSON）：

| key | 說明 | 預設 / 規則 |
|---|---|---|
| `date` | 報表日期（民國或西元，年份完整） | **必填**（對你的要求；腳本沒給只警告不擋，見第 3 步） |
| `report_no` | 表報編號 | 沒給留空 |
| `weather_am` / `weather_pm` | 上午／下午天氣 | 沒給留空 |
| `progress_planned` / `progress_actual` | 預定／實際進度% | 純數字字串如 `"18.0"`；沒給留空，**不推算** |
| `extend_days` | 工期展延天數 | 沒給維持設定檔的 `0` |
| `actual_end_date` | 實際完工日期 | 未完工留空 |
| `change_count` | 契約變更次數 | 沒給就 `0` |
| `contract_amount_changed` | 變更後契約金額 | 沒變更留空 |
| `section1` | 一、工程進行情況 | 條列、`\n` 分行 |
| `section2` | 二、監督依設計圖說 | 沒提留空，不硬擠 |
| `section3` | 三、查核材料規格及品質 | 沒提留空，不硬擠 |
| `section4_check` | 四之一、廠商施工前檢查 | 只接受 `"完成"`/`"未完成"`/`""`；當日無施工就留 `""` |
| `section4_check_note` | 四之一備註 | 一般留空；`rest_day: true` 時腳本自動填「無」 |
| `section4_other` | 四之二、其他安衛督導 | 沒提留空 |
| `section5` | 五、其他約定監造事項 | 沒提→腳本自動填「無」 |
| `rest_day` | 休息日旗標 | `true` 時自動填無施工預設值 |

key 打錯字腳本會報錯並列出合法清單（防止內容默默消失），照訊息修正即可。

## 休息日快速處理

使用者說「休息」「今天休息」「無施工」「假日」等 → 不逐項問一～五段，直接：
確認日期與表報編號 → JSON 寫 `{"date": "...", "report_no": "...", "rest_day": true}`（表報編號沒有就省略）→ 跑第 4、5、6 步。
腳本自動填：一「本日休息，無施工。」二「本日無施工。」三「本日無材料查核。」
四之一留白＋備註「無」、四之二「無」、五「無」；天氣進度留空。

## 範例

使用者：
> 5/17，上午晴下午多雲，預定 18% 實際 17.5%，今天客廳油漆批土完成、主臥木地板鋪 50%、廚房磁磚進場。材料磁磚 200 片進場合格。安衛巡查正常。

產出 `daily\2026-05-17.json`（單工程模式）：

```json
{
  "date": "115/05/17",
  "weather_am": "晴",
  "weather_pm": "多雲",
  "progress_planned": "18.0",
  "progress_actual": "17.5",
  "section1": "1. 客廳油漆批土完成\n2. 主臥木地板鋪設 50%\n3. 廚房磁磚進場",
  "section2": "",
  "section3": "磁磚 200 片進場，CNS 標章合格。",
  "section4_other": "現場巡查正常。",
  "section5": ""
}
```

接著跑 fill_report → verify_report → 回報（含未填清單：表報編號、二、四之一勾選、四之一備註）。

## 安裝與環境

- **本機（Windows）**：repo 根目錄跑 `.\setup.ps1`（裝依賴＋初始化 project.json＋重建範本＋把
  SKILL.md 替換路徑後安裝到 `~/.claude/skills/pcc-form5-skill/`）。
  **改了 repo 的 SKILL.md 必須重跑 setup.ps1 才生效**。詳見 README.md。
- **雲端 sandbox**：每個新 session 第一次跑腳本前先 `pip install -r requirements.txt`；
  範本缺失時跑 `python scripts/build_template.py`。
- 改固定欄位（契約金額、工期等）：先讀 `docs/maintenance.md` 的安全步驟，先問使用者再改。
- 範本 `templates\監造報表_範本.docx` 是 `build_template.py` 的生成物（gitignored），不要手動編輯；
  重建流程見 `docs/maintenance.md`。

---

# 本週工作表 (weekly-progress)

把使用者口述的「日期＋工項」整理成 markdown 本週工作進度表。**不需 Python，AI 直接寫 markdown。**

## 觸發

「本週工作表」「週進度」「本週工進」「下週工作表」「本週工作」。

## 工作流程

0. **選案**：同監造報表第 0 步。
1. **算本週起始日（週一）**：取「製表日」（沒講就用今天，雲端要確認日期）回推到最近的週一。
   例：製表日 2026-06-04（四）→ 本週起始 2026-06-01（一）。
2. **解析口述**：接受「6/3 粗底、6/5 自平泥+水電完成、6/10 木地板」形式；
   同日多項用 `、` 分隔；超出本週日的日期拆到「下週預告」段；沒講的日期留 `—`，**不編造**。
3. **問三項表頭**（AskUserQuestion 一次問完，沒給留空）：製表日、製表時天氣、製表人或備註。
4. **寫入**：單工程 `<PROJECT_PATH>\weekly\YYYY-MM-DD.md`；多工程 `<PROJECT_PATH>\weekly\<案號>\YYYY-MM-DD.md`
   （檔名＝本週週一的西元日期，UTF-8 無 BOM）。檔案已存在 → 問「覆蓋／加 `_v2`／取消」。
5. **回報**：markdown link＋列出本週每天工項與下週預告（若有）。

## Markdown 格式範本

```markdown
# 本週工作表

- **案件**：{工程設定檔的 project_name，不要編造}
- **本週區間**：{民國年/MM/DD}（一）～ {民國年/MM/DD}（日）
- **製表日**：{民國年/MM/DD}（X）
- **製表時天氣**：{天氣或留空}

## 預計工作內容

| 日期 | 星期 | 預計工作 |
|---|---|---|
| 6/1 | 一 | {內容或 —} |
| ... | ... | ... |
| 6/7 | 日 | {內容或 —} |

## 下週預告（跨週工項才出現）

| 日期 | 星期 | 預計工作 |
|---|---|---|
| 6/10 | 三 | {內容} |
```

表頭民國紀年（115/06/01），檔名西元（2026-06-01.md）。
