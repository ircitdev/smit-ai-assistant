<#
Освобождает занятый порт: показывает процессы и (по желанию) завершает их.
Примеры:
  .\free-port.ps1 8818
  .\free-port.ps1 8818 -Kill
  .\free-port.ps1 8818 -Kill -Force -NoPrompt
#>

[CmdletBinding()]
param(
  [Parameter(Position=0)]
  [int]$Port,
  [switch]$UDP,
  [switch]$Kill,
  [switch]$Force,
  [switch]$NoPrompt
)

$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

function Test-Admin {
  try {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  } catch { return $false }
}

function Get-PidsFromNetTCP {
  param([int]$Port)
  $list = @()
  try {
    $conns = Get-NetTCPConnection -LocalPort $Port -ErrorAction Stop
    foreach ($c in $conns) { if ($c.OwningProcess) { $list += [int]$c.OwningProcess } }
  } catch {}
  ($list | Select-Object -Unique)
}

function Get-PidsFromNetUDP {
  param([int]$Port)
  $list = @()
  try {
    $eps = Get-NetUDPEndpoint -LocalPort $Port -ErrorAction Stop
    foreach ($e in $eps) { if ($e.OwningProcess) { $list += [int]$e.OwningProcess } }
  } catch {}
  ($list | Select-Object -Unique)
}

function Get-PidsFromNetstat {
  param([int]$Port, [string]$Proto)
  $lines = & netstat -ano -n -p $Proto 2>$null
  if (-not $lines) { return @() }
  $result = @()
  foreach ($line in $lines) {
    if ($Proto -ieq 'tcp') {
      if ($line -match "^\s*TCP\s+\S+:$Port\s+") {
        $tokens = $line.Trim() -split '\s+'
        if ($tokens.Length -ge 4 -and $tokens[-1] -match '^\d+$') {
          $proc = [int]$tokens[-1]
          $result += $proc
        }
      }
    } else {
      if ($line -match "^\s*UDP\s+\S+:$Port\s+") {
        $tokens = $line.Trim() -split '\s+'
        if ($tokens.Length -ge 2 -and $tokens[-1] -match '^\d+$') {
          $proc = [int]$tokens[-1]
          $result += $proc
        }
      }
    }
  }
  ($result | Select-Object -Unique)
}

function Get-PortPids {
  param([int]$Port, [switch]$UDP)
  $pids = @()
  if ($UDP) {
    $pids += Get-PidsFromNetUDP -Port $Port
    $pids += Get-PidsFromNetstat -Port $Port -Proto 'udp'
  } else {
    $pids += Get-PidsFromNetTCP -Port $Port
    $pids += Get-PidsFromNetstat -Port $Port -Proto 'tcp'
  }
  ($pids | Select-Object -Unique)
}

function Get-ProcInfo {
  param([int[]]$ProcIds)
  $list = @()
  foreach ($procId in ($ProcIds | Select-Object -Unique)) {
    $p = Get-Process -Id $procId -ErrorAction SilentlyContinue
    $c = Get-CimInstance Win32_Process -Filter "ProcessId=$procId" -ErrorAction SilentlyContinue
    $owner = $null
    if ($c) {
      try {
        $o = Invoke-CimMethod -InputObject $c -MethodName GetOwner -ErrorAction SilentlyContinue
        if ($o) { $owner = ("{0}\{1}" -f $o.Domain,$o.User).Trim('\') }
      } catch {}
    }
    $list += [PSCustomObject]@{
      PID   = $procId
      Name  = if ($p) { $p.ProcessName } else { $null }
      User  = $owner
      Path  = if ($c) { $c.ExecutablePath } else { $null }
      Start = if ($p) { $p.StartTime } else { $null }
    }
  }
  $list | Sort-Object PID
}

function Kill-ProcIds {
  param([int[]]$ProcIds, [switch]$Force)
  foreach ($procId in ($ProcIds | Select-Object -Unique)) {
    try {
      if ($Force) {
        & taskkill /PID $procId /T /F | Out-Null
      } else {
        Stop-Process -Id $procId -ErrorAction Stop
      }
      Write-Host ("✓ Убит PID {0}" -f $procId) -ForegroundColor Green
    } catch {
      Write-Warning ("Не удалось завершить PID {0} обычным способом: {1}" -f $procId, $_.Exception.Message)
      try {
        & taskkill /PID $procId /T /F | Out-Null
        Write-Host ("✓ Убит PID {0} через taskkill /F" -f $procId) -ForegroundColor Green
      } catch {
        Write-Error ("✗ Не удалось завершить PID {0}. Запустите PowerShell от Администратора." -f $procId)
      }
    }
  }
}

function Verify-Free {
  param([int]$Port, [switch]$UDP)
  Start-Sleep -Seconds 1
  $pids = Get-PortPids -Port $Port -UDP:$UDP
  return ($pids.Count -eq 0)
}

# -------- MAIN --------
if (-not $Port) {
  $Port = [int](Read-Host "Введите номер порта")
}

$protoLabel = if ($UDP) { 'UDP' } else { 'TCP' }
Write-Host ("Поиск {0} на порту {1}..." -f $protoLabel, $Port)

$procIds = Get-PortPids -Port $Port -UDP:$UDP
if (-not $procIds -or $procIds.Count -eq 0) {
  Write-Host ("Порт {0} свободен. Нечего убивать 🚀" -f $Port)
  exit 0
}

$info = Get-ProcInfo -ProcIds $procIds
Write-Host ("Найдены процессы, использующие порт {0}:" -f $Port)
$info | Format-Table PID, Name, User, Path -AutoSize

if (-not $Kill) {
  Write-Host ""
  Write-Host "Для завершения добавьте флаг -Kill (и при необходимости -Force)."
  Write-Host ("  .\free-port.ps1 {0} -Kill" -f $Port)
  Write-Host ("  .\free-port.ps1 {0} -Kill -Force -NoPrompt" -f $Port)
  Write-Host "  .\free-port.ps1 5353 -UDP"
  exit 0
}

if (-not (Test-Admin)) {
  Write-Warning "Вы не в сеансе Администратора. Завершение системных/чужих процессов может не получиться."
}

$go = $true
if (-not $NoPrompt) {
  $answer = Read-Host ("Завершить процессы на порту {0}? (Y/N)" -f $Port)
  if ($answer -notmatch '^[Yy]$') { $go = $false }
}
if (-not $go) { Write-Host "Отмена. Ничего не делаю."; exit 0 }

Kill-ProcIds -ProcIds $procIds -Force:$Force

if (Verify-Free -Port $Port -UDP:$UDP) {
  Write-Host ("✅ Порт {0} свободен." -f $Port) -ForegroundColor Green
  exit 0
} else {
  Write-Error ("❌ Порт {0} всё ещё занят. Попробуйте -Force и/или запустите PowerShell от Админа." -f $Port)
  exit 1
}
