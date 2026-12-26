param(
  [Parameter(Mandatory=$true)][string]$Bench,
  [Parameter(Mandatory=$true)][string]$Model,
  [Parameter(Mandatory=$true)][string]$Output,
  [int]$Threads=6,
  [int]$Repeats=3,
  [ValidateSet('CPU','Vulkan')][string]$Backend='CPU'
)
$ErrorActionPreference='Stop'
if(Test-Path $Output){throw 'Output já existe; escolha outro nome.'}
$benchPath=(Resolve-Path $Bench).Path
$modelPath=(Resolve-Path $Model).Path
$g=if($Backend -eq 'CPU'){0}else{999}
$benchArgs=@('-m',$modelPath,'-p','128','-n','64','-r',"$Repeats",'-t',"$Threads",'-ngl',"$g",'-o','json','-v')
# Confirm actual backend/offload in stderr; label alone is not proof.
# CPU baseline must use a CPU-only build or verify no GPU work in logs.
$old=$ErrorActionPreference
$ErrorActionPreference='Continue'
& $benchPath @benchArgs 2> "$Output.stderr.txt" | Out-File -FilePath $Output -Encoding utf8
$code=$LASTEXITCODE
$ErrorActionPreference=$old
if($code -ne 0){throw "llama-bench falhou: $code"}
Get-Content $Output -Raw | ConvertFrom-Json | Out-Null
@{backend_requested=$Backend;threads=$Threads;repeats=$Repeats;model=$modelPath;bench=$benchPath;sha256_executable=(Get-FileHash $benchPath).Hash;sha256_model=(Get-FileHash $modelPath).Hash;args=$benchArgs;timestamp=(Get-Date -Format o)} | ConvertTo-Json -Depth 4 | Out-File "$Output.meta.json" -Encoding utf8
