# stop_smitai.ps1 — закрывает процессы, поднятые run_smitai_dev.ps1
$ErrorActionPreference = "SilentlyContinue"
$RuntimeDir = ".\runtime"
$files = @("backend.pid","frontend.pid")

foreach ($f in $files) {
  $p = Join-Path $RuntimeDir $f
  if (Test-Path $p) {
    $pid = Get-Content $p | Select-Object -First 1
    if ($pid -match '^\d+$') {
      try {
        $proc = Get-Process -Id $pid -ErrorAction Stop
        Write-Host "Останавливаю PID $pid ($($proc.ProcessName))..."
        Stop-Process -Id $pid -Force
      } catch {}
    }
    Remove-Item $p -Force
  }
}
Write-Host "Готово. Фоновые jobs можно снять: Get-Job | Remove-Job -Force"
