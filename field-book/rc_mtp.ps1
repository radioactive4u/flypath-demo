param(
  [Parameter(Mandatory = $true)]
  [ValidateSet('ping', 'list', 'copy')]
  [string]$Action,
  [Parameter(Mandatory = $true)]
  [string]$OutFile,
  [string]$JobFile = '',
  [string]$PullDir = ''
)

$ErrorActionPreference = 'Stop'

function Write-Result($obj) {
  $json = $obj | ConvertTo-Json -Compress -Depth 8
  $utf8 = New-Object System.Text.UTF8Encoding $false
  [System.IO.File]::WriteAllText($OutFile, $json, $utf8)
}

function Get-Folder($item) {
  if (-not $item) { return $null }
  return $item.GetFolder
}

function Get-Named($folder, $name) {
  if (-not $folder) { return $null }
  foreach ($item in @($folder.Items())) {
    if ($item.Name -eq $name) { return $item }
  }
  return $null
}

function Descend($item, $names) {
  $cur = $item
  foreach ($name in $names) {
    $cur = Get-Named (Get-Folder $cur) $name
    if (-not $cur) { return $null }
  }
  return $cur
}

function Get-Controller {
  $shell = New-Object -ComObject Shell.Application
  $pc = $shell.NameSpace(17)
  $rcItem = $null
  foreach ($item in @($pc.Items())) {
    if ($item.Name -eq 'DJI RC 2') { $rcItem = $item; break }
  }
  if (-not $rcItem) {
    throw 'DJI RC 2 is not on This PC. Plug in the USB cable and unlock the controller.'
  }
  $storage = $null
  foreach ($item in @((Get-Folder $rcItem).Items())) {
    if ($item.Path -like '*SID-{10001*') { $storage = $item; break }
  }
  if (-not $storage) {
    throw 'The first Internal shared storage (SID-10001) was not found. The second copy is not used.'
  }
  $wp = Descend $storage @('Android', 'data', 'dji.go.v5', 'files', 'waypoint')
  if (-not $wp) { throw 'The waypoint folder is not on the controller.' }
  return @{ Shell = $shell; Waypoint = $wp }
}

function Get-SlotFolder($wp, $uuid) {
  $dir = Get-Named (Get-Folder $wp) $uuid
  if (-not $dir) {
    throw "Card folder $uuid is not on the controller. A new folder name will not show up in DJI Fly."
  }
  return Get-Folder $dir
}

function Get-DeviceSize($wp, $uuid, $name) {
  $folder = Get-SlotFolder $wp $uuid
  $file = Get-Named $folder $name
  if (-not $file) { return $null }
  $raw = $file.ExtendedProperty('System.Size')
  if ($null -eq $raw -or "$raw" -eq '') { return $null }
  return [int64]$raw
}

function Wait-DeviceSize($wp, $uuid, $name, $expect, $seconds) {
  $deadline = (Get-Date).AddSeconds($seconds)
  $size = $null
  do {
    Start-Sleep -Milliseconds 400
    $size = Get-DeviceSize $wp $uuid $name
    if ($size -eq $expect) { return $true }
  } while ((Get-Date) -lt $deadline)
  return $false
}

function Pull-Kmz($ctx, $uuid, $name, $pullDir, $flags) {
  $dest = Join-Path $pullDir $name
  if (Test-Path $dest) { Remove-Item -Force $dest }
  $folder = Get-SlotFolder $ctx.Waypoint $uuid
  $file = Get-Named $folder $name
  if (-not $file) { throw "No KMZ in $uuid after the copy." }
  $local = $ctx.Shell.NameSpace($pullDir)
  $local.CopyHere($file, $flags)
  $deadline = (Get-Date).AddSeconds(45)
  do {
    Start-Sleep -Milliseconds 300
    $ready = (Test-Path $dest) -and ((Get-Item $dest).Length -gt 0)
  } while (-not $ready -and (Get-Date) -lt $deadline)
  if (-not (Test-Path $dest)) { throw "Could not read $uuid back off the controller." }
  return $dest
}

function Remove-Kmz($ctx, $uuid, $name) {
  $folder = Get-SlotFolder $ctx.Waypoint $uuid
  $file = Get-Named $folder $name
  if (-not $file) { return }
  # Blocks until the user clicks the Windows confirm dialog.
  $file.InvokeVerb('delete')
  $deadline = (Get-Date).AddSeconds(150)
  do {
    Start-Sleep -Milliseconds 400
    $folder = Get-SlotFolder $ctx.Waypoint $uuid
    $file = Get-Named $folder $name
  } while ($file -and (Get-Date) -lt $deadline)
  if ($file) {
    throw "The old file is still in $uuid. Click Yes on the delete window, then load again."
  }
}

function Copy-One($ctx, $uuid, $staged, $force, $pullDir, $flags) {
  $name = "$uuid.kmz"
  $expect = [int64](Get-Item -LiteralPath $staged).Length
  if ($force) { Remove-Kmz $ctx $uuid $name }
  $folder = Get-SlotFolder $ctx.Waypoint $uuid
  $folder.CopyHere($staged, $flags)
  $sized = Wait-DeviceSize $ctx.Waypoint $uuid $name $expect 90
  $pulled = Pull-Kmz $ctx $uuid $name $pullDir $flags
  $got = [int64](Get-Item -LiteralPath $pulled).Length
  if ((-not $sized) -or ($got -ne $expect)) {
    Remove-Kmz $ctx $uuid $name
    $folder = Get-SlotFolder $ctx.Waypoint $uuid
    $folder.CopyHere($staged, $flags)
    $sized = Wait-DeviceSize $ctx.Waypoint $uuid $name $expect 90
    $pulled = Pull-Kmz $ctx $uuid $name $pullDir $flags
    $got = [int64](Get-Item -LiteralPath $pulled).Length
    if (-not $sized -and $got -ne $expect) {
      throw "Card $uuid did not take the new file. Click Copy and Replace if that window is still open."
    }
  }
  return @{ uuid = $uuid; pulled = $pulled; bytes = $got }
}

try {
  if ($Action -eq 'ping') {
    $ctx = Get-Controller
    $count = 0
    foreach ($item in @((Get-Folder $ctx.Waypoint).Items())) {
      if ($item.IsFolder -and $item.Name -match '^[0-9A-Fa-f]{8}-') { $count++ }
    }
    Write-Result @{ ok = $true; slots = $count }
    exit 0
  }

  if (-not $PullDir) { throw 'PullDir is required.' }
  New-Item -ItemType Directory -Force -Path $PullDir | Out-Null
  $ctx = Get-Controller
  $flags = 4 -bor 16 -bor 512 -bor 1024

  if ($Action -eq 'list') {
    $slots = @()
    foreach ($item in @((Get-Folder $ctx.Waypoint).Items())) {
      if (-not $item.IsFolder) { continue }
      if ($item.Name -notmatch '^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-') { continue }
      $uuid = $item.Name
      $name = "$uuid.kmz"
      $file = Get-Named (Get-Folder $item) $name
      if (-not $file) {
        $slots += @{ uuid = $uuid; empty = $true }
        continue
      }
      $pulled = Pull-Kmz $ctx $uuid $name $PullDir $flags
      $slots += @{ uuid = $uuid; pulled = $pulled; bytes = (Get-Item -LiteralPath $pulled).Length }
    }
    Write-Result @{ ok = $true; slots = @($slots) }
    exit 0
  }

  if (-not $JobFile) { throw 'JobFile is required.' }
  $doc = Get-Content -Raw -LiteralPath $JobFile | ConvertFrom-Json
  $jobs = @($doc.jobs)
  $results = @()
  foreach ($job in $jobs) {
    $results += Copy-One $ctx ([string]$job.uuid) ([string]$job.staged) ([bool]$job.force) $PullDir $flags
  }
  Write-Result @{ ok = $true; results = @($results) }
  exit 0
} catch {
  try {
    Write-Result @{ ok = $false; error = $_.Exception.Message }
  } catch {
    [System.IO.File]::WriteAllText($OutFile, '{"ok":false,"error":"controller script failed"}')
  }
  exit 1
}
