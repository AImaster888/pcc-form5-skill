# pcc-form5-skill skill - 一鍵安裝
# 用法：在 repo 根目錄執行 .\setup.ps1
#
# 本腳本不會修改 repo 內任何檔案（保留乾淨可發布狀態）。
# 只做四件事：
#   1. 安裝 Python 依賴
#   2. 從 project.example.json 初始化 project.json（若不存在）
#   3. 缺 templates/監造報表_範本.docx 時自動重建
#   4. 把 SKILL.md 處理過的副本安裝到 ~/.claude/skills/pcc-form5-skill/

$ErrorActionPreference = "Stop"

$root = (Get-Item .).FullName
Write-Host ""
Write-Host "Repo 路徑：$root" -ForegroundColor Cyan

# 1. 安裝 Python 依賴
Write-Host ""
Write-Host "[1/4] 安裝 Python 依賴..." -ForegroundColor Yellow
pip install -r requirements.txt -q
if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ 失敗，請手動執行：pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}
Write-Host "  ✓ python-docx、docxtpl 已安裝" -ForegroundColor Green

# 2. 初始化 project.json
Write-Host ""
Write-Host "[2/4] 初始化 project.json ..." -ForegroundColor Yellow
if (-not (Test-Path "project.json")) {
    Copy-Item "project.example.json" "project.json"
    Write-Host "  ✓ 已建立 project.json（請編輯填入你的工程資料後再使用）" -ForegroundColor Green
} else {
    Write-Host "  ✓ project.json 已存在，跳過" -ForegroundColor Gray
}

# 3. 缺範本就自動重建
Write-Host ""
Write-Host "[3/4] 檢查 Jinja 範本 ..." -ForegroundColor Yellow
if (-not (Test-Path "templates\監造報表_範本.docx")) {
    if (-not (Test-Path "templates\附表五_公共工程監造報表.docx")) {
        Write-Host "  ✗ 缺少原始範本 templates\附表五_公共工程監造報表.docx，無法重建" -ForegroundColor Red
        exit 1
    }
    Write-Host "  ! 範本不存在，自動重建中..." -ForegroundColor Yellow
    python scripts\build_template.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ✗ 重建失敗" -ForegroundColor Red
        exit 1
    }
    Write-Host "  ✓ 範本已重建" -ForegroundColor Green
} else {
    Write-Host "  ✓ 範本存在，跳過" -ForegroundColor Gray
}

# 4. 安裝 Claude Code skill
Write-Host ""
Write-Host "[4/4] 安裝 Claude Code skill ..." -ForegroundColor Yellow
$skillDir = Join-Path $env:USERPROFILE ".claude\skills\pcc-form5-skill"
New-Item -ItemType Directory -Force -Path $skillDir | Out-Null

# 讀 repo 的 SKILL.md，替換 <PROJECT_PATH>，寫到 ~/.claude/skills/
$skillContent = Get-Content "SKILL.md" -Raw -Encoding UTF8
$skillContent = $skillContent -replace [regex]::Escape("<PROJECT_PATH>"), $root
[System.IO.File]::WriteAllText(
    (Join-Path $skillDir "SKILL.md"),
    $skillContent,
    (New-Object System.Text.UTF8Encoding $false)
)
Write-Host "  ✓ 已安裝到 $skillDir\SKILL.md" -ForegroundColor Green

Write-Host ""
Write-Host "安裝完成！" -ForegroundColor Green
Write-Host ""
Write-Host "下一步：" -ForegroundColor Cyan
Write-Host "  1. 編輯 project.json 填入你的工程資料"
Write-Host "  2. 重啟 Claude Code，輸入「監造報表」開始使用"
Write-Host "     或 cd 到本目錄執行 codex（Codex CLI 自動讀取 AGENTS.md）"
Write-Host ""
Write-Host "若要 fork / PR：" -ForegroundColor Cyan
Write-Host "  本腳本不會動到 repo 內任何檔案，可放心 git commit / push。"
Write-Host ""
