param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Ambiente virtual ausente. Execute .\install.ps1 primeiro.' }
if ($Arguments.Count -gt 0 -and $Arguments[0] -eq '--lab') {
    $LabArguments = @($Arguments | Select-Object -Skip 1)
    & $Python (Join-Path $Root 'host\lab_mode.py') @LabArguments
    exit $LASTEXITCODE
}
if ($Arguments.Count -gt 0 -and $Arguments[0] -eq '--web') {
    $WebArguments = @($Arguments | Select-Object -Skip 1)
    & $Python (Join-Path $Root 'host\web_rx_only\serial_bridge_server.py') @WebArguments
    exit $LASTEXITCODE
}
& $Python (Join-Path $Root 'host\tui\marauder_tui_v05.py') @Arguments
exit $LASTEXITCODE
