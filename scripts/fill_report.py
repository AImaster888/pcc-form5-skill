# -*- coding: utf-8 -*-
"""產出當日監造報表。

用法：
    python fill_report.py <daily.json>

daily.json 內含當日變動欄位（天氣、進度、五大段落等）。
固定欄位由 project.json 提供，daily 同名欄位可覆寫。
輸出到 daily/監造報表_YYYY-MM-DD.docx。
"""
import sys, io, json, os, re
from datetime import datetime, date
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from docxtpl import DocxTemplate

# 自動偵測 repo 根目錄（scripts/ 的上一層）
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "監造報表_範本.docx"
PROJECT = ROOT / "project.json"
OUT_DIR = ROOT / "daily"

WEEKDAY_TW = ["一", "二", "三", "四", "五", "六", "日"]

# 所有需要填的 key（缺的話填空字串，避免 jinja 報錯）
ALL_KEYS = [
    "report_no",
    "weather_am", "weather_pm",
    "date_year", "date_month", "date_day", "weekday",
    "project_name",
    "contract_days", "start_date", "planned_end_date", "actual_end_date",
    "change_count", "extend_days",
    "contract_amount_original", "contract_amount_changed",
    "progress_planned", "progress_actual",
    "section1", "section2", "section3",
    "section4_check", "section4_check_note", "section4_other",
    "section5",
    "signature",
    "box_done", "box_undone",
]


def parse_date(s):
    """接受 YYYY-MM-DD / YYYY/MM/DD / 民國 YYY/MM/DD / YYY-MM-DD。回傳 (year_str, month, day, weekday_idx)。"""
    if not s:
        d = date.today()
        return str(d.year - 1911), d.month, d.day, d.weekday()
    s = s.strip()
    m = re.match(r"^(\d{2,4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if not m:
        raise ValueError(f"日期格式無法解析：{s}")
    y, mo, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
    # 西元換民國
    if y >= 1911:
        roc_y = y - 1911
        ad_y = y
    else:
        roc_y = y
        ad_y = y + 1911
    wd = date(ad_y, mo, dd).weekday()
    return str(roc_y), mo, dd, wd


def main():
    if len(sys.argv) < 2:
        print("用法: python fill_report.py <daily.json>")
        sys.exit(1)
    daily_path = Path(sys.argv[1]).resolve()
    daily = json.loads(daily_path.read_text(encoding="utf-8-sig"))

    # 多工程偵測：若 daily 檔在 daily/<project_id>/ 子資料夾，自動套用 projects/<project_id>.json
    project_id = None
    if daily_path.parent.parent == OUT_DIR.resolve():
        project_id = daily_path.parent.name
        project_cfg = ROOT / "projects" / f"{project_id}.json"
        if not project_cfg.exists():
            print(
                f"錯誤：daily 檔位於 daily/{project_id}/，"
                f"但找不到對應的工程設定 projects/{project_id}.json",
                file=sys.stderr,
            )
            sys.exit(2)
    else:
        project_cfg = PROJECT  # 根目錄單一 project.json（向後相容）

    project = json.loads(project_cfg.read_text(encoding="utf-8-sig"))

    # 合併：daily 覆寫 project
    ctx = {**project, **daily}

    # 日期處理：daily.date 字串 → year/month/day/weekday
    if "date" in ctx:
        y, mo, dd, wd = parse_date(ctx["date"])
        ctx.setdefault("date_year", y)
        ctx.setdefault("date_month", str(mo))
        ctx.setdefault("date_day", str(dd))
        ctx.setdefault("weekday", WEEKDAY_TW[wd])

    # 休息日：rest_day=true 時自動填入無施工內容，所有章節留白或填「無」
    if ctx.get("rest_day") is True or str(ctx.get("rest_day", "")).lower() == "true":
        ctx.setdefault("section1", "本日休息，無施工。")
        ctx.setdefault("section2", "本日無施工。")
        ctx.setdefault("section3", "本日無材料查核。")
        ctx.setdefault("section4_check", "")
        ctx.setdefault("section4_check_note", "無")
        ctx.setdefault("section4_other", "無")
        ctx.setdefault("section5", "無")

    # （一）施工前檢查勾選：section4_check = "完成" / "未完成" / ""
    chk = (ctx.get("section4_check") or "").strip()
    ctx["box_done"] = "☑" if chk == "完成" else "□"
    ctx["box_undone"] = "☑" if chk == "未完成" else "□"

    # section5 預設「無」
    if not ctx.get("section5", "").strip():
        ctx["section5"] = "無"

    # 補上缺的 key
    for k in ALL_KEYS:
        ctx.setdefault(k, "")

    # 輸出資料夾：跟 daily 檔同一層（支援多工程子資料夾）
    out_dir = daily_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    # 輸出檔名（西元）
    if "date" in daily:
        m = re.match(r"^(\d{2,4})[-/](\d{1,2})[-/](\d{1,2})$", daily["date"].strip())
        y = int(m.group(1))
        if y < 1911:
            y += 1911
        fname_date = f"{y:04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    else:
        fname_date = date.today().isoformat()
    out_path = out_dir / f"監造報表_{fname_date}.docx"

    doc = DocxTemplate(str(TEMPLATE))
    doc.render(ctx)
    try:
        doc.save(str(out_path))
    except PermissionError:
        print(
            f"錯誤：無法寫入 {out_path.name}。\n"
            f"此檔目前可能正開啟於 Word（被鎖住），請先關閉該視窗再重跑。\n"
            f"完整路徑：{out_path}",
            file=sys.stderr,
        )
        sys.exit(2)
    print(f"OK -> {out_path}")


if __name__ == "__main__":
    main()
