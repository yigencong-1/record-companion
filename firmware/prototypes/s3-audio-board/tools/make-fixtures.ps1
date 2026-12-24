param(
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [ValidateRange(1, 1800)][int]$Seconds = 30
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source
$target = [System.IO.Path]::GetFullPath($OutputDirectory)
$wav = Join-Path $target 'test.wav'
$mp3 = Join-Path $target 'test.mp3'
if ((Test-Path -LiteralPath $wav) -or (Test-Path -LiteralPath $mp3)) {
    throw 'Fixture names already exist; choose a new output directory.'
}
New-Item -ItemType Directory -Path $target -Force | Out-Null
$source = "sine=frequency=440:sample_rate=48000:duration=$Seconds"
& $ffmpeg -hide_banner -loglevel error -f lavfi -i $source -af 'volume=0.25' -ac 1 -c:a pcm_s16le $wav
if ($LASTEXITCODE -ne 0) { throw 'WAV generation failed.' }
& $ffmpeg -hide_banner -loglevel error -i $wav -c:a libmp3lame -b:a 128k $mp3
if ($LASTEXITCODE -ne 0) { throw 'MP3 generation failed.' }
Write-Output "Generated 440Hz/$Seconds seconds, 48000Hz/mono PCM16 WAV and 128kbps MP3."
