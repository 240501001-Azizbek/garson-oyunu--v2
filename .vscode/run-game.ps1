$ErrorActionPreference = 'Stop'

$playerPath = Join-Path $env:USERPROFILE 'Desktop\UPBGE-0.50\upbge-0.50-windows-x64\blenderplayer.exe'
if (-not (Test-Path -LiteralPath $playerPath -PathType Leaf)) {
    throw "UPBGE player not found: $playerPath"
}

$projectPath = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$mainLoopPath = Join-Path $projectPath 'oyun_mainloop.py'
$blendPath = Join-Path $projectPath 'oyun.blend'
if (-not (Test-Path -LiteralPath $mainLoopPath -PathType Leaf)) {
    throw "Game loop script not found: $mainLoopPath"
}
if (-not (Test-Path -LiteralPath $blendPath -PathType Leaf)) {
    throw "Game scene not found: $blendPath"
}

$env:OYUN_DIREKT_BASLAT = '1'
& $playerPath -c -w 1280 720 -p $mainLoopPath $blendPath
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
