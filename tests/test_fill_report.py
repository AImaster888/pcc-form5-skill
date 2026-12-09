# -*- coding: utf-8 -*-
"""fill_report.py 回歸測試。

跑法：
    python -m pytest tests/ -v

設計原則：
- 測試完全自給自足：工程設定與 daily JSON 都寫進 pytest 的 tmp_path，
  用 --project 參數餵給腳本，不依賴 repo 內任何真實工程資料。
- 唯一的例外是 test_multiproject_autodetect：它驗證「daily/<id>/ 子資料夾
  自動對應 projects/<id>.json」這條真實路徑，會在 repo 內建立 test9999 案
  並於 finally 清乾淨。若測試中斷留下殘檔，直接刪 projects/test9999.json
  與 daily/test9999/ 即可。
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "fill_report.py"

# 假資料，欄位結構比照 projects/<id>.json
PROJECT_SAMPLE = {
    "project_name": "測試大樓室內裝修工程（假資料）",
    "contract_days": "60",
    "start_date": "115/05/08",
    "planned_end_date": "115/07/07",
    "actual_end_date": "",
    "change_count": "0",
    "extend_days": "0",
    "contract_amount_original": "新臺幣 1,000,000 元整",
    "contract_amount_changed": "",
}


def write_json(path: Path, content: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return path


def run_fill(daily_path: Path, project_path: Path = None):
    """跑 fill_report.py，回傳 CompletedProcess。"""
    cmd = [sys.executable, str(SCRIPT), str(daily_path)]
    if project_path is not None:
        cmd += ["--project", str(project_path)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


def run_fill_ok(daily_path: Path, project_path: Path = None) -> Path:
    """跑 fill_report.py 並要求成功，回傳產出的 docx Path。"""
    result = run_fill(daily_path, project_path)
    assert result.returncode == 0, f"fill_report 失敗:\n{result.stdout}\n{result.stderr}"
    line = result.stdout.strip().splitlines()[-1]
    assert line.startswith("OK -> "), f"stdout 最後一行格式不對: {line}"
    out = Path(line.replace("OK -> ", "", 1))
    assert out.exists()
    return out


def make_env(tmp_path: Path, daily_content: dict, daily_name="2026-06-01.json"):
    """在 tmp_path 建立 project.json + daily JSON，回傳 (daily_path, project_path)。"""
    project = write_json(tmp_path / "project.json", PROJECT_SAMPLE)
    daily = write_json(tmp_path / "daily" / daily_name, daily_content)
    return daily, project


def cell_text(doc, row, col=0):
    return doc.tables[0].rows[row].cells[col].text


# ─── 正常流程 ───


def test_normal_day(tmp_path):
    """一般施工日：天氣、進度、五段都有內容。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "report_no": "T-001",
        "weather_am": "晴",
        "weather_pm": "陰",
        "progress_planned": "10.0",
        "progress_actual": "9.5",
        "section1": "1. 拆除\n2. 清運",
        "section2": "按圖施工。",
        "section3": "鋼筋進場 5 噸。",
        "section4_check": "完成",
        "section4_other": "現場巡查正常。",
        "section5": "通知廠商備料",
    })
    out = run_fill_ok(daily, project)
    assert out.name == "監造報表_2026-06-01.docx"
    doc = Document(str(out))
    assert PROJECT_SAMPLE["project_name"] in cell_text(doc, 0, 1)
    assert "拆除" in cell_text(doc, 5)
    assert "按圖施工" in cell_text(doc, 7)
    assert "鋼筋進場" in cell_text(doc, 9)
    r11 = cell_text(doc, 11)
    assert "☑完成" in r11
    assert "□未完成" in r11
    assert "通知廠商備料" in cell_text(doc, 13)
    # 進度
    assert "10.0" in cell_text(doc, 3, 1)
    assert "9.5" in cell_text(doc, 3, 5)


def test_rest_day(tmp_path):
    """休息日：rest_day=true → 自動填入無施工內容。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-07",
        "rest_day": True,
    })
    out = run_fill_ok(daily, project)
    doc = Document(str(out))
    assert "本日休息" in cell_text(doc, 5)
    assert "本日無施工" in cell_text(doc, 7)
    assert "本日無材料查核" in cell_text(doc, 9)
    r11 = cell_text(doc, 11)
    assert "□完成" in r11
    assert "□未完成" in r11
    assert "無" in r11
    assert cell_text(doc, 13).strip() == "無"


def test_section5_default(tmp_path):
    """未提供 section5 → 自動填「無」。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-02",
        "section1": "施工中",
    })
    out = run_fill_ok(daily, project)
    assert cell_text(Document(str(out)), 13).strip() == "無"


def test_minguo_date_conversion(tmp_path):
    """民國年輸入 → 檔名西元、報表顯示民國、星期正確。"""
    daily, project = make_env(tmp_path, {
        "date": "115/06/03",  # 2026-06-03 是星期三
        "section1": "測試",
    })
    out = run_fill_ok(daily, project)
    assert "2026-06-03" in out.name
    doc = Document(str(out))
    date_para = next(p.text for p in doc.paragraphs if "填報日期" in p.text)
    assert "115" in date_para
    assert "星期三" in date_para


def test_section4_undone(tmp_path):
    """section4_check=未完成 → 勾 ☑未完成。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-04",
        "section1": "測試",
        "section4_check": "未完成",
    })
    out = run_fill_ok(daily, project)
    r11 = cell_text(Document(str(out)), 11)
    assert "□完成" in r11
    assert "☑未完成" in r11


def test_multiproject_autodetect():
    """daily/<id>/ 子資料夾自動對應 projects/<id>.json（真實路徑，不靠 --project）。"""
    cfg = ROOT / "projects" / "test9999.json"
    daily_dir = ROOT / "daily" / "test9999"
    try:
        write_json(cfg, PROJECT_SAMPLE)
        daily = write_json(daily_dir / "2026-06-05.json", {
            "date": "2026-06-05",
            "section1": "自動偵測測試",
        })
        out = run_fill_ok(daily)  # 不給 --project
        assert out.parent == daily_dir
        assert PROJECT_SAMPLE["project_name"] in cell_text(Document(str(out)), 0, 1)
    finally:
        if cfg.exists():
            cfg.unlink()
        if daily_dir.exists():
            shutil.rmtree(daily_dir)


# ─── 防呆：錯誤輸入要被擋下，且訊息含「下一步」指引 ───


def test_unknown_key_rejected(tmp_path):
    """key 打錯字（secton1）→ 報錯點名該 key，不可默默產出空欄報表。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "secton1": "打錯字的內容",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "secton1" in result.stderr
    assert "下一步" in result.stderr


def test_computed_key_rejected(tmp_path):
    """直接給 box_done 等計算欄位 → 報錯。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "box_done": "☑",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "box_done" in result.stderr


def test_two_digit_year_rejected(tmp_path):
    """兩位數年（15/05/17 會被當民國 15 年＝1926）→ 報錯而非默默產出 1926 年報表。"""
    daily, project = make_env(tmp_path, {
        "date": "15/05/17",
        "section1": "測試",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "年份可疑" in result.stderr


def test_nonexistent_date_rejected(tmp_path):
    """不存在的日期（115/13/40）→ 報錯。"""
    daily, project = make_env(tmp_path, {
        "date": "115/13/40",
        "section1": "測試",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "日期不存在" in result.stderr


def test_progress_percent_sign_normalized(tmp_path):
    """進度帶 % 尾巴 → 容忍並去掉，報表內只有數字。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "section1": "測試",
        "progress_planned": "18%",
        "progress_actual": "17.5 %",
    })
    out = run_fill_ok(daily, project)
    doc = Document(str(out))
    assert "%" not in cell_text(doc, 3, 1)
    assert "18" in cell_text(doc, 3, 1)
    assert "17.5" in cell_text(doc, 3, 5)


def test_progress_not_number_rejected(tmp_path):
    """進度不是數字（十八）→ 報錯。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "section1": "測試",
        "progress_planned": "十八",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "progress_planned" in result.stderr


def test_progress_out_of_range_rejected(tmp_path):
    """進度超過 100 → 報錯。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "section1": "測試",
        "progress_actual": "180",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "0–100" in result.stderr


def test_section4_check_invalid_value_rejected(tmp_path):
    """section4_check 給了「有」→ 報錯並列出合法值。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "section1": "測試",
        "section4_check": "有",
    })
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "完成" in result.stderr


def test_invalid_json_message(tmp_path):
    """daily JSON 語法錯（尾逗號）→ 報錯訊息含位置與下一步。"""
    project = write_json(tmp_path / "project.json", PROJECT_SAMPLE)
    daily = tmp_path / "daily" / "2026-06-01.json"
    daily.parent.mkdir(parents=True, exist_ok=True)
    daily.write_text('{"date": "2026-06-01",}', encoding="utf-8")
    result = run_fill(daily, project)
    assert result.returncode == 1
    assert "JSON" in result.stderr
    assert "下一步" in result.stderr


def test_missing_project_config(tmp_path):
    """--project 指到不存在的檔 → 報錯。"""
    daily = write_json(tmp_path / "daily" / "2026-06-01.json", {
        "date": "2026-06-01",
        "section1": "測試",
    })
    result = run_fill(daily, tmp_path / "no-such-project.json")
    assert result.returncode == 2
    assert "找不到" in result.stderr


def test_missing_date_warns(tmp_path):
    """沒給 date → 仍成功（用今天），但 stdout 要有時區警告。"""
    daily, project = make_env(tmp_path, {
        "section1": "測試",
    })
    result = run_fill(daily, project)
    assert result.returncode == 0
    assert "警告" in result.stdout
    assert "時區" in result.stdout


def test_signature_ignored_with_warning(tmp_path):
    """daily 有 signature → 忽略並警告，不報錯。"""
    daily, project = make_env(tmp_path, {
        "date": "2026-06-01",
        "section1": "測試",
        "signature": "某某某",
    })
    result = run_fill(daily, project)
    assert result.returncode == 0
    assert "signature" in result.stdout


# ─── 一天分次講：同一天重產另存新版 ───


def test_same_day_saves_new_version(tmp_path):
    """同一天再產一次 → 存成 _v2，原檔保留；再一次 → _v3。"""
    daily, project = make_env(tmp_path, {"date": "2026-06-01", "section1": "早上：拆除"})
    first = run_fill_ok(daily, project)
    write_json(daily, {"date": "2026-06-01", "section1": "早上：拆除\n下午：清運"})
    second = run_fill_ok(daily, project)
    third = run_fill_ok(daily, project)
    assert first.name == "監造報表_2026-06-01.docx"
    assert second.name == "監造報表_2026-06-01_v2.docx"
    assert third.name == "監造報表_2026-06-01_v3.docx"
    assert "清運" not in cell_text(Document(str(first)), 5)
    assert "清運" in cell_text(Document(str(second)), 5)
    assert not list(first.parent.glob(".監造報表_*")), "暫存檔沒清掉"


def test_version_continues_after_gap(tmp_path):
    """刪掉的號碼不補：有 v1、v3 → 下一版是 v4。"""
    daily, project = make_env(tmp_path, {"date": "2026-06-01"})
    first = run_fill_ok(daily, project)
    shutil.copy(first, first.with_name("監造報表_2026-06-01_v3.docx"))
    assert run_fill_ok(daily, project).name == "監造報表_2026-06-01_v4.docx"


def test_force_overwrites(tmp_path):
    """--force → 覆蓋原檔，不另存。"""
    daily, project = make_env(tmp_path, {"date": "2026-06-01", "section1": "舊"})
    first = run_fill_ok(daily, project)
    write_json(daily, {"date": "2026-06-01", "section1": "新內容"})
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(daily), "--project", str(project), "--force"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == f"OK -> {first}"
    assert "新內容" in cell_text(Document(str(first)), 5)
    assert not first.with_name("監造報表_2026-06-01_v2.docx").exists()
