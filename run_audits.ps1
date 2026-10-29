# Script to run Lighthouse audits 3 times each for Mobile and Desktop on LeetForge routes

$routes = @(
    @{ name = "home"; url = "http://127.0.0.1:4173/" },
    @{ name = "problem-1"; url = "http://127.0.0.1:4173/problems/1" }
)

$modes = @(
    @{ name = "desktop"; flags = "--preset=desktop" },
    @{ name = "mobile"; flags = "" }
)

$results = @()

foreach ($route in $routes) {
    foreach ($mode in $modes) {
        for ($i = 1; $i -le 3; $i++) {
            $reportName = "$($route.name)-$($mode.name)-run$i"
            $outPath = "./performance-reports/$reportName"
            Write-Host "Running Lighthouse: $($route.name) [$($mode.name)] run $i..."
            
            $cmd = "npx lighthouse $($route.url) $($mode.flags) --chrome-flags='--headless=new --no-sandbox' --output=json,html --output-path=$outPath --only-categories=performance"
            cmd.exe /c $cmd *>$null
            
            $jsonFile = "$outPath.report.json"
            if (Test-Path $jsonFile) {
                $data = Get-Content $jsonFile -Raw | ConvertFrom-Json
                $perf = $data.categories.performance.score * 100
                $fcp = $data.audits.'first-contentful-paint'.numericValue
                $lcp = $data.audits.'largest-contentful-paint'.numericValue
                $cls = $data.audits.'cumulative-layout-shift'.numericValue
                $tbt = $data.audits.'total-blocking-time'.numericValue
                $si = $data.audits.'speed-index'.numericValue
                $ttfb = $data.audits.'server-response-time'.numericValue
                
                $results += [PSCustomObject]@{
                    Route = $route.name
                    Mode = $mode.name
                    Run = $i
                    Score = [math]::Round($perf, 1)
                    FCP_ms = [math]::Round($fcp, 1)
                    LCP_ms = [math]::Round($lcp, 1)
                    CLS = [math]::Round($cls, 3)
                    TBT_ms = [math]::Round($tbt, 1)
                    SpeedIndex_ms = [math]::Round($si, 1)
                    TTFB_ms = if ($ttfb) { [math]::Round($ttfb, 1) } else { 0 }
                }
                Write-Host " -> Score: $perf, FCP: $($fcp)ms, LCP: $($lcp)ms, CLS: $cls, TBT: $($tbt)ms"
            } else {
                Write-Host " -> ERROR: Report not generated for $reportName"
            }
        }
    }
}

$results | Export-Clixml -Path "./performance-reports/all_results.xml"
$results | ConvertTo-Json | Set-Content -Path "./performance-reports/all_results.json"
Write-Host "`nAll 12 Lighthouse runs completed."
$results | Format-Table -AutoSize
