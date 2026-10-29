$viewports = @(
  @{ name = "320-small-phone"; w = 320; h = 640 },
  @{ name = "375-standard-phone"; w = 375; h = 667 },
  @{ name = "390-modern-phone"; w = 390; h = 844 },
  @{ name = "430-large-phone"; w = 430; h = 932 },
  @{ name = "768-tablet"; w = 768; h = 1024 },
  @{ name = "1024-small-laptop"; w = 1024; h = 768 },
  @{ name = "1440-desktop"; w = 1440; h = 900 }
)

$chromePath = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$screenshotDir = "E:\Milind\Projects_and_Tasks\Leetcode_Solver\LeetForge\screenshots"

foreach ($vp in $viewports) {
  $outHome = Join-Path $screenshotDir ("home-" + $vp.name + ".png")
  Write-Host "Capturing home on $($vp.name) ($($vp.w)x$($vp.h))..."
  Start-Process -FilePath $chromePath -ArgumentList "--headless=new", "--screenshot=$outHome", "--window-size=$($vp.w),$($vp.h)", "http://127.0.0.1:4173/" -Wait

  $outProb = Join-Path $screenshotDir ("problem-" + $vp.name + ".png")
  Write-Host "Capturing problem-1 on $($vp.name) ($($vp.w)x$($vp.h))..."
  Start-Process -FilePath $chromePath -ArgumentList "--headless=new", "--screenshot=$outProb", "--window-size=$($vp.w),$($vp.h)", "http://127.0.0.1:4173/problems/1" -Wait
}

Write-Host "`nAll screenshots captured successfully:"
Get-ChildItem (Join-Path $screenshotDir "*.png") | Select-Object Name, Length | Format-Table -AutoSize
