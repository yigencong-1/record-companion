$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$devices = @(Get-CimInstance Win32_PnPEntity -Filter "PNPClass = 'Ports'" |
    Where-Object { $_.PNPDeviceID -like 'USB*' } |
    ForEach-Object {
        [pscustomobject]@{
            Name = $_.Name
            Status = $_.Status
            VidPid = ([regex]::Match($_.PNPDeviceID, 'VID_[0-9A-F]{4}&PID_[0-9A-F]{4}')).Value
        }
    })
[pscustomobject]@{
    observed_at = [DateTimeOffset]::Now.ToString('o')
    usb_serial_count = $devices.Count
    devices = $devices
} | ConvertTo-Json -Depth 4
