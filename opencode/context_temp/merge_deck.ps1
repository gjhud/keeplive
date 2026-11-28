Add-Type -AssemblyName System.Drawing
$base = (Get-Location).Path
$cards = Join-Path $base 'data\attachments\20261127084114419_fbc7_deck_88f0b0f81837916f_cards.jpg'
$info = Join-Path $base 'data\attachments\20261127084116575_f24b_deck_88f0b0f81837916f_info.jpg'
$out = Join-Path $base 'data\temp\merged_deck_20261127.jpg'
$img1 = [System.Drawing.Image]::FromFile($cards)
$img2 = [System.Drawing.Image]::FromFile($info)
$w = [Math]::Max($img1.Width, $img2.Width)
$h = $img1.Height + $img2.Height + 12
$bmp = New-Object System.Drawing.Bitmap($w, $h)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::White)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.DrawImage($img1, 0, 0, $img1.Width, $img1.Height)
$g.DrawImage($img2, 0, $img1.Height + 12, $img2.Width, $img2.Height)
$g.Dispose()
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, 90L)
$bmp.Save($out, $codec, $params)
$params.Dispose()
$bmp.Dispose()
$img1.Dispose()
$img2.Dispose()
Write-Output $out
