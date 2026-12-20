Set-Location $PSScriptRoot
$fw="$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319"
$py='python'
& ./build.ps1
if (!(Test-Path tools/bin/uv.exe)) {
  & $py -m pip install --no-deps --target tools uv==0.14.0
  if($LASTEXITCODE -ne 0){throw 'uv install failed'}
}
& $py package.py
if($LASTEXITCODE -ne 0){throw 'Payload verification failed'}
& "$fw/csc.exe" /nologo /target:winexe /platform:x64 /out:"Byte Idol Setup.exe" /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:Microsoft.CSharp.dll /resource:app.zip,app.zip Installer.cs
if($LASTEXITCODE -ne 0){throw 'Installer build failed'}
$p=Start-Process '.\Byte Idol Setup.exe' -ArgumentList '--check' -PassThru -Wait -WindowStyle Hidden
"Installer test exit code $($p.ExitCode)"
if($p.ExitCode -ne 0){throw "Installer check failed"}
Get-Item 'Byte Idol Setup.exe' | Select-Object Name,Length
