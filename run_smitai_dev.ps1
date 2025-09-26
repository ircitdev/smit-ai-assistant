<#
  run_smitai_dev.ps1 — стабильный ланчер (Windows PowerShell 5.1 совместим)
  • авто-создание venv (py 3.11 → py → python)
  • безопасная активация venv
  • deps: requirements.txt или минимальный набор
  • backend + frontend (node http-server | python -m http.server)
  • логи в .\logs\ (ротация по числу файлов)
  • авто-рестарт с backoff (до 60s)
  • PID в .\runtime\
#>

param(
  [int]$BackendPort = 8803,
  [int]$FrontendPort = 3000,
  [string]$PythonVersion = "3.11",
  [switch]$NoRestart,
  [switch]$NoHold
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

# --- Конфиг ---
$VenvPath   = ".\.venv"
$LogsDir    = ".\logs"
$RuntimeDir = ".\runtime"
$FrontDir   = ".\chat"
$FrontDoc   = "smitai_chat_working.html"

function Ensure-Dir($p){ if(-not(Test-Path $p)){ New-Item -ItemType Directory -Path $p | Out-Null } }
function TStamp { (Get-Date).ToString("yyyy-MM-dd HH:mm:ss") }
function Info($m){ Write-Host "[INFO  $(TStamp)] $m" }
function Warn($m){ Write-Warning $m }
function Err ($m){ Write-Host "[ERROR $(TStamp)] $m" -ForegroundColor Red }
function Rotate-Logs{ param([string]$pattern,[int]$keep=5)
  if(-not(Test-Path $LogsDir)){return}
  Get-ChildItem -Path $LogsDir -Filter $pattern -EA SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -Skip $keep |
    Remove-Item -Force -EA SilentlyContinue
}

# --- VENV ---
function Create-Venv {
  Info "Создаю venv..."
  try { & py -$PythonVersion -m venv $VenvPath; return } catch {}
  try { & py -m venv $VenvPath; return } catch {}
  try { & python -m venv $VenvPath; return } catch {}
  throw ("Не удалось создать venv. Установите Python {0} или поправьте PATH." -f $PythonVersion)
}
function Ensure-Venv {
  if(-not(Test-Path (Join-Path $VenvPath "Scripts\python.exe"))){ Create-Venv }
  $activate = Join-Path $VenvPath "Scripts\Activate.ps1"
  if(-not(Test-Path $activate)){ throw "Не найден $activate. Удалите .venv и перезапустите." }
  . $activate
  Info "Обновляю pip/wheel"
  python -m pip install --upgrade pip wheel *> $null
}

# --- зависимости ---
function Ensure-Deps {
  Ensure-Dir $LogsDir
  $pipLog = Join-Path $LogsDir ("pip_{0}.log" -f (Get-Date -f 'yyyyMMdd_HHmmss'))
  if(Test-Path ".\requirements.txt"){
    Info "Ставлю зависимости из requirements.txt → $pipLog"
    pip install -r .\requirements.txt | Tee-Object -FilePath $pipLog
  } else {
    Info "Минимальный набор пакетов → $pipLog"
    @('fastapi','uvicorn[standard]','python-dotenv','httpx','tabulate','pydantic>=2') |
      ForEach-Object { pip install $_ | Tee-Object -FilePath $pipLog }
    try { pip install parlant | Tee-Object -FilePath $pipLog } catch { try { pip install parlant-sdk | Tee-Object -FilePath $pipLog } catch {} }
  }
  Rotate-Logs -pattern "pip_*.log"
}

# --- запуск с логами ---
function Start-LoggedProcess {
  param([string[]]$Cmd,[string]$LogPath,[string]$PidFile)
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName  = "cmd.exe"
  $psi.Arguments = "/c " + (($Cmd | ForEach-Object { $_ -replace '"','\"' }) -join ' ')
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError  = $true
  $psi.UseShellExecute        = $false
  $psi.CreateNoWindow         = $true
  $p = New-Object System.Diagnostics.Process
  $p.StartInfo = $psi
  $null = $p.Start()
  $out=$p.StandardOutput; $err=$p.StandardError
  Start-Job -ScriptBlock { param($r,$f) while(($l=$r.ReadLine()) -ne $null){ Add-Content -Path $f -Value $l } } -ArgumentList $out,$LogPath | Out-Null
  Start-Job -ScriptBlock { param($r,$f) while(($l=$r.ReadLine()) -ne $null){ Add-Content -Path $f -Value $l } } -ArgumentList $err,$LogPath | Out-Null
  Ensure-Dir $RuntimeDir
  Set-Content -Path $PidFile -Value $p.Id
  return $p
}

function Start-Backend {
  $ts  = Get-Date -f 'yyyyMMdd_HHmmss'
  $log = Join-Path $LogsDir "backend_$ts.log"
  Rotate-Logs -pattern "backend_*.log"

  # создаём пустой лог заранее, чтобы он точно был
  New-Item -ItemType File -Path $log -Force | Out-Null

  $cmd = $null
  if (Test-Path ".\simple_smitai_backend.py") {
    # -u = unbuffered stdout/stderr, чтобы строки сразу попадали в лог
    $cmd = @("python","-u","simple_smitai_backend.py")
  } elseif (Test-Path ".\smitai_api_server.py") {
    # подробные логи от uvicorn
    $cmd = @("uvicorn","smitai_api_server:app",
             "--host","127.0.0.1","--port","$BackendPort",
             "--reload","--log-level","debug")
  } else {
    throw "Не найден backend (simple_smitai_backend.py или smitai_api_server.py)."
  }

  Info "Запускаю backend → $log"
  $p = Start-LoggedProcess -Cmd $cmd -LogPath $log -PidFile (Join-Path $RuntimeDir "backend.pid")
  return @{ Process = $p; Log = $log }
}

function Start-Frontend {
  if (-not (Test-Path (Join-Path $FrontDir $FrontDoc))) {
    Warn "Фронт $FrontDir\$FrontDoc не найден — пропускаю."
    return $null
  }

  $ts  = Get-Date -f 'yyyyMMdd_HHmmss'
  $log = Join-Path $LogsDir "frontend_$ts.log"
  Rotate-Logs -pattern "frontend_*.log"
  New-Item -ItemType File -Path $log -Force | Out-Null

  Push-Location $FrontDir
  $useNode = $false
  try { $null = Get-Command npx -ErrorAction Stop; $useNode = $true } catch {}

  $cmd = if ($useNode) { @("npx","http-server",".","-a","127.0.0.1","-p","$FrontendPort") }
         else           { @("python","-m","http.server","$FrontendPort","--bind","127.0.0.1") }

  Info "Запускаю frontend → $log"
  $p = Start-LoggedProcess -Cmd $cmd -LogPath $log -PidFile (Join-Path "..\$RuntimeDir" "frontend.pid")
  Pop-Location

  Start-Sleep -Seconds 2
  Start-Process ("http://127.0.0.1:{0}/{1}" -f $FrontendPort, $FrontDoc)
  return @{ Process = $p; Log = $log }
}

function Watch-And-Restart {
  param([System.Diagnostics.Process]$Process,[string]$Role,[int]$MaxBackoff=60)

  if($NoRestart){
    Info ("{0} мониторится без перезапуска (-NoRestart)." -f $Role)
    $Process.WaitForExit()
    return
  }

  $backoff=2
  while($true){
    $Process.WaitForExit()
    Warn ("{0} завершился с кодом {1}. Перезапуск через {2} с." -f $Role, $Process.ExitCode, $backoff)
    Start-Sleep -Seconds $backoff
    try{
      if($Role -eq "Backend"){ $r=Start-Backend } else { $r=Start-Frontend; if(-not $r){ return } }
      $Process=$r.Process
      Info ("{0} перезапущен. PID={1}" -f $Role, $Process.Id)
      $backoff=2
    } catch {
      Err ("Не удалось перезапустить {0}: {1}" -f $Role, $_.Exception.Message)
      $backoff=[Math]::Min($backoff*2,$MaxBackoff)
    }
  }
}

# --- MAIN ---
try{
  Ensure-Dir $LogsDir; Ensure-Dir $RuntimeDir
  Ensure-Venv
  Ensure-Deps

  # на всякий случай (для npx/http-server)
  $env:Path += ";C:\Program Files\nvm;C:\Program Files\nodejs"

  $b = Start-Backend
  $f = Start-Frontend

  Start-Job -ScriptBlock ${function:Watch-And-Restart} -ArgumentList $b.Process,"Backend" | Out-Null
  if($f){ Start-Job -ScriptBlock ${function:Watch-And-Restart} -ArgumentList $f.Process,"Frontend" | Out-Null }

  Info "Запущено. Логи:"; Write-Host "  $($b.Log)"; if($f){ Write-Host "  $($f.Log)" } else { Write-Host "  (frontend не запущен)" }

  if($NoHold){
    Info "Окно свободно. Остановить: .\stop_smitai.ps1"
    return
  } else {
    Info "Держу окно открытым. Нажмите Ctrl+C, чтобы освободить приглашение."
    Wait-Event
  }
}
catch{
  Err $_.Exception.Message
  exit 1
}
