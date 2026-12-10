$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Project: $root"

# Reuse the existing DeepSeek key: DEEPSEEK_API_KEY -> ANTHROPIC_AUTH_TOKEN -> ~/.codex/config.toml
$key = $env:DEEPSEEK_API_KEY
if (-not $key) { $key = $env:ANTHROPIC_AUTH_TOKEN }
if (-not $key) {
    $cfgPath = Join-Path $env:USERPROFILE ".codex\config.toml"
    if (Test-Path $cfgPath) {
        $cfg = Get-Content $cfgPath -Raw -Encoding UTF8
        if ($cfg -match 'ANTHROPIC_AUTH_TOKEN\s*=\s*"([^"]+)"') { $key = $matches[1] }
    }
}
if (-not $key) { throw "DeepSeek key not found. Set DEEPSEEK_API_KEY or ANTHROPIC_AUTH_TOKEN." }
Write-Host "DeepSeek key: found"

$env:API_KEY = $key
$env:MAST_LLM_MODE       = "openai"
$env:API_BASE_URL        = "https://api.deepseek.com/v1"
$env:MAST_LLM_MODEL      = "deepseek-flash"
$env:MAST_LLM_MAX_TOKENS = "4096"
$env:MAST_LLM_TIMEOUT    = "300"

$env:MAST_EMBEDDING_MODE  = "openai"
$env:EMBEDDING_API_KEY    = $env:DASHSCOPE_API_KEY
$env:EMBEDDING_BASE_URL   = "https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:EMBEDDING_MODEL      = "text-embedding-v3"
$env:EMBEDDING_BATCH_SIZE = "10"
if (-not $env:DASHSCOPE_API_KEY) { throw "DASHSCOPE_API_KEY is not visible in this PowerShell session" }

$py = "C:\Users\Seven\mastvenv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

Write-Host ""
Write-Host "Smoke run (2 cases) with $env:MAST_LLM_MODEL via DeepSeek API..."
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py -u run_dataset_v9.py --limit 2 --max-tests 8 --max-rows 6 --out dataset_results\smoke_deepseek_flash 2> "logs\smoke_deepseek_flash.err.log" | Tee-Object -FilePath "logs\smoke_deepseek_flash.log"
$ErrorActionPreference = $prevEap
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python exited with code $LASTEXITCODE" -ForegroundColor Red
}

Write-Host ""
Write-Host "Row error check:"
& $py -c "import json; d=json.load(open('dataset_results/smoke_deepseek_flash/v9_shortlist.json', encoding='utf-8')); ce=sum(1 for c in d if c.get('error')); re_=sum(1 for c in d for r in c['rows'] if r.get('error')); print('case_errors', ce, 'row_errors', re_); [print('CASE', c['case_id'], c['error'][:200]) for c in d if c.get('error')]; [print('ROW', r['error'][:200]) for c in d for r in c['rows'] if r.get('error')]"
Write-Host ""
Write-Host "Log: $root\logs\smoke_deepseek_flash.log"
