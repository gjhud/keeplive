
# keeplive 自动备份脚本：同步内容到仓库并推送 GitHub
# 由计划任务 keeplive-backup 每天 10:00 和 22:00 触发

$ErrorActionPreference = 'Continue'

$Repo     = 'C:\Users\Administrator\Documents\keeplive'
$SrcRoot  = 'C:\Users\Administrator\Documents\默认项目'
$Git      = 'C:\Program Files\Git\cmd\git.exe'
$LogFile  = Join-Path $Repo 'backup.log'
$Env:GIT_SSH_COMMAND = 'ssh -o StrictHostKeyChecking=accept-new'
$Env:GIT_TERMINAL_PROMPT = '0'

function Write-Log {
    param([string]$Msg)
    $line = '[{0}] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Msg
    Add-Content -Path $LogFile -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue
}

# --- 全库脱敏（第 6.5 步）------------------------------------------------
# 背景：脚本原先只脱敏 opencode 的 service.json，但 data\config 下的
# abconf_*.json、plugins\data\cmd_config.json 里带 dashboard/password、
# dashboard/pbkdf2_password 等明文凭据，被原样推上远端。
#
# 实现下沉到独立的 sanitize_repo.py（Python）。理由：按"字段名 + JSON 解析"
# 定位凭据、再按原值精确文本替换，才能既覆盖 camelCase（apiKey）又不破坏
# 缩进与 JSON 结构。PowerShell 正则写不出这套逻辑，实测还会误伤 uv.lock
# 里合法的 sha256 校验和。
#
# 这一步必须排在 git 提交之前：一旦先 add/commit，凭据就进提交历史了，
# 事后清理要重写历史，代价远高于脱敏。

function Sanitize-Repo {
    $script = Join-Path $SrcRoot 'sanitize_repo.py'
    if (-not (Test-Path $script)) {
        Write-Log "脱敏脚本缺失: $script （跳过，存在凭据外泄风险）"
        return
    }
    # 优先用 AstrBot 自带的 uv python（本机 3.12），避免落到系统 python
    $pyCandidates = @(
        'C:\Users\Administrator\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe',
        (Get-Command python -ErrorAction SilentlyContinue).Source,
        'python'
    )
    foreach ($py in $pyCandidates) {
        try {
            $out = & $py $script $Repo 2>&1
            foreach ($l in $out) { Write-Log ("脱敏器: $l") }
            if ($LASTEXITCODE -eq 0) { return }
        } catch { }
    }
    Write-Log '脱敏器全部失败，本轮跳过脱敏（存在凭据外泄风险）'
}

function Invoke-Backup {
    $stamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    Write-Log "=== 备份开始 $stamp ==="

    # 1 插件与配置
    $pairs = @(
        @("$SrcRoot\data\plugins",    "$Repo\astrbot\plugins"),
        @("$SrcRoot\data\config",     "$Repo\astrbot\config"),
        @("$SrcRoot\data\plugin_data\bilikards", "$Repo\astrbot\plugin_data\bilikards")
    )
    foreach ($p in $pairs) {
        robocopy $p[0] $p[1] /MIR /XD __pycache__ .git node_modules /XF *.tmp /NFL /NDL /NJH /NP | Out-Null
        Write-Log ("robocopy {0} -> 退出码 {1}" -f $p[0], $LASTEXITCODE)
    }

    # 2 脚本（含脱敏器：脱敏逻辑在仓库外无法被仓库自举，必须一并入库）
    foreach ($f in 'keepalive_astrbot.ps1','rotate-logs.ps1','start_astrbot.ps1',
                 'sanitize_repo.py','keeplive_backup.ps1') {
        $s = Join-Path $SrcRoot $f
        if (Test-Path $s) { Copy-Item $s (Join-Path $Repo "astrbot\scripts\$f") -Force }
    }

    # 3 kards_engine（只正式文件）
    $keSrc = Join-Path $SrcRoot 'kards_engine'
    $keDst = Join-Path $Repo 'astrbot\kards_engine'
    if (Test-Path $keSrc) {
        New-Item -ItemType Directory -Force -Path $keDst | Out-Null
        foreach ($f in 'README.md','__init__.py','__main__.py','board_render.py','kards_engine.py',
                       'per_card_effects.py','semantic_rules.py','skipped_card_hooks.py',
                       'qq_kards_adapter.py','test_kards_engine.py','test_kards_engine_hooks.py') {
            $s = Join-Path $keSrc $f
            if (Test-Path $s) { Copy-Item $s (Join-Path $keDst $f) -Force }
        }
    }

    # 4 opencode 配置脱敏
    $cfgSrc = "$env:USERPROFILE\.config\opencode"
    $cfgDst = Join-Path $Repo 'opencode\config'
    New-Item -ItemType Directory -Force -Path $cfgDst | Out-Null
    if (Test-Path "$cfgSrc\opencode.json") { Copy-Item "$cfgSrc\opencode.json" "$cfgDst\opencode.json" -Force }
    if (Test-Path "$cfgSrc\service.json") {
        try {
            $raw = Get-Content "$cfgSrc\service.json" -Raw -Encoding UTF8 | ConvertFrom-Json
            $json = $raw | ConvertTo-Json -Depth 10
            $json = $json -replace '"password"\s*:\s*"[^"]*"', '"password": "<REDACTED>"'
            $json = $json -replace '"secret"\s*:\s*"[^"]*"', '"secret": "<REDACTED>"'
            Set-Content -Path "$cfgDst\service.json" -Value $json -Encoding UTF8
        } catch { Write-Log "service.json 处理失败: $($_.Exception.Message)" }
    }

    # 5 opencode context（db 三件套 + shell + log）
    $ctxSrc = "$env:USERPROFILE\.local\share\opencode"
    $ctxDst = Join-Path $Repo 'opencode\context'
    New-Item -ItemType Directory -Force -Path $ctxDst | Out-Null
    foreach ($f in 'opencode.db','opencode.db-wal','opencode.db-shm') {
        $s = Join-Path $ctxSrc $_
        if (Test-Path $s) { Copy-Item $s (Join-Path $ctxDst $_) -Force -ErrorAction SilentlyContinue }
    }
    foreach ($f in 'shell','log') {
        $s = Join-Path $ctxSrc $_
        $d = Join-Path $ctxDst $_
        if (Test-Path $s) {
            if (Test-Path $d) { Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue }
            Copy-Item $s $d -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    # 6 全库脱敏（必须在 git 提交之前，否则凭据先入库）
    Sanitize-Repo

    # 7 git 提交推送
    & $Git -C $Repo add -A 2>&1 | Out-Null
    $status = & $Git -C $Repo status --porcelain
    if ($status) {
        $msg = "自动备份 " + (Get-Date -Format 'yyyy-MM-dd HH:mm')
        & $Git -C $Repo -c user.name=gjhud -c user.email=3845830599@qq.com commit -m $msg 2>&1 | Out-Null
        Write-Log "已提交: $msg"
    } else {
        Write-Log '无变化，跳过提交'
    }

    $push = & $Git -C $Repo push origin main 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Log '推送成功'
    } else {
        Write-Log "推送失败: $push"
    }
    Write-Log '=== 备份结束 ==='
}

# 本地工作区不存在时先从远端拉回（本地仓库灾变备份后删除，用时自动重建）
if (-not (Test-Path $Repo)) {
    & $Git clone git@github.com:gjhud/keeplive.git $Repo 2>&1 | Out-Null
}

Invoke-Backup
