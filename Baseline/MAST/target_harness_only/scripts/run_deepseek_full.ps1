$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Project: $root"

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
$outDir = "dataset_results\v9_deepseek_flash_20261201"
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

Write-Host ""
Write-Host "Full run (48 cases) with $env:MAST_LLM_MODEL via DeepSeek API..."
Write-Host "Output: $root\$outDir"
Write-Host "Do not close this window until it finishes."
Write-Host ""

$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py -u run_dataset_v9.py --max-tests 8 --max-rows 6 --resume --out $outDir 2> "logs\v9_deepseek_flash_20261201.err.log" | Tee-Object -FilePath "logs\v9_deepseek_flash_20261201.log"
$ErrorActionPreference = $prevEap
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python exited with code $LASTEXITCODE; skipping evaluation." -ForegroundColor Red
    return
}

Write-Host ""
Write-Host "Three-stage metrics..."
& $py eval_three_stages.py --out $outDir `
    --note "DeepSeek flash via OpenAI-compatible API; embedding=text-embedding-v3; caps 8/6"

Write-Host ""
Write-Host "Compare DeepSeek API vs GPT Codex-agent run..."
& $py compare_runs.py --old dataset_results\v9_gpt6sol_20261130 --new $outDir `
    --out dataset_results\compare_deepseek_vs_gpt `
    --old-label "GPT-6-sol (Codex agent)" --new-label "DeepSeek-flash (API)"

Write-Host ""
Write-Host "Compare DeepSeek API vs qwen-max full run..."
& $py compare_runs.py --old dataset_results\v9_max_all --new $outDir `
    --out dataset_results\compare_deepseek_vs_qwenmax `
    --old-label "qwen-max (full)" --new-label "DeepSeek-flash (API)"

Write-Host ""
Write-Host "Done. Output dir: $root\$outDir"
