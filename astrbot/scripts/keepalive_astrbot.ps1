# AstrBot 保活脚本（最终版）：进程消失或 WebUI 端口假死时自动拉起
# 用法：powershell.exe -NoProfile -WindowStyle Hidden -File keepalive_astrbot.ps1

$ErrorActionPreference = 'Continue'

$Root          = $PSScriptRoot
$AstrbotExe    = Join-Path $env:USERPROFILE '.local\bin\astrbot.exe'
$KeepAliveLog  = Join-Path $Root 'keepalive.log'
$HeartbeatFile = Join-Path $Root '.keepalive_heartbeat'
$OutLog        = Join-Path $Root 'astrbot.log'
$ErrLog        = Join-Path $Root 'astrbot.err.log'
$CheckInterval = 10   # 检查间隔（秒）
$UnhealthyMax  = 3    # 进程在但端口连续不监听多少次后强制重启
$HeartbeatInterval = 15

# 日志轮转配置
$LogRotateThreshold = 512MB
$LogRotateChunk     = 512MB
$LogRotateInclude   = @('*.log', '*.err', '*.out', '*.jsonl', '*log*.txt')
$LogRotateLast      = 0

$script:UnhealthyCount = 0

function Write-KeepAliveLog {
    param([string]$Message, [string]$Level = 'INFO')
    $time = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $line = "[$time] [$Level] $Message"
    try {
        Add-Content -Path $KeepAliveLog -Value $line -Encoding UTF8 -ErrorAction Stop
    } catch {
        Write-Warning "写入日志失败：$($_.Exception.Message)"
        try {
            Set-Content -Path $KeepAliveLog -Value ($line + "`n") -Encoding UTF8 -Append -ErrorAction Stop
        } catch {
            Write-Warning "无法写入$KeepAliveLog - $_"
        }
    }
}

function Get-AstrbotProcesses {
    $results = @()
    try {
        $procList = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue
        foreach ($proc in $procList) {
            $cmdline = $proc.CommandLine
            if ($cmdline -like '*astrbot.exe*' -and $cmdline -match '\brun\b') {
                $results += $proc
            }
        }
    } catch {
        Write-KeepAliveLog "获取 AstrBot 进程列表失败：$($_.Exception.Message)" 'WARN'
    }
    return $results
}

function Test-PortListening {
    [bool](Get-NetTCPConnection -LocalPort 6185 -State Listen -ErrorAction SilentlyContinue)
}

function Invoke-LogRotate {
    $rotated = 0
    try {
        foreach ($dir in @($Root, (Join-Path $Root 'data'))) {
            if (-not (Test-Path $dir)) { continue }
            $files = Get-ChildItem $dir -File -ErrorAction SilentlyContinue | Where-Object {
                $n = $_.Name
                ($LogRotateInclude | Where-Object { $n -like $_ }).Count -gt 0
            }
            foreach ($f in $files) {
                if ($f.Name -match '-\d{8}-\d{6}-\d+\.') { continue }
                if ($f.Length -lt $LogRotateThreshold) { continue }
                try {
                    $stem   = [System.IO.Path]::GetFileNameWithoutExtension($f.Name)
                    $ext    = $f.Extension
                    $stamp  = Get-Date -Format 'yyyyMMdd-HHmmss'
                    $part   = 0
                    $utf8   = [System.Text.Encoding]::UTF8
                    $reader = [System.IO.StreamReader]::new($f.FullName, $utf8, $true)
                    try {
                        $buffer = [char[]]::new(1MB)
                        while ($true) {
                            $read = $reader.Read($buffer, 0, $buffer.Length)
                            if ($read -le 0) { break }
                            $part++
                            $chunkName = '{0}-{1}-{2:D3}{3}' -f $stem, $stamp, $part, $ext
                            $chunkPath = Join-Path $dir $chunkName
                            $writer = [System.IO.StreamWriter]::new($chunkPath, $false, [System.Text.Encoding]::UTF8)
                            try { $writer.Write($buffer, 0, $read) } finally { $writer.Close() }
                            if ($read -lt $buffer.Length) { break }
                        }
                    } finally { $reader.Close() }
                    $stream = [System.IO.FileStream]::new($f.FullName, 'Open', 'ReadWrite')
                    try { $stream.SetLength(0) } finally { $stream.Close() }
                    Write-KeepAliveLog ("日志轮转: {0} ({1:N0}MB) -> {2} 个分片" -f $f.Name, ($f.Length / 1MB), $part)
                    $rotated++
                } catch {
                    Write-KeepAliveLog "日志轮转失败 $($f.Name): $($_.Exception.Message)" 'ERROR'
                }
            }
        }
    } catch {
        Write-KeepAliveLog "日志轮转异常：$($_.Exception.Message)" 'ERROR'
    }
    return $rotated
}

function Stop-AstrbotProcesses {
    foreach ($p in (Get-AstrbotProcesses)) {
        try {
            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
            Write-KeepAliveLog "已停止 AstrBot 进程 PID=$($p.ProcessId)" 'INFO'
        } catch {
            Write-KeepAliveLog "停止 AstrBot 进程 PID=$($p.ProcessId) 失败：$($_.Exception.Message)" 'ERROR'
        }
    }
    Start-Sleep -Seconds 3
}

function Start-Astrbot {
    if (-not (Test-Path $AstrbotExe)) {
        Write-KeepAliveLog "错误：找不到 astrbot.exe ($AstrbotExe)" 'ERROR'
        return $false
    }
    if ((Test-Path $OutLog) -and ((Get-Item $OutLog).Length -gt 5MB)) {
        $archive = Join-Path $Root ('astrbot-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
        try {
            Move-Item $OutLog $archive -Force -ErrorAction SilentlyContinue
            Write-KeepAliveLog "已归档旧日志 $archive" 'INFO'
        } catch {
            Write-KeepAliveLog "归档日志失败：$($_.Exception.Message)" 'ERROR'
        }
    }
    $env:PATH = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\AppData\Roaming\uv\tools\astrbot\Scripts;$env:PATH"
    $env:ASTRBOT_RELOAD = '1'
    try {
        $proc = Start-Process -FilePath $AstrbotExe -ArgumentList 'run' `
            -WorkingDirectory $Root `
            -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog `
            -WindowStyle Hidden -PassThru
        Write-KeepAliveLog "已拉起 AstrBot，PID=$($proc.Id)" 'INFO'
        Start-Sleep -Seconds 5
        if (Test-PortListening) {
            Write-KeepAliveLog "AstrBot 启动成功，WebUI 端口可用" 'INFO'
            return $true
        } else {
            Write-KeepAliveLog "警告：AstrBot 启动后 WebUI 端口仍不可用，强制重启" 'WARN'
            Stop-AstrbotProcesses
            Start-Sleep -Seconds 3
            $proc2 = Start-Process -FilePath $AstrbotExe -ArgumentList 'run' `
                -WorkingDirectory $Root `
                -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog `
                -WindowStyle Hidden -PassThru
            Write-KeepAliveLog "AstrBot 二次拉起，PID=$($proc2.Id)" 'WARN'
            return $false
        }
    } catch {
        Write-KeepAliveLog "拉起 AstrBot 失败：$($_.Exception.Message)" 'ERROR'
        return $false
    }
}

function Get-AllKeepAlivePids {
    try {
        $pids = @()
        Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID } | ForEach-Object { $pids += $_.Id }
        $cmdLines = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessId -in $pids } | Select-Object ProcessId,CommandLine
        foreach ($c in $cmdLines) {
            try {
                if ($c.CommandLine -like "*keepalive_astrbot.ps1*") {
                    $c.ProcessId
                }
            } catch { }
        }
    } catch { }
}

function Register-SelfRestart {
    try {
        $taskName = 'astrbot_keepalive_self'
        if (-not (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue)) {
            $taskAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`""
            $taskTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Seconds 30)
            $taskSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
            $user = [Environment]::UserName
            Register-ScheduledTask -TaskName $taskName -Action $taskAction -Trigger $taskTrigger -Settings $taskSettings -User $user -Force | Out-Null
            Write-KeepAliveLog "自重启任务已注册：$taskName" 'INFO'
        }
    } catch {
        Write-KeepAliveLog "注册自重启任务失败：$($_.Exception.Message)" 'ERROR'
    }
}

function Start-HeartbeatJob {
    try {
        $jobName = "astrbot_heartbeat_" + $PID
        Start-Job -ScriptBlock {
            param($file, $interval)
            while ($true) {
                try {
                    Set-Content -Path $file -Value "heartbeat=$(Get-Date -Format 'o') pid=$PID" -Encoding UTF8 -ErrorAction SilentlyContinue
                    Start-Sleep -Seconds $interval
                } catch {
                    Start-Sleep -Seconds 5
                }
            }
        } -ArgumentList $HeartbeatFile, $HeartbeatInterval -Name $jobName -ErrorAction SilentlyContinue
        Write-KeepAliveLog "后台心跳作业已启动" 'INFO'
        return $true
    } catch {
        Write-KeepAliveLog "后台心跳作业启动失败：$($_.Exception.Message)" 'WARN'
        return $false
    }
}

function Stop-HeartbeatJob {
    $jobs = Get-Job -Name "astrbot_heartbeat_*" -ErrorAction SilentlyContinue
    if ($jobs) {
        Stop-Job $jobs -ErrorAction SilentlyContinue
        Remove-Job $jobs -Force -ErrorAction SilentlyContinue
        Write-KeepAliveLog "已停止心跳作业" 'INFO'
    }
}

# 清理处理
$originalExitHandler = $NULL
$originalExitHandler = LastExitCode
Register-EngineEvent -SourceIdentifier PowerShell.Exiting -Action {
    Stop-HeartbeatJob
    Write-KeepAliveLog "保活脚本退出" 'INFO'
} -ErrorAction SilentlyContinue

# 主程序入口
Write-Host "AstrBot 保活脚本启动 (PID=$PID) ..." -ForegroundColor Green

# 检查重复实例
$existing = Get-AllKeepAlivePids | Where-Object { $_ -ne $PID }
if ($existing) {
    Write-KeepAliveLog "检测到保活脚本已运行 (PID=$existing)" 'WARN'
    exit 1
}

# 注册自重启
Register-SelfRestart

# 启动心跳
Start-HeartbeatJob

Write-KeepAliveLog "保活脚本启动，检查间隔 ${CheckInterval}s"
Write-KeepAliveLog "日志轮转已并入：阈值 $LogRotateThreshold，分片 $LogRotateChunk，每 30 分钟扫描"

# 检查 AstrBot 初始状态
$StartTime = Get-Date
if (Test-PortListening) {
    Write-KeepAliveLog "启动时检测到 AstrBot 正在运行，跳过自动拉起" 'INFO'
    $script:UnhealthyCount = 0
} else {
    Write-KeepAliveLog "启动时未检测到 AstrBot 进程，尝试拉起" 'INFO'
    $result = Start-Astrbot
    if (-not $result) {
        Write-KeepAliveLog "初始拉起 AstrBot 未成功" 'WARN'
    }
}

# 主循环
while ($true) {
    try {
        # 每 30 分钟做一轮日志轮转扫描
        $now = [DateTime]::UtcNow.Ticks
        if (($now - $LogRotateLast) -gt ([TimeSpan]::FromMinutes(30).Ticks)) {
            $script:LogRotateLast = $now
            $rotated = Invoke-LogRotate -Paths @($Root, (Join-Path $Root 'data')) `
                -Threshold $LogRotateThreshold -Chunk $LogRotateChunk -Include $LogRotateInclude
            if ($rotated -gt 0) {
                Write-KeepAliveLog "本轮轮转完成，处理 $rotated 个文件" 'INFO'
            }
        }

        $procs = Get-AstrbotProcesses
        if ($procs.Count -eq 0) {
            Write-KeepAliveLog '未检测到 AstrBot 进程，正在拉起...' 'INFO'
            Start-Astrbot
            $script:UnhealthyCount = 0
            Start-Sleep -Seconds 15
        } elseif (-not (Test-PortListening)) {
            $script:UnhealthyCount++
            if ($script:UnhealthyCount -ge $UnhealthyMax) {
                Write-KeepAliveLog "WebUI 端口 6185 连续 $UnhealthyMax 次无响应，强制重启..." 'WARN'
                Stop-AstrbotProcesses
                Start-Astrbot
                $script:UnhealthyCount = 0
                Start-Sleep -Seconds 15
            }
        } else {
            $script:UnhealthyCount = 0
        }

    } catch {
        Write-KeepAliveLog "检查异常：$($_.Exception.Message)" 'ERROR'
        Write-KeepAliveLog "堆栈: $($_.ScriptStackTrace)" 'DEBUG'
    }
    Start-Sleep -Seconds $CheckInterval
}
