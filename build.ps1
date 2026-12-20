$fw="$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319"
Set-Location $PSScriptRoot
& "$fw/csc.exe" /nologo /target:winexe /platform:x64 /codepage:65001 /out:"Song Lab.exe" /r:"$fw/WPF/PresentationFramework.dll" /r:"$fw/WPF/PresentationCore.dll" /r:"$fw/WPF/WindowsBase.dll" /r:"$fw/System.Xaml.dll" SongLab.cs
if($LASTEXITCODE -ne 0){throw 'Compilation failed'}else{
    $p=Start-Process -FilePath '.\Song Lab.exe' -ArgumentList '--check' -WindowStyle Hidden -Wait -PassThru
    $p.ExitCode
    if($p.ExitCode -ne 0){Get-Content check.log -First 8;throw "Window check failed"}
}
