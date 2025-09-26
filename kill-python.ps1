# Получаем все процессы с именем python*
$pythonProcesses = Get-Process | Where-Object { $_.ProcessName -like "python*" }

if (-not $pythonProcesses) {
    Write-Host "✅ Python-процессов не найдено."
    exit
}

Write-Host "🔎 Найдены следующие Python-процессы:"
$pythonProcesses | Format-Table Id, ProcessName, StartTime -AutoSize

# Подтверждение
$answer = Read-Host "Хотите завершить все процессы Python? (Y/N)"
if ($answer -match '^[Yy]$') {
    $pythonProcesses | Stop-Process -Force
    Write-Host "🛑 Все Python-процессы завершены."
} else {
    Write-Host "❎ Операция отменена пользователем."
}
