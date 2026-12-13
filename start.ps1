# Запуск бота с токеном текущего пользователя Windows.
$ErrorActionPreference = "Stop"
$path = Join-Path $PSScriptRoot "bot.token"
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $path) -and -not $env:BOT_TOKEN) {
    $secret = Read-Host "Токен от BotFather" -AsSecureString
    $secret | ConvertFrom-SecureString | Set-Content -LiteralPath $path
}
$previous = $env:BOT_TOKEN
try {
    if (-not $previous) {
        $secret = Get-Content -LiteralPath $path | ConvertTo-SecureString
        $env:BOT_TOKEN = [System.Net.NetworkCredential]::new("", $secret).Password
    }
    & $python (Join-Path $PSScriptRoot "main.py")
} finally {
    $env:BOT_TOKEN = $previous
}
