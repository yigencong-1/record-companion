param(
    [string]$IdfPath = $env:IDF_PATH,
    [string]$ToolsPath = $env:IDF_TOOLS_PATH,
    [string]$PythonEnvironment = $env:IDF_PYTHON_ENV_PATH
)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ProgressPreference = 'SilentlyContinue'
foreach ($entry in @(@('IDF_PATH', $IdfPath), @('IDF_TOOLS_PATH', $ToolsPath), @('IDF_PYTHON_ENV_PATH', $PythonEnvironment))) {
    if ([string]::IsNullOrWhiteSpace($entry[1])) { throw "Set $($entry[0]) to the local ESP-IDF installation before building." }
}
$project = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$prototype = Join-Path $project 'firmware/prototypes/s3-audio-board'
$env:IDF_TOOLS_PATH = $ToolsPath
$env:IDF_PYTHON_ENV_PATH = $PythonEnvironment
$env:PYTHONUTF8 = '1'
$env:PATH = (Join-Path $PythonEnvironment 'Scripts') + ';' + $env:PATH
. (Join-Path $IdfPath 'export.ps1')
if ($LASTEXITCODE -ne 0) { throw 'IDF environment activation failed.' }
Push-Location -LiteralPath $prototype
try {
    & python (Join-Path $IdfPath 'tools/idf.py') -B build/diagnostics-v2 -DIDF_TARGET=esp32s3 build size
    if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
} finally { Pop-Location }
