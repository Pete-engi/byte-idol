$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Use a Windows x64 host with a compatible NVIDIA GPU.' }
Push-Location $PSScriptRoot
try {
    $python = '.venv\Scripts\python.exe'
    if (!(Test-Path $python)) {
        uv venv --python 3.11.18 .venv
        if ($LASTEXITCODE) { throw 'Python setup failed' }
    }
    uv pip install --python $python --no-cache --index https://download.pytorch.org/whl/cu128 torch==2.10.0+cu128 torchaudio==2.10.0+cu128
    if ($LASTEXITCODE) { throw 'PyTorch setup failed' }
    uv pip install --python $python --no-cache -r engine/locked.txt
    if ($LASTEXITCODE) { throw 'Engine dependencies failed' }
    & $python -E -s -X utf8 engine/setup.py
    if ($LASTEXITCODE) { throw 'Model setup failed' }
} finally {
    Pop-Location
}
