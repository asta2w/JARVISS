# Worker UI Automation. Entrada de dados via stdin. Sem scripts vindos do modelo.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$inputData = [Console]::ReadLine() | ConvertFrom-Json
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$window = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr][long]$inputData.hwnd)
if ($window.Current.ProcessId -ne $inputData.pid -or $window.Current.Name -cne $inputData.title) {throw 'window changed'}
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$queue = [Collections.Generic.Queue[object]]::new()
$queue.Enqueue($window)
$items = @()
$seen = 0
while ($queue.Count -gt 0 -and $seen -lt 220 -and $items.Count -lt 45) {
    $node = $queue.Dequeue()
    $seen++
    $info = $node.Current
    if ($info.IsOffscreen -or $info.IsPassword) {continue}
    $kind = $info.ControlType.ProgrammaticName.Split('.')[-1]
    $label = [string]$info.Name
    $action = ''
    $state = ''
    $pattern = $null
    if ($info.IsEnabled -and $kind -in 'CheckBox','Button' -and $node.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern,[ref]$pattern)) {
        $action = 'toggle'
        $state = [string]$pattern.Current.ToggleState
    } elseif ($info.IsEnabled -and $kind -eq 'TabItem' -and $node.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern,[ref]$pattern)) {
        $action = 'select'
        $state = [string]$pattern.Current.IsSelected
    } elseif ($info.IsEnabled -and $node.TryGetCurrentPattern([System.Windows.Automation.ScrollPattern]::Pattern,[ref]$pattern) -and $pattern.Current.VerticallyScrollable) {
        $action = 'scroll'
        $state = [string]$pattern.Current.VerticalScrollPercent
    }
    if ($kind -notin 'Edit','Document' -and ($label -or $action) -and $label.Length -le 140) {
        $id = [string]($items.Count+1)
        $runtime = $node.GetRuntimeId() -join ','
        $row = [ordered]@{id=$id;type=$kind;name=$label;state=$state;action=$action;runtime=$runtime}
        if ($inputData.target -and $inputData.target.id -eq $id) {
            foreach ($key in 'type','name','state','action','runtime') {
                if ($row[$key] -cne $inputData.target.$key) {throw 'stale control'}
            }
            if ($action -eq 'toggle' -and $inputData.desired -cin 'On','Off' -and $state -cin 'On','Off') {
                if ($state -cne $inputData.desired) {$pattern.Toggle()}
                Start-Sleep -Milliseconds 120
                $after = [string]$pattern.Current.ToggleState
            } elseif ($action -eq 'select' -and $inputData.desired -ceq 'True') {
                if ($state -cne 'True') {$pattern.Select()}
                Start-Sleep -Milliseconds 120
                $after = [string]$pattern.Current.IsSelected
            } elseif ($action -eq 'scroll' -and $inputData.desired -cin 'up','down') {
                $move = if ($inputData.desired -ceq 'down') {'LargeIncrement'} else {'LargeDecrement'}
                $pattern.Scroll('NoAmount',$move)
                Start-Sleep -Milliseconds 160
                $after = [string]$pattern.Current.VerticalScrollPercent
                if (($inputData.desired -eq 'up' -and [double]$after -ge [double]$state) -or
                    ($inputData.desired -eq 'down' -and [double]$after -le [double]$state)) {throw 'scroll unconfirmed'}
            } else {throw 'unsupported'}
            if ($action -ne 'scroll' -and $after -cne $inputData.desired) {throw 'not confirmed'}
            if ($window.Current.ProcessId -ne $inputData.pid -or $node.Current.Name -cne $label) {throw 'changed'}
            @{name=$label;before=$state;after=$after;verified=$true} | ConvertTo-Json -Compress
            return
        }
        $items += $row
    }
    $child = $walker.GetFirstChild($node)
    while ($null -ne $child -and ($seen+$queue.Count) -lt 220) {
        $queue.Enqueue($child)
        $child = $walker.GetNextSibling($child)
    }
}
if ($inputData.target) {throw 'control unavailable'}
@{controls=$items;limited=($queue.Count -gt 0 -or $seen -ge 220)} | ConvertTo-Json -Depth 5 -Compress
