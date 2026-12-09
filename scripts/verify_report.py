# -*- coding: utf-8 -*-
"""驗證已產出的監造報表 docx 內容與 daily JSON 一致。

用法：
    python verify_report.py <daily.json> [--project <project.json>]

fill_report.py 跑完後**必須**接著跑本腳本；「fill_report 沒報錯」不等於成功。
本腳本會重新計算預期內容，打開實際產出的 docx 逐欄比對，並列出：
    1. 每一項欄位比對結果（✓/✗）
    2. 已填／未填欄位清單（未填的提醒使用者列印後手寫）
    3. 同資料夾既有報表日期（供日期連續性人工檢查）
同一天有多版（_v2、_v3…）時，驗號碼最大的那一版。

Exit code：
    0 = 驗證通過（此時才可以向使用者回報「已完成」）
    1 = 內容不符或 docx 比 daily JSON 舊 → 重跑 fill_report.py 後再驗一次；
        若重跑後仍不符，範本或腳本可能壞了，回報使用者，不要硬說成功
    2 = 找不到 docx 或設定檔 → 先跑 fill_report.py
    3 = 缺 Python 套件 → pip install -r requirements.txt 後重跑
"""
import sys, re, argparse
from pathlib import Path

# 同 fill_report.py：就地改 UTF-8，不另建包裝
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

try:
    from docx import Document
except ImportError:
    print(
        "錯誤：缺少 Python 套件 python-docx。\n"
        "下一步：在 repo 根目錄執行 pip install -r requirements.txt 後重跑。",
        file=sys.stderr,
    )
    sys.exit(3)

# 與 fill_report.py 同資料夾，直接 import 共用邏輯
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fill_report import (  # noqa: E402
    build_context, latest_version, load_json, resolve_project_cfg, validate_daily,
)

# 使用者實際要填的每日欄位（用於已填／未填清單）
DAILY_REPORT_KEYS = [
    ("report_no", "表報編號"),
    ("weather_am", "上午天氣"),
    ("weather_pm", "下午天氣"),
    ("progress_planned", "預定進度%"),
    ("progress_actual", "實際進度%"),
    ("section1", "一、工程進行情況"),
    ("section2", "二、監督依設計圖說"),
    ("section3", "三、查核材料規格及品質"),
    ("section4_check", "四之一、施工前檢查勾選"),
    ("section4_check_note", "四之一、備註"),
    ("section4_other", "四之二、其他安衛督導"),
    ("section5", "五、其他約定監造事項"),
]


def norm(s):
    """比對前把所有空白字元拿掉（docx 內換行的呈現方式不穩定，不能拿來比）。"""
    return re.sub(r"\s+", "", str(s))


def main():
    ap = argparse.ArgumentParser(description="驗證監造報表 docx 內容")
    ap.add_argument("daily_json", help="當日欄位 JSON 檔路徑")
    ap.add_argument("--project", help="工程設定 JSON 路徑（不給則自動偵測）")
    args = ap.parse_args()

    daily_path = Path(args.daily_json).resolve()
    daily = load_json(daily_path, "daily JSON")
    validate_daily(daily, daily_path)
    daily.pop("signature", None)
    project_cfg = resolve_project_cfg(daily_path, args.project)
    project = load_json(project_cfg, "工程設定檔")

    try:
        ctx, fname_date = build_context(daily, project)
    except ValueError as e:
        print(f"錯誤：{e}", file=sys.stderr)
        sys.exit(1)

    base_path = daily_path.parent / f"監造報表_{fname_date}.docx"
    # 一天可能有多版（_v2、_v3…），驗號碼最大的那一版（＝最新產出的）
    out_path = latest_version(base_path)
    if out_path is None:
        print(
            f"錯誤：找不到 {base_path}\n"
            "下一步：先執行 python scripts/fill_report.py 產出報表，再跑本驗證。",
            file=sys.stderr,
        )
        sys.exit(2)

    failures = []

    # 新鮮度：docx 比 daily JSON 舊 → 內容一定是舊版
    if out_path.stat().st_mtime < daily_path.stat().st_mtime:
        failures.append(
            "docx 比 daily JSON 舊（改了 JSON 之後沒重跑 fill_report.py）"
        )

    doc = Document(str(out_path))
    table = doc.tables[0]
    paras = "\n".join(p.text for p in doc.paragraphs)

    def cell(row, col=0):
        return table.rows[row].cells[col].text

    def check(label, expected, actual_text):
        """expected 非空時，其去空白後內容必須出現在 actual 中。"""
        if not str(expected).strip():
            return
        if norm(expected) in norm(actual_text):
            print(f"  ✓ {label}")
        else:
            print(f"  ✗ {label}：預期「{expected}」，docx 該欄實際內容「{actual_text.strip()}」")
            failures.append(label)

    print(f"驗證 {out_path.name} ⟷ {daily_path.name}")
    print("── 表頭 ──")
    check("表報編號", ctx["report_no"], paras)
    check("上午天氣", ctx["weather_am"], paras)
    check("下午天氣", ctx["weather_pm"], paras)
    check(
        "填報日期",
        f"{ctx['date_year']} 年 {ctx['date_month']} 月 {ctx['date_day']} 日(星期{ctx['weekday']})",
        paras,
    )
    print("── 固定欄位（工程設定）──")
    check("工程名稱", ctx["project_name"], cell(0, 1))
    check("契約工期", ctx["contract_days"], cell(1, 1))
    check("開工日期", ctx["start_date"], cell(1, 3))
    check("預定完工日期", ctx["planned_end_date"], cell(1, 5))
    check("實際完工日期", ctx["actual_end_date"], cell(1, 7))
    check("契約變更次數", ctx["change_count"], cell(2, 2))
    check("工期展延天數", ctx["extend_days"], cell(2, 5))
    check("原契約金額", ctx["contract_amount_original"], cell(2, 7))
    check("變更後契約金額", ctx["contract_amount_changed"], cell(3, 7))
    print("── 每日欄位 ──")
    check("預定進度%", ctx["progress_planned"], cell(3, 1))
    check("實際進度%", ctx["progress_actual"], cell(3, 5))
    check("一、工程進行情況", ctx["section1"], cell(5))
    check("二、監督依設計圖說", ctx["section2"], cell(7))
    check("三、查核材料規格及品質", ctx["section3"], cell(9))
    check("四之一、勾選（完成框）", ctx["box_done"] + "完成", cell(11))
    check("四之一、勾選（未完成框）", ctx["box_undone"] + "未完成", cell(11))
    check("四之一、備註", ctx["section4_check_note"], cell(11))
    check("四之二、其他安衛督導", ctx["section4_other"], cell(11))
    check("五、其他約定監造事項", ctx["section5"], cell(13))

    # 已填／未填清單（回報給使用者用；逐行印，短欄位帶值方便核對）
    short_value_keys = {
        "report_no", "weather_am", "weather_pm",
        "progress_planned", "progress_actual", "section4_check",
    }
    print("── 欄位清單（回報使用者時照抄本段）──")
    print("  已填：")
    print(f"    日期 = {ctx['date_year']}/{ctx['date_month']}/{ctx['date_day']}（{ctx['weekday']}）")
    for key, name in DAILY_REPORT_KEYS:
        val = str(ctx.get(key, "")).strip()
        if val:
            print(f"    {name} = {val}" if key in short_value_keys else f"    {name}")
    empty = [name for key, name in DAILY_REPORT_KEYS if not str(ctx.get(key, "")).strip()]
    print("  未填（使用者列印後手寫）：")
    for name in empty or ["（無）"]:
        print(f"    {name}")

    # 日期連續性素材：同資料夾既有報表
    siblings = sorted(p.name for p in out_path.parent.glob("監造報表_*.docx"))
    print("── 同資料夾既有報表（檢查日期連續性用）──")
    for name in siblings:
        marker = "  ← 本次" if name == out_path.name else ""
        print(f"  {name}{marker}")

    if failures:
        print(f"\n驗證失敗：{len(failures)} 項不符 → {failures}")
        print("下一步：重跑 python scripts/fill_report.py 後再驗一次；仍失敗就回報使用者，不要宣稱完成。")
        sys.exit(1)
    print("\n驗證通過（可以向使用者回報完成，回報時附上上面的已填／未填清單）")


if __name__ == "__main__":
    main()
