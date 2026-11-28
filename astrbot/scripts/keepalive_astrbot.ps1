# AstrBot 保活脚本：进程消失或 WebUI 端口假死时自动拉起
# 用法：powershell.exe -NoProfile -WindowStyle Hidden -File keepalive_astrbot.ps1

$ErrorActionPreference = 'Continue'

$Root          = $PSScriptRoot
$AstrbotExe    = Join-Path $env:USERPROFILE '.local\bin\astrbot.exe'
$KeepAliveLog  = Join-Path $Root 'keepalive.log'
$OutLog        = Join-Path $Root 'astrbot.log'
$ErrLog        = Join-Path $Root 'astrbot.err.log'
$CheckInterval = 10   # 检查间隔（秒）
$UnhealthyMax  = 3    # 进程在但端口连续不监听多少次后强制重启

$script:UnhealthyCount = 0

function Write-KeepAliveLog {
    param([string]$Message)
    $line = '[{0}] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    Add-Content -Path $KeepAliveLog -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue
}

function Get-AstrbotProcesses {
    # 只匹配 astrbot 的 CLI 进程链（python / astrbot.exe），避免误伤自身 PowerShell
    @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -in @('python.exe', 'astrbot.exe') -and
        $_.CommandLine -like '*astrbot.exe*' -and
        $_.CommandLine -match '\brun\b'
    })
}

function Test-PortListening {
    [bool](Get-NetTCPConnection -LocalPort 6185 -State Listen -ErrorAction SilentlyContinue)
}

function Stop-AstrbotProcesses {
    foreach ($p in (Get-AstrbotProcesses)) {
        try { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue } catch { }
    }
    Start-Sleep -Seconds 3
}

function Start-Astrbot {
    if (-not (Test-Path $AstrbotExe)) {
        Write-KeepAliveLog "错误：找不到 astrbot.exe ($AstrbotExe)"
        return
    }
    # 日志超过 5MB 时归档，避免无限增长
    if ((Test-Path $OutLog) -and ((Get-Item $OutLog).Length -gt 5MB)) {
        $archive = Join-Path $Root ('astrbot-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
        Move-Item $OutLog $archive -Force -ErrorAction SilentlyContinue
    }
    $env:PATH = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\AppData\Roaming\uv\tools\astrbot\Scripts;$env:PATH"
    try {
        $proc = Start-Process -FilePath $AstrbotExe -ArgumentList 'run' `
            -WorkingDirectory $Root `
            -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog `
            -WindowStyle Hidden -PassThru
        Write-KeepAliveLog "已拉起 AstrBot，PID=$($proc.Id)"
    } catch {
        Write-KeepAliveLog "拉起失败：$($_.Exception.Message)"
    }
}

Write-KeepAliveLog "保活脚本启动，检查间隔 ${CheckInterval}s"

while ($true) {
    try {
        $procs = Get-AstrbotProcesses
        if ($procs.Count -eq 0) {
            Write-KeepAliveLog '未检测到 AstrBot 进程，正在拉起...'
            Start-Astrbot
            $script:UnhealthyCount = 0
            Start-Sleep -Seconds 15   # 等待启动完成，避免启动期误判
        } elseif (-not (Test-PortListening)) {
            $script:UnhealthyCount++
            if ($script:UnhealthyCount -ge $UnhealthyMax) {
                Write-KeepAliveLog "WebUI 端口 6185 连续 $UnhealthyMax 次无响应，强制重启..."
                Stop-AstrbotProcesses
                Start-Astrbot
                $script:UnhealthyCount = 0
                Start-Sleep -Seconds 15
            }
        } else {
            $script:UnhealthyCount = 0
        }
    } catch {
        Write-KeepAliveLog "检查异常：$($_.Exception.Message)"
    }
    Start-Sleep -Seconds $CheckInterval
}
