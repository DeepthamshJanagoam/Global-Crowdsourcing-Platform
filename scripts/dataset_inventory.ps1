$root = Split-Path -Parent $PSScriptRoot
$paths = @(
  "data\raw\textiles",
  "data\raw\mixed_datasets",
  "data\raw\ajrakh_original",
  "data\raw\ajrakh_resized"
)

foreach ($path in $paths) {
  $fullPath = Join-Path $root $path
  if (-not (Test-Path $fullPath)) {
    continue
  }

  Write-Host "`n[$path]"
  Get-ChildItem -Recurse -File -LiteralPath $fullPath |
    Group-Object Extension |
    Sort-Object Name |
    Select-Object Name, Count |
    Format-Table -AutoSize
}
