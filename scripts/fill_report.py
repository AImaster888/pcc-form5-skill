# -*- coding: utf-8 -*-
"""產出當日監造報表。

用法：
    python fill_report.py <daily.json> [--project <project.json>] [--force]

daily.json 內含當日變動欄位（天氣、進度、五大段落等）。
固定欄位由工程設定檔提供，daily 同名欄位可覆寫。工程設定檔的決定順序：
    1. --project 明確指定（測試、特殊情況用）
    2. daily 檔位於 daily/<id>/ 子資料夾 → 自動用 projects/<id>.json
    3. 其他 → 用 repo 根目錄 project.json（單工程舊模式）

輸出 docx 到 daily 檔同一個資料夾，檔名「監造報表_YYYY-MM-DD.docx」（西元）。
同一天已有就接在最大號之後存成 _v2、_v3…（舊版保留，號碼越大越新）；--force 覆蓋當天最新那一版、不另存。
（一天分次講、收工再產最終版用；先寫暫存檔，成功才放到正式檔名。）

Exit code 約定（給呼叫端／AI 判斷下一步用）：
    0 = 成功（最後一行 stdout 是「OK -> <輸出路徑>」）
    1 = 輸入資料問題 → 依錯誤訊息修正 daily JSON 內容後重跑
    2 = 環境／檔案問題 → 依錯誤訊息處置（關 Word、補設定檔等）後重跑
    3 = 缺 Python 套件 → pip install -r requirements.txt 後重跑
"""
import os, sys, json, re, argparse, tempfile
from datetime import date
from pathlib import Path

# Windows 主控台預設 cp950，就地改成 UTF-8（不可另建 TextIOWrapper：
# 兩支腳本互相 import 時，舊包裝被 GC 會順手關掉底層 buffer）
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

try:
    from docxtpl import DocxTemplate
except ImportError:
    print(
        "錯誤：缺少 Python 套件 docxtpl（雲端／新環境常見）。\n"
        "下一步：在 repo 根目錄執行 pip install -r requirements.txt 後重跑本腳本。",
        file=sys.stderr,
    )
    sys.exit(3)

# 自動偵測 repo 根目錄（scripts/ 的上一層）
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "監造報表_範本.docx"
PROJECT = ROOT / "project.json"
OUT_DIR = ROOT / "daily"

WEEKDAY_TW = ["一", "二", "三", "四", "五", "六", "日"]

# 民國年合理範圍（擋掉兩位數年、民國西元混寫等打錯的日期）
ROC_YEAR_MIN, ROC_YEAR_MAX = 100, 200  # 西元 2011–2111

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

# 由腳本計算、daily JSON 不准直接給的 key
COMPUTED_KEYS = {"date_year", "date_month", "date_day", "weekday", "box_done", "box_undone"}

# daily JSON 允許出現的 key（其餘一律報錯，避免 typo 造成欄位默默漏填）
DAILY_ALLOWED_KEYS = (set(ALL_KEYS) - COMPUTED_KEYS) | {"date", "rest_day"}

# 工程設定檔的固定欄位：daily 可覆寫但一般不該出現（錯誤訊息分組用）
PROJECT_ONLY_KEYS = {
    "project_name", "contract_days", "start_date",
    "planned_end_date", "contract_amount_original",
}


def fail(msg, code):
    print(msg, file=sys.stderr)
    sys.exit(code)


def parse_date(s):
    """接受 YYYY-MM-DD / YYYY/MM/DD / 民國 YYY/MM/DD / YYY-MM-DD。

    回傳 (roc_year_str, month, day, weekday_idx, ad_date)。
    格式或範圍不對就 raise ValueError（訊息含修正指引）。
    """
    s = s.strip()
    m = re.match(r"^(\d{2,4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if not m:
        raise ValueError(
            f"日期格式無法解析：{s!r}\n"
            "下一步：改成「115/06/01」（民國）或「2026-06-01」（西元）格式後重跑。"
        )
    y, mo, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
    # 西元換民國
    if y >= 1911:
        roc_y = y - 1911
    else:
        roc_y = y
    if not (ROC_YEAR_MIN <= roc_y <= ROC_YEAR_MAX):
        raise ValueError(
            f"日期年份可疑：{s!r}（換算民國 {roc_y} 年）。"
            f"合理範圍是民國 {ROC_YEAR_MIN}–{ROC_YEAR_MAX} 年，"
            "常見原因是年份少打一位（例如 15/05/17）或民國西元混寫。\n"
            "下一步：確認年份後改成「115/06/01」（民國）或「2026-06-01」（西元）重跑。"
        )
    try:
        ad = date(roc_y + 1911, mo, dd)
    except ValueError:
        raise ValueError(
            f"日期不存在：{s!r}（月份 1–12、日期需在該月天數內）。\n"
            "下一步：修正 daily JSON 的 date 欄位後重跑。"
        )
    return str(roc_y), mo, dd, ad.weekday(), ad


def normalize_progress(value, field_name):
    """進度欄：容忍尾端 %，其餘必須是 0–100 的數字字串。空字串直接放行。"""
    s = str(value).strip()
    if not s:
        return ""
    s = s.rstrip("%").strip()
    try:
        v = float(s)
    except ValueError:
        raise ValueError(
            f"{field_name} 必須是數字（可帶小數），拿到的是 {value!r}。\n"
            "下一步：改成純數字字串，例如 \"18.0\"，不要帶文字或全形字。"
        )
    if not (0 <= v <= 100):
        raise ValueError(
            f"{field_name} 必須介於 0–100，拿到的是 {value!r}。\n"
            "下一步：確認進度百分比後修正 daily JSON。"
        )
    return s


def load_json(path, what):
    if not path.exists():
        fail(
            f"錯誤：找不到{what}：{path}\n"
            "下一步：確認路徑打對了；用 Glob 或 dir 查一下實際檔名再重跑。",
            2,
        )
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        fail(
            f"錯誤：{what} 不是合法 JSON：{path}\n"
            f"位置：第 {e.lineno} 行第 {e.colno} 字（{e.msg}）。\n"
            "常見原因：尾逗號、單引號、字串內換行沒寫成 \\n。\n"
            "下一步：修正該檔後重跑。",
            1,
        )


def validate_daily(daily, daily_path):
    """擋掉會被靜默忽略的錯誤輸入。回傳警告訊息 list。"""
    warnings = []
    if not isinstance(daily, dict):
        fail(
            f"錯誤：{daily_path.name} 的頂層必須是 JSON 物件（{{...}}）。\n"
            "下一步：確認檔案內容格式後重跑。",
            1,
        )
    unknown = sorted(set(daily) - DAILY_ALLOWED_KEYS)
    computed = sorted(set(daily) & COMPUTED_KEYS)
    if computed:
        fail(
            f"錯誤：daily JSON 不可直接提供 {computed}（由腳本從 date / section4_check 自動計算）。\n"
            "下一步：刪除這些 key，改用 date 與 section4_check 欄位。",
            1,
        )
    if unknown:
        daily_keys = sorted(DAILY_ALLOWED_KEYS - PROJECT_ONLY_KEYS - {"signature"})
        fail(
            "錯誤：daily JSON 有無法辨識的 key（很可能是打錯字，會導致欄位漏填）："
            f"{unknown}\n"
            f"每日欄位：{daily_keys}\n"
            f"固定欄位（僅需覆寫工程設定時才放進 daily，一般不要用）：{sorted(PROJECT_ONLY_KEYS)}\n"
            "（signature 寫了也會被忽略，簽章一律列印後手簽）\n"
            "下一步：把打錯的 key 改成正確名稱後重跑。",
            1,
        )
    if "signature" in daily:
        warnings.append("警告：signature 欄位已忽略（簽章一律列印後手簽，範本沒有此欄位）。")
    chk = str(daily.get("section4_check", "") or "").strip()
    if chk not in ("", "完成", "未完成"):
        fail(
            f"錯誤：section4_check 只接受 \"完成\" / \"未完成\" / \"\"（空字串），拿到的是 {chk!r}。\n"
            "下一步：無施工日請留空字串；有施工日依廠商施工前檢查結果填「完成」或「未完成」。",
            1,
        )
    for field in ("progress_planned", "progress_actual"):
        if field in daily:
            try:
                daily[field] = normalize_progress(daily[field], field)
            except ValueError as e:
                fail(f"錯誤：{e}", 1)
    return warnings


def versioned(out, n):
    """第 n 版的檔名：1 = 原檔名，2 以上加 _vN。"""
    return out if n == 1 else out.with_name(f"{out.stem}_v{n}{out.suffix}")


def existing_versions(out):
    """同資料夾已存在的版本，[(版號, 實際路徑)] 依版號排序（原檔名算 1；保留實際大小寫）。"""
    pat = re.compile(re.escape(out.stem) + r"(?:_v(\d+))?" + re.escape(out.suffix), re.IGNORECASE)
    if not out.parent.exists():
        return []
    return sorted((int(m.group(1) or 1), p) for p in out.parent.iterdir() for m in [pat.fullmatch(p.name)] if m)


def latest_version(out):
    """最新版（號碼最大）的實際路徑；一版都沒有回傳 None。供 verify_report.py 用。"""
    found = existing_versions(out)
    return found[-1][1] if found else None


def publish(tmp, out, force):
    """把暫存檔放到正式檔名，回傳實際路徑。
    force：覆蓋當天最新那一版（沒有就是原檔名），其他舊版不動；否則接在最大號之後另存，不覆蓋任何檔。"""
    found = existing_versions(out)
    if force:
        target = found[-1][1] if found else out
        os.replace(tmp, target)
        return target
    n = (found[-1][0] + 1) if found else 1
    while True:
        path = versioned(out, n)
        try:
            os.link(tmp, path)  # 目標已存在就 FileExistsError，不會覆蓋
            return path
        except FileExistsError:
            n += 1
        except OSError:  # 不支援硬連結的檔案系統：改用獨佔建立
            try:
                with open(path, "xb") as f:
                    f.write(tmp.read_bytes())
                return path
            except FileExistsError:
                n += 1


def resolve_project_cfg(daily_path, project_arg):
    """決定工程設定檔路徑。優先序：--project > daily/<id>/ 子資料夾 > 根目錄 project.json。"""
    if project_arg:
        return Path(project_arg).resolve()
    if daily_path.parent.parent == OUT_DIR.resolve():
        project_id = daily_path.parent.name
        cfg = ROOT / "projects" / f"{project_id}.json"
        if not cfg.exists():
            fail(
                f"錯誤：daily 檔位於 daily/{project_id}/，"
                f"但找不到對應的工程設定 projects/{project_id}.json\n"
                "下一步：確認案號拼字；若是新案子，先依 SKILL.md「新建案」流程建立設定檔。",
                2,
            )
        return cfg
    if not PROJECT.exists():
        fail(
            f"錯誤：找不到根目錄工程設定 {PROJECT}\n"
            "多工程模式：daily JSON 放在 daily/<案號>/ 子資料夾，自動對應 projects/<案號>.json。\n"
            "單工程模式：在 repo 根目錄建立 project.json（若有 project.example.json 可複製修改）。\n"
            f"下一步：擇一處理後重跑（目前 daily 檔位置：{daily_path}）。",
            2,
        )
    return PROJECT


def build_context(daily, project):
    """合併 project + daily，展開日期、休息日、勾選框等衍生欄位。純函式，供 verify_report.py 重用。

    回傳 (ctx, fname_date)；fname_date 是輸出檔名用的西元 YYYY-MM-DD 字串。
    """
    ctx = {**project, **daily}

    # 日期處理：daily.date 字串 → year/month/day/weekday；沒給就用今天（呼叫端要先警告）
    if ctx.get("date"):
        y, mo, dd, wd, ad = parse_date(ctx["date"])
    else:
        ad = date.today()
        y, mo, dd, wd = str(ad.year - 1911), ad.month, ad.day, ad.weekday()
    ctx.setdefault("date_year", y)
    ctx.setdefault("date_month", str(mo))
    ctx.setdefault("date_day", str(dd))
    ctx.setdefault("weekday", WEEKDAY_TW[wd])
    fname_date = ad.isoformat()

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
    if not str(ctx.get("section5", "")).strip():
        ctx["section5"] = "無"

    # 簽章一律留白（列印後手簽）
    ctx["signature"] = ""

    # 補上缺的 key
    for k in ALL_KEYS:
        ctx.setdefault(k, "")
    return ctx, fname_date


def main():
    ap = argparse.ArgumentParser(description="產出當日監造報表 docx")
    ap.add_argument("daily_json", help="當日欄位 JSON 檔路徑")
    ap.add_argument("--project", help="工程設定 JSON 路徑（不給則自動偵測）")
    ap.add_argument("--force", action="store_true",
                    help="覆蓋當天最新那一版，不另存新版（使用者明確要求才加；更早的舊版不刪）")
    args = ap.parse_args()

    daily_path = Path(args.daily_json).resolve()
    daily = load_json(daily_path, "daily JSON")
    for w in validate_daily(daily, daily_path):
        print(w)
    daily.pop("signature", None)

    project_cfg = resolve_project_cfg(daily_path, args.project)
    project = load_json(project_cfg, "工程設定檔")

    if not daily.get("date"):
        print(
            "警告：daily JSON 未提供 date，已用本機今天代替。"
            "雲端容器時區可能不是台灣時間，日期可能差一天——請向使用者確認日期。"
        )

    try:
        ctx, fname_date = build_context(daily, project)
    except ValueError as e:
        fail(f"錯誤：{e}", 1)

    out_dir = daily_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"監造報表_{fname_date}.docx"

    if not TEMPLATE.exists():
        fail(
            f"錯誤：找不到範本 {TEMPLATE}\n"
            "下一步：執行 python scripts/build_template.py 重建範本後重跑。",
            2,
        )
    doc = DocxTemplate(str(TEMPLATE))
    doc.render(ctx)
    fd, tmp_name = tempfile.mkstemp(prefix=".監造報表_", suffix=".docx", dir=out_dir)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        doc.save(str(tmp))
        final = publish(tmp, out_path, args.force)
    except PermissionError:
        fail(
            f"錯誤：無法寫入 {out_path.name}。\n"
            f"此檔目前可能正開啟於 Word（被鎖住）。\n"
            f"下一步：請使用者關閉該 Word 視窗後重跑。完整路徑：{out_path}",
            2,
        )
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"注意：暫存檔 {tmp} 刪不掉（{e}），可以手動刪除。", file=sys.stderr)
    if final != out_path:
        print(f"同一天已有 {out_path.name}，這次另存為新版 {final.name}（舊版保留）。")
    print(f"OK -> {final}")


if __name__ == "__main__":
    main()
