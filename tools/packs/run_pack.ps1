<#
Виконує запити пакета налаштувань (deploy/packs/*.json) на базі через зовнішнє з'єднання й показує по
кожному інструменту кількість рядків, час і перші рядки. Дані лише читаються. Так перевіряють, що всі
таблиці й поля запитів є в конфігурації, до завантаження пакета в базу; розширення в базі не потрібне.

Параметри запитів: from - From; date, month, to - To; account - Account; решта - з Arguments, інакше
значення за замовчуванням з пакета або НЕОПРЕДЕЛЕНО. Код повернення 1 - є помилки.

Приклади:
  powershell -ExecutionPolicy Bypass -File tools\packs\run_pack.ps1 -Pack deploy\packs\erp-accounting.json `
    -Connection 'File="C:\Bases\ERP";Usr="Адміністратор";Pwd="";' -From 2020-02-01 -To 2020-02-29
  powershell -ExecutionPolicy Bypass -File tools\packs\run_pack.ps1 -Pack deploy\packs\erp-accounting.json `
    -Connection '...' -From 2020-02-01 -To 2020-02-29 -Tool check_unposted_documents -Arguments 'details=true' -Rows 20
#>
param(
    [Parameter(Mandatory = $true)] [string]$Pack,
    [Parameter(Mandatory = $true)] [string]$Connection,
    [Parameter(Mandatory = $true)] [datetime]$From,
    [Parameter(Mandatory = $true)] [datetime]$To,
    [string]$Account = '361',
    [string]$Arguments = '',
    [string]$Tool = '*',
    [int]$Rows = 3
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
function Call($o, $n, [object[]]$a) { $r = [System.__ComObject].InvokeMember($n, [Reflection.BindingFlags]::InvokeMethod, $null, $o, $a); ,$r }
function Prop($o, $n) { $r = [System.__ComObject].InvokeMember($n, [Reflection.BindingFlags]::GetProperty, $null, $o, $null); ,$r }
function Err($e) { $x = $e.Exception; while ($x.InnerException) { $x = $x.InnerException }; $x.Message }
function Text($v) {
    if ($null -eq $v -or $v -is [DBNull]) { return '' }
    if ($v -is [datetime]) { return $v.ToString('yyyy-MM-dd') }
    if ($v -is [string] -or $v -is [bool] -or $v -is [ValueType]) { return [string]$v }
    return [string](Call $conn 'String' @($v))
}

$given = @{}
foreach ($pair in $Arguments.Split(';')) {
    if ($pair -match '^\s*(\w+)\s*=\s*(.*?)\s*$') { $given[$Matches[1]] = $Matches[2] }
}
$document = Get-Content -LiteralPath $Pack -Raw -Encoding UTF8 | ConvertFrom-Json
$conn = (New-Object -ComObject V83.COMConnector).Connect($Connection)
$failed = 0
foreach ($item in $document.tools) {
    if ($item.kind -ne 'query' -or $item.name -notlike $Tool) { continue }
    try {
        # Рядки з JSON приводяться до [string]: обгортку PowerShell COM передає як об'єкт.
        $query = Call $conn 'NewObject' @('Запрос', [string]$item.query)
        foreach ($p in $item.parameters) {
            $value = $null
            if ($given.ContainsKey($p.name)) {
                $value = [string]$given[$p.name]
                if ($p.types -eq 'Булево') { $value = $value -eq 'true' }
                elseif ($p.types -eq 'Число') { $value = [double]$value }
                elseif ($p.types -eq 'Дата') { $value = [datetime]$value }
            }
            elseif ($p.name -eq 'from') { $value = $From }
            elseif ($p.types -eq 'Дата') { $value = $To }
            elseif ($p.name -eq 'account') { $value = $Account }
            elseif ($p.default) {
                $value = $p.default | ConvertFrom-Json
                # Значення з JSON приводяться до свого типу: обгортку PowerShell COM передає як об'єкт.
                if ($p.types -eq 'Булево') { $value = [bool]$value }
                elseif ($p.types -eq 'Число') { $value = [double]$value }
                else { $value = [string]$value }
            }
            [void](Call $query 'УстановитьПараметр' @([string]$p.queryParameter, $value))
        }
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $table = Call (Call $query 'Выполнить' @()) 'Выгрузить' @()
        $watch.Stop()
        $count = Call $table 'Количество' @()
        "== $($item.name): $count, $([int]$watch.ElapsedMilliseconds) ms"
        $columns = Prop $table 'Колонки'
        $width = Call $columns 'Количество' @()
        $names = for ($c = 0; $c -lt $width; $c++) { Prop (Call $columns 'Получить' @($c)) 'Имя' }
        if ($count -gt 0 -and $Rows -gt 0) { "   $($names -join ' | ')" }
        for ($r = 0; $r -lt [Math]::Min($count, $Rows); $r++) {
            $row = Call $table 'Получить' @($r)
            $values = for ($c = 0; $c -lt $width; $c++) { Text (Call $row 'Получить' @($c)) }
            "   $($values -join ' | ')"
        }
    } catch {
        $failed++
        "== $($item.name): ERROR $(Err $_)"
    }
}
"failed $failed"
if ($failed -gt 0) { exit 1 }
