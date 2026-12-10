@echo off

if /i not "%~1"=="monitor" (
    start "" conhost.exe cmd.exe /c ""%~f0" monitor"
    exit /b
)

title Ollama Monitor
mode con: cols=40 lines=25
color 07

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$esc = [string][char]27;" ^
    "$cyan = $esc + '[96m';" ^
    "$green = $esc + '[92m';" ^
    "$yellow = $esc + '[93m';" ^
    "$red = $esc + '[91m';" ^
    "$gray = $esc + '[90m';" ^
    "$white = $esc + '[97m';" ^
    "$reset = $esc + '[0m';" ^
    "$nl = [Environment]::NewLine;" ^
    "Clear-Host;" ^
    "try {" ^
    "    [Console]::CursorVisible = $false;" ^
    "    while ($true) {" ^
    "        $sb = New-Object System.Text.StringBuilder;" ^
    "        [void]$sb.AppendLine($cyan + '====================================');" ^
    "        [void]$sb.AppendLine('          OLLAMA MONITOR');" ^
    "        [void]$sb.AppendLine('====================================' + $reset);" ^
    "        [void]$sb.AppendLine($gray + '  ' + (Get-Date -Format 'HH:mm:ss') + ' | Refresh: 1s' + $reset);" ^
    "        [void]$sb.AppendLine();" ^
    "        try {" ^
    "            $r = Invoke-RestMethod 'http://localhost:11434/api/ps' -TimeoutSec 2;" ^
    "            [void]$sb.AppendLine($green + '  ONLINE' + $reset);" ^
    "            foreach ($m in $r.models) {" ^
    "                $size = [math]::Round($m.size / 1GB, 2);" ^
    "                $vram = [math]::Round($m.size_vram / 1GB, 2);" ^
    "                $ram = [math]::Round(($m.size - $m.size_vram) / 1GB, 2);" ^
    "                $gpu = if ($m.size -gt 0) { [math]::Round(100 * $m.size_vram / $m.size) } else { 0 };" ^
    "                $filled = [int][math]::Floor($gpu / 5);" ^
    "                $filled = [math]::Max(0, [math]::Min(20, $filled));" ^
    "                $bar = ([string][char]9608 * $filled) + ([string][char]9617 * (20 - $filled));" ^
    "                $left = ([datetimeoffset]$m.expires_at) - [datetimeoffset]::Now;" ^
    "                $expires = if ($left.TotalSeconds -le 0) { 'Expired' } elseif ($left.TotalDays -gt 365) { 'Unlimited' } else { '{0:00}m {1:00}s' -f [math]::Floor($left.TotalMinutes), $left.Seconds };" ^
    "                [void]$sb.AppendLine($gray + '------------------------------------' + $reset);" ^
    "                [void]$sb.AppendLine($white + '  ' + $m.name + $reset);" ^
    "                [void]$sb.AppendLine();" ^
    "                [void]$sb.AppendLine('  Model size : ' + $size + ' GB');" ^
    "                [void]$sb.AppendLine($cyan + '  GPU memory : ' + $vram + ' GB' + $reset);" ^
    "                [void]$sb.AppendLine('  CPU memory : ' + $ram + ' GB');" ^
    "                [void]$sb.AppendLine();" ^
    "                [void]$sb.AppendLine($green + '  GPU offload: ' + $gpu + [char]37 + $reset);" ^
    "                [void]$sb.AppendLine($cyan + '  ' + $bar + $reset);" ^
    "                [void]$sb.AppendLine();" ^
    "                [void]$sb.AppendLine('  Context    : ' + $m.context_length);" ^
    "                [void]$sb.AppendLine($yellow + '  Expires in : ' + $expires + $reset);" ^
    "            };" ^
    "            if (!$r.models) {" ^
    "                [void]$sb.AppendLine($yellow + '  No loaded models' + $reset);" ^
    "            };" ^
    "            [void]$sb.AppendLine($gray + '------------------------------------' + $reset);" ^
    "            [void]$sb.AppendLine($cyan + '  Loaded models: ' + @($r.models).Count + $reset);" ^
    "        } catch {" ^
    "            [void]$sb.AppendLine($red + '  OLLAMA OFFLINE' + $reset);" ^
    "        };" ^
    "        [void]$sb.AppendLine($gray + '  Ctrl+C to exit' + $reset);" ^
    "        $frame = $sb.ToString().Replace($nl, ($esc + '[K' + $nl));" ^
    "        [Console]::Write($esc + '[H' + $frame + $esc + '[J');" ^
    "        Start-Sleep -Milliseconds 1000;" ^
    "    };" ^
    "} finally {" ^
    "    [Console]::CursorVisible = $true;" ^
    "    [Console]::Write($reset);" ^
    "}"