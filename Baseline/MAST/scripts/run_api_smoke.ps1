$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Project: $root"

$envFile = Join-Path $root ".env.local"
if (-not (Test-Path $envFile)) { throw ".env.local not found: $envFile" }
Get-Content $envFile -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim().TrimStart([char]0xFEFF)
    if ($line -and $line -notmatch '^\s*#') {
        $k, $v = $line -split '=', 2
        [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
}
if (-not $env:API_KEY) { throw "API_KEY is empty in .env.local" }

$env:MAST_LLM_MODE       = "openai"
$env:API_BASE_URL        = "https://api.openai.com/v1"
$env:MAST_LLM_MODEL      = "gpt-6-sol"
$env:MAST_LLM_MAX_TOKENS = "4096"
$env:MAST_LLM_TIMEOUT    = "600"

$env:MAST_EMBEDDING_MODE  = "openai"
$env:EMBEDDING_API_KEY    = $env:DASHSCOPE_API_KEY
$env:EMBEDDING_BASE_URL   = "https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:EMBEDDING_MODEL      = "text-embedding-v3"
$env:EMBEDDING_BATCH_SIZE = "10"
if (-not $env:DASHSCOPE_API_KEY) { throw "DASHSCOPE_API_KEY is not visible in this PowerShell session" }

$py = "C:\Users\Seven\mastvenv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

Write-Host ""
Write-Host "Smoke run (2 cases) with $env:MAST_LLM_MODEL via OpenAI API..."
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py -u run_dataset_v9.py --limit 2 --max-tests 8 --max-rows 6 --out dataset_results\smoke_gpt_api 2> "logs\smoke_gpt_api.err.log" | Tee-Object -FilePath "logs\smoke_gpt_api.log"
$ErrorActionPreference = $prevEap
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python exited with code $LASTEXITCODE" -ForegroundColor Red
}

Write-Host ""
Write-Host "Row error check:"
& $py -c "import json; d=json.load(open('dataset_results/smoke_gpt_api/v9_shortlist.json', encoding='utf-8')); print('row_errors', sum(1 for c in d for r in c['rows'] if r.get('error'))); [print(r['error'][:200]) for c in d for r in c['rows'] if r.get('error')]"
Write-Host ""
Write-Host "Log: $root\logs\smoke_gpt_api.log"
