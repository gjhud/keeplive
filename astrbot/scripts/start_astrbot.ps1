# 启动 AstrBot（在本目录下运行）
$env:PATH = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\AppData\Roaming\uv\tools\astrbot\Scripts;$env:PATH"
Set-Location -Path $PSScriptRoot
astrbot run
