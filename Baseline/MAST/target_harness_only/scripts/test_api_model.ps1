$ErrorActionPreference = "Stop"

$logPath = "C:\Users\Seven\test_api_model_output.txt"
try { Start-Transcript -Path $logPath -Force | Out-Null } catch {}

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
Write-Host "API_KEY: set (length=$($env:API_KEY.Length))"

$env:MAST_LLM_MODE = "openai"
$env:API_BASE_URL = "https://api.openai.com/v1"
$env:MAST_LLM_MODEL = "gpt-6-sol"
$env:MAST_LLM_MAX_TOKENS = "4096"
$env:MAST_LLM_TIMEOUT = "300"
$env:MAST_LLM_TEMPERATURE = "none"
$env:MAST_LLM_REASONING_EFFORT = "medium"

$env:MAST_EMBEDDING_MODE = "openai"
$env:EMBEDDING_API_KEY = $env:DASHSCOPE_API_KEY
$env:EMBEDDING_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:EMBEDDING_MODEL = "text-embedding-v3"
$env:EMBEDDING_BATCH_SIZE = "10"
if (-not $env:DASHSCOPE_API_KEY) {
    Write-Host "WARNING: DASHSCOPE_API_KEY not set; embedding will fail later." -ForegroundColor Yellow
}

$py = "C:\Users\Seven\mastvenv\Scripts\python.exe"
Write-Host ""
Write-Host "Testing model $env:MAST_LLM_MODEL via OpenAI API..."
& $py -c "from llm_loader import llm; r = llm.invoke('Say OK'); print('MODEL:', getattr(r, 'response_metadata', {}).get('model_name', 'unknown')); print('CONTENT:', r.content[:200])"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Python exited with code $LASTEXITCODE" -ForegroundColor Red
}

Write-Host ""
Write-Host "Done. Output saved to: $logPath"
try { Stop-Transcript | Out-Null } catch {}
