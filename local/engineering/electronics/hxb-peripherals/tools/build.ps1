param([ValidateSet('uart', 'usb')][string]$Profile = 'uart')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$projectRoot = Split-Path -Parent $PSScriptRoot
$toolchain = [pscustomobject]@{ idf_root = $env:IDF_PATH; idf_python = $env:IDF_PYTHON; idf_tools_root = $env:IDF_TOOLS_PATH }
$localSettings = Join-Path $projectRoot 'toolchain.local.json'
if (Test-Path -LiteralPath $localSettings) {
    $localToolchain = Get-Content -LiteralPath $localSettings -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($property in @('idf_root', 'idf_python', 'idf_tools_root')) {
        if (-not [string]::IsNullOrWhiteSpace($localToolchain.$property)) { $toolchain.$property = $localToolchain.$property }
    }
}
foreach ($required in @($toolchain.idf_root, $toolchain.idf_python, $toolchain.idf_tools_root)) {
    if (-not (Test-Path -LiteralPath $required)) { throw "Missing local toolchain: $required" }
}
$env:IDF_PATH = $toolchain.idf_root
$env:IDF_TOOLS_PATH = $toolchain.idf_tools_root
$env:IDF_PYTHON_ENV_PATH = Split-Path -Parent (Split-Path -Parent $toolchain.idf_python)
$toolBins = @(
    (Join-Path $env:IDF_TOOLS_PATH 'tools/cmake/3.30.2/bin'),
    (Join-Path $env:IDF_TOOLS_PATH 'tools/ninja/1.12.1'),
    (Join-Path $env:IDF_TOOLS_PATH 'tools/xtensa-esp-elf/esp-14.2.0_20251107/xtensa-esp-elf/bin'),
    (Split-Path -Parent $toolchain.idf_python)
)
foreach ($directory in $toolBins) {
    if (-not (Test-Path -LiteralPath $directory)) { throw "Missing tool directory: $directory" }
}
$env:PATH = ($toolBins -join ';') + ';' + $env:PATH
$buildDir = Join-Path $projectRoot "build/$Profile"
$configDir = Join-Path $projectRoot '.config'
New-Item -ItemType Directory -Path $configDir -Force | Out-Null
$sdkconfig = Join-Path $configDir "sdkconfig.$Profile"
$defaults = 'sdkconfig.defaults;sdkconfig.' + $Profile + '.defaults'
Push-Location $projectRoot
try {
    & $toolchain.idf_python (Join-Path $env:IDF_PATH 'tools/idf.py') -B $buildDir `
        '-DIDF_TARGET=esp32s3' "-DSDKCONFIG=$sdkconfig" "-DSDKCONFIG_DEFAULTS=$defaults" build
    if ($LASTEXITCODE -ne 0) { throw "IDF build failed: $LASTEXITCODE" }
} finally { Pop-Location }
