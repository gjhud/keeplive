<#
.SYNOPSIS
    日志轮转监测脚本：扫描日志文件的大小，超过阈值（默认 2GB）时按分片大小
    （默认 200MB）切成多个文件，并清空原文件，避免磁盘被日志撑爆。

.DESCRIPTION
    - 支持一次性检查（-Once）和常驻轮询（-Daemon）两种模式。
    - 切分采用流式读写，不会一次性把 2GB 文件加载进内存。
    - 原文件使用"原地截断"（SetLength(0)）而不是删除，避免正在写入的进程
      因为文件句柄失效而报错。
    - 已轮转出来的分片通过命名规则识别，不会被重复处理。

.EXAMPLE
    # 立即检查一次
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\rotate-logs.ps1 -Once

.EXAMPLE
    # 常驻监测，每 5 分钟检查一次
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\rotate-logs.ps1 -Daemon -IntervalSeconds 300

.EXAMPLE
    # 预演，不真正改文件
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\rotate-logs.ps1 -Once -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    # 要监测的目录，默认为脚本所在目录
    [string[]]$Path              = $null,

    # 是否递归子目录
    [switch]$Recurse,

    # 触发轮转的阈值：默认 2GB
    [long]$ThresholdBytes        = 2GB,

    # 单个分片大小：默认 200MB
    [long]$ChunkBytes            = 200MB,

    # 认定为日志文件的通配名
    [string[]]$Include           = @('*.log', '*.err', '*.out', '*.jsonl', '*log*.txt'),

    # 轮询间隔（秒）
    [int]$IntervalSeconds        = 300,

    # 常驻模式
    [switch]$Daemon,

    # 单次模式
    [switch]$Once,

    # 脚本自身运行日志；留空则不写
    [string]$SelfLog             = $null
)

$ErrorActionPreference = 'Continue'

# PS 5.1 在 [CmdletBinding] 脚本的参数默认值阶段拿不到 $PSScriptRoot，故在此处解析
if (-not $Path -or $Path.Count -eq 0) { $Path = @($PSScriptRoot) }
if (-not $SelfLog) { $SelfLog = Join-Path $PSScriptRoot 'rotate-logs.log' }

# 分片命名形如 astrbot-20261127-120000-001.log，避免被再次当作大文件处理
$script:ChunkNamePattern = '-\d{8}-\d{6}-\d{3}\.[^.]+$'
# 跳过虚拟环境 / 依赖目录，避免无意义的海量扫描
$script:SkipDirPattern   = '(\.venv|node_modules|__pycache__|\.git|\.pytest_cache)[\\/]'

function Write-RunLog {
    param(
        [ValidateSet('INFO', 'WARN', 'ERROR')][string]$Level,
        [string]$Message
    )
    $line = '[{0}] [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Level, $Message
    Write-Host $line
    if ($SelfLog) {
        try { Add-Content -Path $SelfLog -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue } catch { }
    }
}

function Get-LogCandidates {
    param([string[]]$Directories)

    $result = @()
    foreach ($dir in $Directories) {
        if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
            Write-RunLog 'WARN' "目录不存在，已跳过：$dir"
            continue
        }
        $items = Get-ChildItem -LiteralPath $dir -File -Recurse:$Recurse -ErrorAction SilentlyContinue
        foreach ($item in $items) {
            if ($item.Length -lt $ThresholdBytes) { continue }
            if ($item.Name -match $script:ChunkNamePattern) { continue }
            if ($item.FullName -match $script:SkipDirPattern) { continue }

            $hit = $false
            foreach ($pattern in $Include) {
                if ($item.Name -like $pattern) { $hit = $true; break }
            }
            if (-not $hit) { continue }

            $result += $item
        }
    }
    return $result
}

function Split-LargeLog {
    param([System.IO.FileInfo]$File)

    $stamp   = Get-Date -Format 'yyyyMMdd-HHmmss'
    $base    = $File.BaseName
    $ext     = $File.Extension
    $dir     = $File.DirectoryName
    $length  = $File.Length
    $created = @()
    $buffer  = New-Object byte[] (1MB)
    $src     = $null
    $part    = 1

    try {
        # 以共享读写方式打开，尽量不阻塞正在写入的进程
        $src = [System.IO.File]::Open(
            $File.FullName,
            [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read,
            [System.IO.FileShare]::ReadWrite
        )

        $remaining = $length
        while ($remaining -gt 0) {
            $partName = '{0}-{1}-{2:D3}{3}' -f $base, $stamp, $part, $ext
            $partPath = Join-Path $dir $partName
            $toWrite  = [Math]::Min($ChunkBytes, $remaining)
            $written  = 0L
            $dst      = $null

            try {
                $dst = [System.IO.File]::Open(
                    $partPath,
                    [System.IO.FileMode]::CreateNew,
                    [System.IO.FileAccess]::Write,
                    [System.IO.FileShare]::None
                )
                $created += $partPath

                while ($written -lt $toWrite) {
                    $want = [int][Math]::Min($buffer.Length, $toWrite - $written)
                    $read = $src.Read($buffer, 0, $want)
                    if ($read -le 0) { break }
                    $dst.Write($buffer, 0, $read)
                    $written += $read
                }
            }
            finally {
                if ($dst) { $dst.Dispose() }
            }

            if ($written -le 0) { break }   # 防御性：避免异常情况下死循环
            $remaining -= $written
            Write-RunLog 'INFO' ("生成分片：{0} ({1:N1} MB)" -f $partName, ($written / 1MB))
            $part++
        }

        if ($remaining -eq 0) {
            if ($PSCmdlet.ShouldProcess($File.FullName, '切分后清空原文件')) {
                $trunc = $null
                try {
                    $trunc = [System.IO.File]::Open(
                        $File.FullName,
                        [System.IO.FileMode]::Open,
                        [System.IO.FileAccess]::Write,
                        [System.IO.FileShare]::ReadWrite
                    )
                    $trunc.SetLength(0)
                    Write-RunLog 'INFO' "已清空原文件：$($File.Name)"
                }
                catch {
                    Write-RunLog 'WARN' "清空原文件失败（分片已保留）：$($_.Exception.Message)"
                }
                finally {
                    if ($trunc) { $trunc.Dispose() }
                }
            }
        }
        else {
            Write-RunLog 'WARN' "切分未完整完成，原文件未清空：$($File.Name)"
        }
    }
    catch {
        Write-RunLog 'ERROR' "处理 $($File.FullName) 失败：$($_.Exception.Message)"
        # 清掉本次可能产生的不完整分片
        foreach ($p in $created) {
            try { Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue } catch { }
        }
    }
    finally {
        if ($src) { $src.Dispose() }
    }
}

function Invoke-Check {
    Write-RunLog 'INFO' ("开始检查：阈值 {0:N0} MB，分片 {1:N0} MB" -f ($ThresholdBytes / 1MB), ($ChunkBytes / 1MB))
    if ($ChunkBytes -le 0 -or $ThresholdBytes -le 0) {
        Write-RunLog 'ERROR' 'ThresholdBytes / ChunkBytes 必须大于 0'
        return
    }

    $files = @(Get-LogCandidates -Directories $Path)
    Write-RunLog 'INFO' "发现超过阈值的日志文件：$($files.Count) 个"
    foreach ($f in $files) {
        Write-RunLog 'INFO' ("处理 {0}，当前 {1:N0} MB" -f $f.FullName, ($f.Length / 1MB))
        Split-LargeLog -File $f
    }
    Write-RunLog 'INFO' '本轮检查结束'
}

if ($Daemon) {
    Write-RunLog 'INFO' "进入常驻模式，间隔 ${IntervalSeconds}s（Ctrl+C 退出）"
    while ($true) {
        try { Invoke-Check } catch { Write-RunLog 'ERROR' "检查异常：$($_.Exception.Message)" }
        Start-Sleep -Seconds $IntervalSeconds
    }
}
else {
    Invoke-Check
}
