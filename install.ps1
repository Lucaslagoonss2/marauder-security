$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Python = Get-Command py -ErrorAction SilentlyContinue
if ($Python) {
    & $Python.Source -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.10+ é necessário. Instale Python e habilite o Python Launcher (py).' }
    & $Python.Source -3 -m venv (Join-Path $Root '.venv')
} else {
    $Python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $Python) { throw 'Python 3.10+ não encontrado. Instale Python para Windows e tente novamente.' }
    & $Python.Source -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.10+ é necessário.' }
    & $Python.Source -m venv (Join-Path $Root '.venv')
}
if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar .venv. Verifique a instalação Python e permissões na pasta.' }
$VenvPython = Join-Path $Root '.venv\Scripts\python.exe'
& $VenvPython -m pip install -r (Join-Path $Root 'requirements-windows.txt')
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependências. Verifique o acesso ao índice de pacotes e tente novamente.' }
Write-Host 'Instalação concluída. Use .\run.ps1 --demo ou .\run.ps1.'
Write-Host 'Conecte o ESP32 e escolha a porta COMx se houver mais de uma. Nenhum firmware foi gravado.'
