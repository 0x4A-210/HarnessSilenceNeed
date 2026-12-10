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
$outDir = "dataset_results\v9_gpt_api_20261201"
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

Write-Host ""
Write-Host "Full run (48 cases) with $env:MAST_LLM_MODEL via OpenAI API..."
Write-Host "Output: $root\$outDir"
Write-Host "Do not close this window until it finishes."
Write-Host ""

$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py -u run_dataset_v9.py --max-tests 8 --max-rows 6 --resume --out $outDir 2> "logs\v9_gpt_api_20261201.err.log" | Tee-Object -FilePath "logs\v9_gpt_api_20261201.log"
$ErrorActionPreference = $prevEap
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python exited with code $LASTEXITCODE; skipping evaluation." -ForegroundColor Red
    return
}

Write-Host ""
Write-Host "Three-stage metrics..."
& $py eval_three_stages.py --out $outDir `
    --note "GPT-6-sol via OpenAI API; embedding=text-embedding-v3; caps 8/6"

Write-Host ""
Write-Host "Compare API run vs Codex-agent run..."
& $py compare_runs.py --old dataset_results\v9_gpt6sol_20261130 --new $outDir `
    --out dataset_results\compare_api_vs_codex `
    --old-label "GPT-6-sol (Codex agent)" --new-label "GPT-6-sol (API)"

Write-Host ""
Write-Host "Done. Output dir: $root\$outDir"
