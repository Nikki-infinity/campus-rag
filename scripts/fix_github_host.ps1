# Find a reachable GitHub IP and pin it in the hosts file.
# Run in an ADMIN PowerShell window, from the campus-rag folder:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fix_github_host.ps1
# Pure ASCII on purpose: Windows PowerShell 5.1 misreads non-ASCII .ps1 files
# unless they carry a UTF-8 BOM, so English-only avoids that trap entirely.

$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"
$candidates = @(
    "140.82.113.3", "140.82.112.3", "140.82.114.3",
    "20.205.243.166", "20.27.177.113", "20.200.245.247",
    "20.233.83.145", "20.26.156.215", "4.237.22.38",
    "20.248.137.48", "20.247.166.64"
)

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "Not running as Administrator. Open: 'Administrator: Windows PowerShell'." -ForegroundColor Red
    exit 1
}

$best = $null
foreach ($ip in $candidates) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $task = $client.BeginConnect($ip, 443, $null, $null)
        if ($task.AsyncWaitHandle.WaitOne(2000, $false)) {
            $best = $ip
            Write-Host "OK    $ip" -ForegroundColor Green
            break
        }
    } catch { } finally { $client.Close() }
    Write-Host "FAIL  $ip" -ForegroundColor DarkGray
}

if (-not $best) {
    Write-Host ""
    Write-Host "No reachable IP. Switch network (phone hotspot) and try again." -ForegroundColor Yellow
    exit 2
}

$lines = Get-Content $hosts | Where-Object { $_ -notmatch 'github\.com' }
$lines += "$best github.com"
Set-Content -Path $hosts -Value $lines -Encoding ASCII
ipconfig /flushdns | Out-Null

Write-Host ""
Write-Host "hosts updated: $best github.com" -ForegroundColor Green
Write-Host "DNS flushed. Now run: git push" -ForegroundColor Green
