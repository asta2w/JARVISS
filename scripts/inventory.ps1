# Read-only, no serial numbers, no network access. Run in Windows PowerShell.
$ErrorActionPreference = 'Stop'
$cpu = Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
$gpu = Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion
$ram = Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed
$os = Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,FreePhysicalMemory,TotalVisibleMemorySize
$disks = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" | Select-Object DeviceID,Size,FreeSpace
$engines = Get-Process -ErrorAction SilentlyContinue | Where-Object {$_.ProcessName -match 'llama|ollama'} | Select-Object ProcessName,Id,WorkingSet64
[ordered]@{timestamp=(Get-Date -Format o);cpu=@($cpu);gpu=@($gpu);ram=@($ram);os=$os;disks=@($disks);model_processes=@($engines)} | ConvertTo-Json -Depth 6
