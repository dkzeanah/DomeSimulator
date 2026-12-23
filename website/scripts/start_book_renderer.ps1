param([string]$PythonPath = '')
$ErrorActionPreference = 'Stop'
$site = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$repo = [IO.Path]::GetFullPath((Join-Path $site '..'))
$private = Join-Path $site 'private'
$runtimeFile = Join-Path $private 'book-renderer-runtime.json'
if (!$PythonPath -and (Test-Path -LiteralPath $runtimeFile)) {
    $PythonPath = (Get-Content -LiteralPath $runtimeFile -Raw | ConvertFrom-Json).python
}
if (!$PythonPath) { throw 'Pass -PythonPath with the full path to your Python 3.12 executable.' }
$pidFile = Join-Path $private 'book-renderer.pid'
$lockFile = Join-Path $private 'book-renderer.lock'
if (Test-Path -LiteralPath $lockFile) {
    $priorId = [int](Get-Content -LiteralPath $lockFile -Raw)
    if (Get-Process -Id $priorId -ErrorAction SilentlyContinue) {
        Write-Output "The book renderer is already running (process $priorId)."
        return
    }
    Remove-Item -LiteralPath $lockFile
}
$previousToken = $env:BOOK_BUILDER_TOKEN
$previousPath = $env:PYTHONPATH
try {
    $env:BOOK_BUILDER_TOKEN = (Get-Content -LiteralPath (Join-Path $private 'book-builder-token.txt') -Raw).Trim()
    $env:PYTHONPATH = (Join-Path $private 'python-deps') + [IO.Path]::PathSeparator + $previousPath
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $bridge = Start-Process -FilePath $PythonPath -ArgumentList @('website/scripts/book_renderer.py','--site','https://www.zeanahlab.com','--watch') -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput (Join-Path $private "book-renderer-$stamp.log") -RedirectStandardError (Join-Path $private "book-renderer-$stamp-errors.log") -PassThru
    Set-Content -LiteralPath $pidFile -Value $bridge.Id
    Write-Output "Started the hidden book renderer (process $($bridge.Id))."
} finally {
    $env:BOOK_BUILDER_TOKEN = $previousToken
    $env:PYTHONPATH = $previousPath
}
