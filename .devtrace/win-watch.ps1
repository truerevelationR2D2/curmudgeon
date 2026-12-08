# devtrace for Windows CI runners (development only; lives on the ci/wsl-probe branch, never on main).
# Started in the background before the WSL install. Every $Every seconds it appends one JSON line to $Out\watch.jsonl:
# the WSL-related processes (name, id, parent, CPU seconds, memory, start time, command line), the WSL and Hyper-V
# services, free disk on C:, and the last Hyper-V compute / LxssManager events. While the install runs (between the
# marker files install.started and install.done in $Out), if it passes $KillAfter seconds, it writes a "watchdog" line
# with the full process list, then stops the setup-wsl action's node process and any wsl.exe it started, so the step
# fails instead of hanging until the job is cancelled, and the steps that save the logs still run.
param([string]$Out = "probe-logs", [int]$Every = 10, [int]$KillAfter = 600)
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path $Out "watch.jsonl"
$names = 'wsl|wslhost|wslservice|wslrelay|vmmem|vmwp|vmcompute|ubuntu|node|msiexec|dism|tiworker|trustedinstaller|appinstaller|bash|tar|curl'
function Line($obj) { ($obj | ConvertTo-Json -Compress -Depth 5) | Add-Content -Path $log -Encoding utf8 }
function Procs {
  Get-CimInstance Win32_Process | Where-Object { $_.Name -match $names } | ForEach-Object {
    $p = Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
    [ordered]@{ name = $_.Name; id = $_.ProcessId; parent = $_.ParentProcessId; cpu = if ($p) { [math]::Round($p.CPU, 1) } else { $null };
      mb = [math]::Round($_.WorkingSetSize / 1MB); start = if ($p) { $p.StartTime.ToString("o") } else { $null };
      cmd = if ($_.CommandLine) { $_.CommandLine.Substring(0, [math]::Min(300, $_.CommandLine.Length)) } else { "" } }
  }
}
$killed = $false
while ($true) {
  $now = Get-Date
  $svc = Get-Service -Name LxssManager, WSLService, vmcompute, hns -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Name)=$($_.Status)" }
  $disk = [math]::Round((Get-PSDrive C).Free / 1GB, 1)
  $events = @(Get-WinEvent -LogName 'Microsoft-Windows-Hyper-V-Compute-Operational' -MaxEvents 3 -ErrorAction SilentlyContinue | ForEach-Object { "$($_.TimeCreated.ToString('o')) $($_.Id) $($_.LevelDisplayName): $($_.Message.Substring(0, [math]::Min(160, $_.Message.Length)))" })
  Line ([ordered]@{ ev = "sample"; t = $now.ToString("o"); disk_free_gb = $disk; services = $svc; procs = @(Procs); hyperv = $events })
  $started = Join-Path $Out "install.started"; $done = Join-Path $Out "install.done"
  if ((Test-Path $started) -and -not (Test-Path $done) -and -not $killed) {
    $age = ($now - (Get-Item $started).LastWriteTime).TotalSeconds
    if ($age -gt $KillAfter) {
      $all = Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId) <- $($_.ParentProcessId) $($_.Name) $($_.CommandLine)" }
      Line ([ordered]@{ ev = "watchdog"; t = $now.ToString("o"); install_seconds = [math]::Round($age); all_processes = $all })
      Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'node.exe' -and $_.CommandLine -match 'setup-wsl') -or $_.Name -match '^wsl(host|relay)?\.exe$' } |
        ForEach-Object { Line ([ordered]@{ ev = "kill"; t = (Get-Date).ToString("o"); id = $_.ProcessId; name = $_.Name; cmd = $_.CommandLine }); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
      $killed = $true
    }
  }
  Start-Sleep -Seconds $Every
}
