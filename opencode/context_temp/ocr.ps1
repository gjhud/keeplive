Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.WindowsRuntimeSystemExtensions
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Media.Ocr,ContentType=WindowsRuntime]
$file = [Windows.Storage.StorageFile]::GetFileFromPathAsync('C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261127085339441_fb88.jpg').AsTask().GetAwaiter().GetResult()
$stream = $file.OpenAsync([Windows.Storage.FileAccessMode]::Read).AsTask().GetAwaiter().GetResult()
$decoder = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream).AsTask().GetAwaiter().GetResult()
$bitmap = $decoder.GetSoftwareBitmapAsync().AsTask().GetAwaiter().GetResult()
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage('zh-CN') }
if ($null -eq $engine) { Write-Output 'NO_OCR_ENGINE'; exit }
$result = $engine.RecognizeAsync($bitmap).AsTask().GetAwaiter().GetResult()
Write-Output $result.Text
