# Convert source recordings eval/audio/src/<case id>.<any> into browser recording formats:
#   eval/audio/<case id>.webm  (audio/webm, Opus, mono, 48 kHz)  - Chrome MediaRecorder
#   eval/audio/<case id>.mp4   (audio/mp4, AAC, mono, 48 kHz)    - Safari MediaRecorder
# The source file name (without extension) must equal the id of a case in eval/cases/.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$srcDir = Join-Path $root "eval/audio/src"
$outDir = Join-Path $root "eval/audio"
$casesDir = Join-Path $root "eval/cases"
$maxFileBytes = 2MB
$maxTotalBytes = 20MB

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Error "ffmpeg is not in PATH"
}
if (-not (Test-Path $srcDir)) {
    Write-Error "no source directory: $srcDir"
}

function Invoke-Ffmpeg {
    param([string[]]$Arguments)
    & ffmpeg -nostdin -hide_banner -loglevel error -y @Arguments
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ffmpeg failed (exit $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

$status = 0
$converted = 0
foreach ($src in Get-ChildItem -File $srcDir) {
    $id = $src.BaseName
    if (-not (Test-Path (Join-Path $casesDir "$id.json"))) {
        Write-Host "skip $($src.Name): no case eval/cases/$id.json" -ForegroundColor Yellow
        $status = 1
        continue
    }
    $webm = Join-Path $outDir "$id.webm"
    $mp4 = Join-Path $outDir "$id.mp4"
    Invoke-Ffmpeg @("-i", $src.FullName, "-map_metadata", "-1", "-ac", "1", "-ar", "48000",
        "-c:a", "libopus", "-b:a", "32k", "-f", "webm", $webm)
    Invoke-Ffmpeg @("-i", $src.FullName, "-map_metadata", "-1", "-ac", "1", "-ar", "48000",
        "-c:a", "aac", "-b:a", "48k", "-movflags", "+faststart", "-f", "mp4", $mp4)
    foreach ($out in @($webm, $mp4)) {
        $size = (Get-Item $out).Length
        if ($size -gt $maxFileBytes) {
            Write-Host "warning: $(Split-Path $out -Leaf) is $size bytes (> 2 MB, see ADR 0006)" -ForegroundColor Yellow
        }
    }
    Write-Host "converted $id"
    $converted++
}

$total = (Get-ChildItem -File $outDir |
    Where-Object { $_.Extension -in @(".webm", ".mp4") } |
    Measure-Object -Property Length -Sum).Sum
if ($total -gt $maxTotalBytes) {
    Write-Host "warning: eval/audio is $total bytes (> 20 MB): reconsider Git LFS (ADR 0006)" -ForegroundColor Yellow
}
Write-Host "$converted file(s) converted"
exit $status
