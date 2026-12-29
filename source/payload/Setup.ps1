param([switch]$PrepareOnly)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Set-Location -LiteralPath $PSScriptRoot
$root = $PSScriptRoot
$runtime = Join-Path $root 'runtime'
$py = Join-Path $runtime 'python.exe'
$marker = Join-Path $root 'ready.flag'
function RunPy {
    & $py -X utf8 @args
    if ($LASTEXITCODE -ne 0) { throw "Python process exited with code $LASTEXITCODE" }
}
try {
    Write-Host 'HebrewInk - first-time preparation (Internet required)' -ForegroundColor Cyan
    Write-Host "Destination: $root"
    Write-Host 'Allow several GB of free disk space. No administrator access is required.'
    if(-not [Environment]::Is64BitOperatingSystem){throw '64-bit Windows is required.'}
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if(-not (Test-Path -LiteralPath $py)){
        $zip = Join-Path $root 'python-runtime.zip'
        Write-Host 'Downloading private Python runtime...'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $zip
        $temp = Join-Path $root 'runtime-new'
        if(Test-Path $temp){Remove-Item -LiteralPath $temp -Recurse -Force}
        Expand-Archive -LiteralPath $zip -DestinationPath $temp -Force
        if(Test-Path $runtime){Remove-Item -LiteralPath $runtime -Recurse -Force}
        Move-Item -LiteralPath $temp -Destination $runtime
        Remove-Item -LiteralPath $zip -Force
    }
    $pth=Join-Path $runtime 'python312._pth'
    $pthContent=@('python312.zip','.','..','Lib\site-packages','import site')
    Set-Content -LiteralPath $pth -Value $pthContent -Encoding ASCII
    $env:PYTHONUTF8='1'
    $env:PIP_DISABLE_PIP_VERSION_CHECK='1'
    if(-not (Test-Path (Join-Path $runtime 'Lib\site-packages\pip'))){
        Write-Host 'Preparing package manager...'
        $pip = Join-Path $root 'get-pip.py'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile $pip
        RunPy $pip --no-warn-script-location
        Remove-Item -LiteralPath $pip -Force
    }
    if(-not (Test-Path (Join-Path $root 'deps.flag'))){
        Write-Host 'Installing local CPU recognition libraries...'
        RunPy -m pip install --no-cache-dir --no-warn-script-location --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.1'
        RunPy -m pip install --no-cache-dir --no-warn-script-location 'transformers==5.27.1' 'PySide6-Essentials==6.8.3' 'numpy<3' 'Pillow' 'opencv-python-headless' 'scipy' 'rapidfuzz' 'safetensors'
        RunPy -c 'import torch,cv2,numpy,scipy,PIL,rapidfuzz,safetensors; from transformers import ViTConfig,ViTModel; from PySide6 import QtWidgets; print(torch.__version__)'
        Set-Content -LiteralPath (Join-Path $root 'deps.flag') -Value 'ok' -Encoding ASCII
    }
    Write-Host 'Downloading both OCR models (approximately 1.43 GB)...'
    RunPy (Join-Path $root 'setup_models.py')
    Set-Content -LiteralPath $marker -Value 'ok' -Encoding ASCII
    Write-Host 'Preparation complete. You can disconnect Internet now.' -ForegroundColor Green
    if(-not $PrepareOnly){Start-Process -FilePath (Join-Path $runtime 'pythonw.exe') -ArgumentList ('"'+(Join-Path $root 'app.py')+'"') -WorkingDirectory $root}
} catch {
    Write-Host ("ERROR: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host 'Run the launcher again to retry. If torch DLL loading fails, install Microsoft VC++ Redistributable x64.'
    if(-not $PrepareOnly){Read-Host 'Press Enter to close'}
    exit 1
}
