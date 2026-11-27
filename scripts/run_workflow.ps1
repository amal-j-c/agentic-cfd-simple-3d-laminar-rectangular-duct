[CmdletBinding()]
param(
    [switch]$ValidateOnly,
    [string]$RunName = ('replay-' + (Get-Date -Format 'yyyyMMdd-HHmmss')),
    [string]$FreeCAD = 'freecadcmd.exe',
    [string]$Python = 'python.exe',
    [string]$PvPython = 'pvpython.exe',
    [string]$RunRoot
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$mountRoot = 'D:\OpenFOAM'
$container = 'openfoam14'
if ($RunName -notmatch '^replay-[A-Za-z0-9_-]+$') { throw 'RunName must start with replay- and contain only letters, numbers, hyphens or underscores.' }

$inputs = @('0/U','0/p','constant/physicalProperties','constant/momentumTransport',
            'system/controlDict','system/fvSchemes','system/fvSolution','physics_report.json',
            'scripts/create_geometry.py','scripts/generate_mesh.py','scripts/analytical_solution.py',
            'scripts/postprocess.py')
foreach ($path in $inputs) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $path) -PathType Leaf)) {
        throw "Missing workflow input $path"
    }
}
function Resolve-CfdExecutable([string]$Name) {
    (Get-Command -Name $Name -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
}
$FreeCAD = Resolve-CfdExecutable $FreeCAD
$Python = Resolve-CfdExecutable $Python
$PvPython = Resolve-CfdExecutable $PvPython
$docker = Resolve-CfdExecutable 'docker.exe'
& $Python -B -c 'import gmsh; print(gmsh.__version__)'
if ($LASTEXITCODE -ne 0) { throw 'Gmsh Python import failed' }
& $PvPython -B -c 'import matplotlib, numpy; from paraview.simple import OpenFOAMReader'
if ($LASTEXITCODE -ne 0) { throw 'ParaView post-processing imports failed' }

if ($ValidateOnly) {
    'Host paths, workflow inputs, Gmsh import and ParaView imports verified. Docker and case-writing stages skipped.'
    return
}

$inspect = & $docker inspect $container
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect openfoam14. Use a shell with approved Docker engine access.' }
$instance = ($inspect -join "`n" | ConvertFrom-Json) | Select-Object -First 1
if (-not $instance.State.Running) { throw 'The existing openfoam14 container must be running' }
$bind = @($instance.Mounts | Where-Object {
    $_.Type -eq 'bind' -and $_.Destination -ceq '/work' -and $_.RW
})
if ($bind.Count -ne 1) { throw 'The expected read/write bind mount at /work is unavailable' }
if (-not $RunRoot) { $RunRoot = $root }
$runParent = (Resolve-Path -LiteralPath $RunRoot -ErrorAction Stop).Path
$mountRoot = (Resolve-Path -LiteralPath $bind[0].Source -ErrorAction Stop).Path
$mountPrefix = $mountRoot.TrimEnd('\') + '\'
$runPrefix = $runParent.TrimEnd('\') + '\'
if (-not $runPrefix.StartsWith($mountPrefix,[StringComparison]::OrdinalIgnoreCase)) {
    throw 'RunRoot must be the Windows bind source for /work or one of its children.'
}
$case = Join-Path $runParent $RunName
if (Test-Path -LiteralPath $case) { throw "Replay directory already exists: $case" }
New-Item -ItemType Directory -Path $case | Out-Null
$linuxCase = '/work/' + $case.Substring($mountPrefix.Length).Replace('\','/')

function Invoke-Logged {
    param([string]$Executable, [string[]]$Arguments, [string]$Log, [switch]$Append)
    # Native stderr is copied into the log while the native exit code stays authoritative.
    $ErrorActionPreference = 'Continue'
    & $Executable @Arguments 2>&1 |
        ForEach-Object { $_.ToString() } |
        Tee-Object -FilePath $Log -Append:$Append
    $code = $LASTEXITCODE
    "Process exit code $code" | Out-File -LiteralPath $Log -Append
    if ($code -ne 0) { throw "$Executable failed with exit code $code. See $Log" }
}

function Invoke-OpenFOAM {
    param([string]$Command, [string]$Log)
    Invoke-Logged -Executable $docker -Arguments @(
        'exec','--workdir',$linuxCase,$container,'bash','-lc',
        "source /opt/openfoam14/etc/bashrc && $Command"
    ) -Log $Log
}

foreach ($directory in '0','constant','system','scripts','geometry','mesh','logs','results') {
    New-Item -ItemType Directory -Path (Join-Path $case $directory) | Out-Null
}
foreach ($path in $inputs) {
    Copy-Item -LiteralPath (Join-Path $root $path) -Destination (Join-Path $case $path)
}
New-Item -ItemType File -Path (Join-Path $case 'result.foam') | Out-Null

$macro = Join-Path $case 'scripts/replay_geometry.FCMacro'
$oldRoot = $env:CHANNEL_PROJECT_ROOT
$oldMode = $env:CHANNEL_GEOMETRY_MODE
try {
    @"
import os
import runpy
from pathlib import Path
script = Path(os.environ["CHANNEL_PROJECT_ROOT"]) / "scripts" / "create_geometry.py"
runpy.run_path(str(script), run_name="__main__")
"@ | Set-Content -LiteralPath $macro -Encoding ASCII
    $env:CHANNEL_PROJECT_ROOT = $case
    $geometryLog = Join-Path $case 'logs/geometry_creation.log'
    foreach ($phase in 'create','verify-step') {
        $env:CHANNEL_GEOMETRY_MODE = $phase
        Invoke-Logged -Executable $FreeCAD -Arguments @($macro) -Log $geometryLog -Append
        if (-not (Select-String -LiteralPath $geometryLog -Pattern "^GEOMETRY_PHASE_PASS $phase$")) {
            throw "FreeCAD did not confirm completion of $phase"
        }
    }
} finally {
    $env:CHANNEL_PROJECT_ROOT = $oldRoot
    $env:CHANNEL_GEOMETRY_MODE = $oldMode
}

Invoke-Logged -Executable $Python -Arguments @('-B','-u',(Join-Path $case 'scripts/generate_mesh.py')) `
    -Log (Join-Path $case 'logs/mesh_generation.log')
Invoke-OpenFOAM 'gmshToFoam mesh/channel.msh' (Join-Path $case 'logs/mesh_conversion.log')
$boundaryPath = Join-Path $case 'constant/polyMesh/boundary'
$boundary = [IO.File]::ReadAllText($boundaryPath)
foreach ($patch in 'inlet','outlet','walls') {
    $type = if ($patch -eq 'walls') { 'wall' } else { 'patch' }
    $pattern = '(?m)(^\s*' + $patch + '\s*\{\s*type\s+)\w+(;\s*physicalType\s+)\w+(;)'
    if ([regex]::Matches($boundary,$pattern).Count -ne 1) { throw "Unexpected boundary entry: $patch" }
    $boundary = [regex]::Replace($boundary,$pattern,'${1}'+$type+'${2}'+$type+'${3}')
}
[IO.File]::WriteAllText($boundaryPath,$boundary,[Text.Encoding]::ASCII)
$meshLog = Join-Path $case 'logs/checkMesh.log'
Invoke-OpenFOAM 'checkMesh -constant -allGeometry -allTopology' $meshLog
if (-not (Select-String -LiteralPath $meshLog -SimpleMatch 'Mesh OK.')) { throw 'Mesh verification did not pass' }

$solverLog = Join-Path $case 'logs/solver.log'
$watch = [Diagnostics.Stopwatch]::StartNew()
Invoke-OpenFOAM 'foamRun' $solverLog
$watch.Stop()
$raw = Get-Content -LiteralPath $solverLog -Raw
$stop = [regex]::Match($raw,'(?m)^SIMPLE solution converged in (\d+) iterations\s*$')
if (-not $stop.Success -or $raw -notmatch '(?m)^End\s*$') { throw "Solver did not confirm SIMPLE convergence. See $solverLog" }
$finalTime = [int]$stop.Groups[1].Value
foreach ($field in 'U','p','phi') {
    if (-not (Test-Path -LiteralPath (Join-Path $case "$finalTime/$field") -PathType Leaf)) {
        throw "Missing final field $field at $finalTime"
    }
}
@{
    status = 'PASS'
    final_time = $finalTime
    exit_code = 0
    wall_seconds_host = $watch.Elapsed.TotalSeconds
    container = $container
    case = $linuxCase
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $case 'results/execution_report.json') -Encoding ASCII
Invoke-Logged -Executable $PvPython -Arguments @('-B',(Join-Path $case 'scripts/postprocess.py')) `
    -Log (Join-Path $case 'logs/postprocess.log')
"Replay complete. Outputs saved in $case"
