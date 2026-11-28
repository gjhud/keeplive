$ErrorActionPreference = 'Continue'
$root = 'C:\Users\Administrator\Documents\默认项目'
$script = Join-Path $root 'keepalive_astrbot.ps1'

$keep = @(Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -ne $PID -and
    $_.Name -eq 'powershell.exe' -and
    $_.CommandLine -like '*-File*keepalive_astrbot.ps1*'
})
foreach ($p in $keep) {
    try { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue } catch {}
}

$ab = @(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -in @('python.exe', 'astrbot.exe') -and
    $_.CommandLine -like '*astrbot.exe*' -and
    $_.CommandLine -match '\brun\b'
})
foreach ($p in $ab) {
    try { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue } catch {}
}
Start-Sleep -Seconds 4
Write-Output "stopped keepalive=$($keep.Count) astrbot=$($ab.Count)"

$k = Start-Process -FilePath 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' `
    -ArgumentList @('-NoProfile', '-WindowStyle', 'Hidden', '-ExecutionPolicy', 'Bypass', '-File', $script) `
    -WindowStyle Hidden -PassThru
Write-Output "new keepalive PID=$($k.Id)"

for ($i = 0; $i -lt 12; $i++) {
    Start-Sleep -Seconds 5
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:6185' -UseBasicParsing -TimeoutSec 5
        if ($r.StatusCode -eq 200) { break }
    } catch {}
}
Write-Output "webui=$((Invoke-WebRequest -Uri 'http://127.0.0.1:6185' -UseBasicParsing -TimeoutSec 10).StatusCode)"
try {
    Write-Output "bridge=$((Invoke-WebRequest -Uri 'http://127.0.0.1:28894' -UseBasicParsing -TimeoutSec 10).StatusCode)"
} catch {
    Write-Output "bridge=ERR"
}
Get-CimInstance Win32_Process | Where-Object {
    $_.Name -in @('python.exe', 'astrbot.exe') -and
    $_.CommandLine -like '*astrbot.exe*' -and
    $_.CommandLine -match '\brun\b'
} | Select-Object ProcessId, ParentProcessId, Name | Format-Table -AutoSize
Get-Content (Join-Path $root 'keepalive.log') -Encoding UTF8 -Tail 6
