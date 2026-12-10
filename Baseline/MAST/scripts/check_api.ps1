$ErrorActionPreference = "Stop"

$logPath = "C:\Users\Seven\check_api_output.txt"
try { Start-Transcript -Path $logPath -Force | Out-Null } catch {}

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Project: $root"

$envFile = Join-Path $root ".env.local"
if (-not (Test-Path $envFile)) {
    throw ".env.local not found: $envFile"
}

Get-Content $envFile -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim().TrimStart([char]0xFEFF)
    if ($line -and $line -notmatch '^\s*#') {
        $k, $v = $line -split '=', 2
        [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
}

if (-not $env:API_KEY) {
    throw "API_KEY is empty in .env.local"
}
Write-Host "API_KEY: set (length=$($env:API_KEY.Length))"

Write-Host ""
Write-Host "GPT models visible to this key:"
try {
    $models = (Invoke-RestMethod "https://api.openai.com/v1/models" `
        -Headers @{ Authorization = "Bearer $env:API_KEY" }).data.id
    $gpt = $models | Where-Object { $_ -like "gpt*" } | Sort-Object
    if ($gpt) {
        $gpt | ForEach-Object { Write-Host "  $_" }
    } else {
        Write-Host "  (no gpt* model returned)"
    }
} catch {
    Write-Host "Model list failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Check Billing/credits, key validity, and proxy if needed." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Output saved to: $logPath"
try { Stop-Transcript | Out-Null } catch {}
