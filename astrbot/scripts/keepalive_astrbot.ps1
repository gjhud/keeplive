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

# ---- 日志轮转配置（原 LogRotate-2GB-200MB 计划任务已并入此处）----
$LogRotateThreshold = 512MB   # 单文件超过此大小触发轮转
$LogRotateChunk     = 512MB   # 每个分片大小
$LogRotateInclude   = @('*.log', '*.err', '*.out', '*.jsonl', '*log*.txt')   # 认定为日志的通配名
$LogRotateLast      = 0       # 上次轮转时间戳（每 30 分钟扫一轮）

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

function Invoke-LogRotate {
    # 流式日志轮转：超阈值切成 200MB 分片，原文件原地截断
    # 分片命名 xxx-20261214-000500-001.log，命名规则匹配到就跳过，避免重复处理
    param(
        [string[]]$Paths,
        [long]$Threshold,
        [long]$Chunk,
        [string[]]$Include
    )
    $rotated = 0
    foreach ($dir in $Paths) {
        if (-not (Test-Path $dir)) { continue }
        $files = Get-ChildItem $dir -File -ErrorAction SilentlyContinue | Where-Object {
            $n = $_.Name
            ($Include | Where-Object { $n -like $_ }).Count -gt 0
        }
        foreach ($f in $files) {
            # 已是分片（匹配 -YYYYMMDD-HHmmss-NNN 后缀）的不再处理
            if ($f.Name -match '-\d{8}-\d{6}-\d+\.') { continue }
            if ($f.Length -lt $Threshold) { continue }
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
                        # 单文件不足一个分片且已是最后一段时不再多切
                        if ($read -lt $buffer.Length) { break }
                    }
                } finally { $reader.Close() }
                # 原地截断，避免正在写入的进程句柄失效
                $stream = [System.IO.FileStream]::new($f.FullName, 'Open', 'ReadWrite')
                try { $stream.SetLength(0) } finally { $stream.Close() }
                Write-KeepAliveLog ("日志轮转: {0} ({1:N0}MB) -> {2} 个分片" -f $f.Name, ($f.Length / 1MB), $part)
                $rotated++
            } catch {
                Write-KeepAliveLog "日志轮转失败 $($f.Name): $($_.Exception.Message)"
            }
        }
    }
    return $rotated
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
        # 打开 AstrBot 插件热重载：改 data/plugins 下任意 .py 后自动 reload，无需重启
        # （AstrBot star_manager: if os.getenv("ASTRBOT_RELOAD", "0") == "1")
        $env:ASTRBOT_RELOAD = '1'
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
Write-KeepAliveLog "日志轮转已并入：阈值 $LogRotateThreshold，分片 $LogRotateChunk，每 30 分钟扫描"

while ($true) {
    try {
        # ---- 每 30 分钟做一轮日志轮转扫描 ----
        $now = [DateTime]::UtcNow.Ticks
        if (($now - $LogRotateLast) -gt ([TimeSpan]::FromMinutes(30).Ticks)) {
            $script:LogRotateLast = $now
            $rotated = Invoke-LogRotate -Paths @($Root, (Join-Path $Root 'data')) `
                -Threshold $LogRotateThreshold -Chunk $LogRotateChunk -Include $LogRotateInclude
            if ($rotated -gt 0) {
                Write-KeepAliveLog "本轮轮转完成，处理 $rotated 个文件"
            }
        }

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
