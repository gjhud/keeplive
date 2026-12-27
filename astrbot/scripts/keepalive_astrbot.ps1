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
$StartupWaitSeconds = 600   # 启动等待上限（秒），避免冷启动慢时被误杀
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
    try {
        return @(Get-Process -Name 'astrbot' -ErrorAction SilentlyContinue)
    } catch {
        Write-KeepAliveLog "获取 AstrBot 进程列表失败：$($_.Exception.Message)" 'WARN'
        return @()
    }
}

function Test-PortListening {
    try {
        $listeners = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
        foreach ($ep in $listeners) {
            if ($ep.Port -eq 6185) { return $true }
        }
        return $false
    } catch {
        return $false
    }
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
    foreach ($p in @(Get-AstrbotProcesses)) {
        $procId = $p.Id
        try {
            & taskkill.exe /PID $procId /T /F 2>$null | Out-Null
            Start-Sleep -Milliseconds 800
            if (Get-Process -Id $procId -ErrorAction SilentlyContinue) {
                Stop-Process -Id $procId -Force -ErrorAction Stop
            }
            Write-KeepAliveLog "已停止 AstrBot 进程树 PID=$procId" 'INFO'
        } catch {
            Write-KeepAliveLog "停止 AstrBot 进程树 PID=$procId 失败：$($_.Exception.Message)" 'ERROR'
            try { Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue } catch {}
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
        $startedAt = Get-Date
        $deadline = $startedAt.AddSeconds($StartupWaitSeconds)
        $lastNotice = $startedAt
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Seconds 2
            if (Test-PortListening) {
                Write-KeepAliveLog "AstrBot 启动成功，WebUI 端口可用（耗时 $([int]((Get-Date) - $startedAt).TotalSeconds)s）" 'INFO'
                return $true
            }
            try {
                if ($proc.HasExited) {
                    Write-KeepAliveLog "AstrBot 启动进程已退出，PID=$($proc.Id)，ExitCode=$($proc.ExitCode)" 'WARN'
                    break
                }
            } catch {}
            if (((Get-Date) - $lastNotice).TotalSeconds -ge 60) {
                $waited = [int]((Get-Date) - $startedAt).TotalSeconds
                Write-KeepAliveLog "AstrBot 启动中，PID=$($proc.Id)，已等待 ${waited}s / ${StartupWaitSeconds}s" 'INFO'
                $lastNotice = Get-Date
            }
        }
        Write-KeepAliveLog "警告：AstrBot 未能在 ${StartupWaitSeconds}s 内就绪（PID=$($proc.Id)），交由主循环处理" 'WARN'
        return $false
    } catch {
        Write-KeepAliveLog "拉起 AstrBot 失败：$($_.Exception.Message)" 'ERROR'
        return $false
    }
}

function Start-HeartbeatJob {
    try {
        $jobName = "astrbot_heartbeat_" + $PID
        Start-Job -ScriptBlock {
            param($file, $interval, $mainPid)
            while ($true) {
                try {
                    Set-Content -Path $file -Value "heartbeat=$(Get-Date -Format 'o') pid=$mainPid" -Encoding UTF8 -ErrorAction SilentlyContinue
                    Start-Sleep -Seconds $interval
                } catch {
                    Start-Sleep -Seconds 5
                }
            }
        } -ArgumentList $HeartbeatFile, $HeartbeatInterval, $PID -Name $jobName -ErrorAction SilentlyContinue
        Write-KeepAliveLog "后台心跳作业已启动 (主进程 PID=$PID)" 'INFO'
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

# 主程序入口
Write-Host "AstrBot 保活脚本启动 (PID=$PID) ..." -ForegroundColor Green

# 单实例互斥锁（替代耗时的 WMI 命令行扫描）
$script:KeepAliveMutex = $null
try {
    $createdNew = $false
    $script:KeepAliveMutex = [System.Threading.Mutex]::new($true, 'Local\AstrBot-KeepAlive-Mutex', [ref]$createdNew)
    if (-not $createdNew) {
        Write-KeepAliveLog "检测到保活脚本已运行，本实例 (PID=$PID) 退出" 'WARN'
        exit 1
    }
} catch {
    Write-KeepAliveLog "保活单实例锁初始化失败：$($_.Exception.Message)" 'ERROR'
    exit 1
}

# 清理处理
Register-EngineEvent -SourceIdentifier PowerShell.Exiting -Action {
    Stop-HeartbeatJob
    Write-KeepAliveLog "保活脚本退出" 'INFO'
} -ErrorAction SilentlyContinue | Out-Null

# 启动心跳（自恢复由计划任务 AstrBot-KeepAlive 的每分钟重复触发负责）
Start-HeartbeatJob

Write-KeepAliveLog "保活脚本启动，检查间隔 ${CheckInterval}s，启动等待上限 ${StartupWaitSeconds}s"
Write-KeepAliveLog "日志轮转已并入：阈值 $LogRotateThreshold，分片 $LogRotateChunk，每 30 分钟扫描"

# 检查 AstrBot 初始状态
$StartTime = Get-Date
$initialProcs = @(Get-AstrbotProcesses)
if (Test-PortListening) {
    Write-KeepAliveLog "启动时检测到 AstrBot 正在运行，跳过自动拉起" 'INFO'
    $script:UnhealthyCount = 0
} elseif ($initialProcs.Count -gt 0) {
    Write-KeepAliveLog "启动时检测到 AstrBot 进程 (PID=$($initialProcs[0].Id)) 但端口未就绪，等待其完成启动..." 'INFO'
    $adoptDeadline = (Get-Date).AddSeconds($StartupWaitSeconds)
    $adoptedNotice = Get-Date
    while ((Get-Date) -lt $adoptDeadline) {
        Start-Sleep -Seconds 2
        if (Test-PortListening) { break }
        if (@(Get-AstrbotProcesses).Count -eq 0) { break }
        if (((Get-Date) - $adoptedNotice).TotalSeconds -ge 60) {
            Write-KeepAliveLog "等待已有 AstrBot 进程完成启动，已等待 $([int]((Get-Date) - $StartTime).TotalSeconds)s / ${StartupWaitSeconds}s" 'INFO'
            $adoptedNotice = Get-Date
        }
    }
    if (Test-PortListening) {
        Write-KeepAliveLog "已有 AstrBot 未重启即完成启动，WebUI 端口可用" 'INFO'
        $script:UnhealthyCount = 0
    } else {
        Write-KeepAliveLog "已有 AstrBot 进程在等待期内未就绪，交由主循环处理" 'WARN'
    }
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
            $rotated = Invoke-LogRotate
            if ($rotated -gt 0) {
                Write-KeepAliveLog "本轮轮转完成，处理 $rotated 个文件" 'INFO'
            }
        }

        $procs = @(Get-AstrbotProcesses)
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
