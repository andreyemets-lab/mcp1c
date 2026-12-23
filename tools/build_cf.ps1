<#
Збирає .cf поставки mcp1c для баз без розширень (режим сумісності 8.3.6): tools/build_delivery.py ->
EDT CLI у тимчасовій робочій області -> перевірка проєкту EDT -> XML -> тимчасова файлова база ->
перевірка конфігурації -> .cf.

Перевірка проєкту EDT і перевірка конфігурації платформою йдуть у режимі сумісності 8.3.6, тож
показують і властивості метаданих та API, яких у 8.3.6 немає. Будь-яке зауваження EDT зупиняє
збирання (-NoValidate - лише показати).

Приклади:
  powershell -ExecutionPolicy Bypass -File tools\build_cf.ps1
  powershell -ExecutionPolicy Bypass -File tools\build_cf.ps1 -NoValidate `
    -Platform 'C:\Program Files\1cv8\8.3.22.2557\bin\1cv8.exe'

Потрібні Python 3, 1C:EDT (1cedtcli.exe) і платформа 1С. .cf, збережений платформою 8.3.22, перевірте
в давнішій платформі цільової бази (README, «Поставка для баз без розширень»). Код виходу 1 - збирання
не вдалося; подробиці - у журналі в -WorkDir.
#>
param(
    [string]$Output = (Join-Path $PSScriptRoot '..\build\mcp1c-delivery.cf'),
    [string]$Platform = '',
    [string]$EdtCli = '',
    [string]$Python = 'python',
    [string]$WorkDir = (Join-Path $env:TEMP 'mcp1c-build-cf'),
    [switch]$NoCheck,
    [switch]$NoValidate
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$utf8 = New-Object System.Text.UTF8Encoding $false
$log = Join-Path $WorkDir 'build.log'

function Log([string]$Text) {
    $line = '{0:HH:mm:ss} {1}' -f (Get-Date), $Text
    [IO.File]::AppendAllText($log, $line + "`r`n", $utf8)
    Write-Host $line
}

function Quote([string]$Text) { '"' + $Text + '"' }

function ReadAny([string]$Path) {
    # Журнали платформи й EDT бувають в UTF-8, UTF-16 і Windows-1251.
    $bytes = [IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -ge 2 -and (($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) -or $bytes[1] -eq 0)) {
        return [Text.Encoding]::Unicode.GetString($bytes).TrimStart([char]0xFEFF)
    }
    try { return (New-Object System.Text.UTF8Encoding $false, $true).GetString($bytes).TrimStart([char]0xFEFF) }
    catch { return [Text.Encoding]::GetEncoding(1251).GetString($bytes) }
}

function Run([string]$Name, [string]$Exe, [string]$Arguments) {
    Log "$Name> $Arguments"
    $process = Start-Process -FilePath $Exe -ArgumentList $Arguments -Wait -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $WorkDir "$Name.out") -RedirectStandardError (Join-Path $WorkDir "$Name.err")
    foreach ($file in @("$Name.out", "$Name.err", "$Name.log")) {
        $path = Join-Path $WorkDir $file
        if ((Test-Path $path) -and (Get-Item $path).Length -gt 0) { Log ("  [$file] " + (ReadAny $path).Trim()) }
    }
    Log "$Name exit $($process.ExitCode)"
    return $process.ExitCode
}

function Newest([string[]]$Patterns) {
    $found = foreach ($pattern in $Patterns) { Get-ChildItem -Path $pattern -ErrorAction SilentlyContinue }
    $found | Sort-Object { ([regex]::Matches($_.FullName, '\d+') | ForEach-Object { $_.Value.PadLeft(8, '0') }) -join '.' } |
        Select-Object -Last 1 -ExpandProperty FullName
}

try {
    if (Test-Path $WorkDir) { Remove-Item $WorkDir -Recurse -Force }
    New-Item -ItemType Directory -Path $WorkDir | Out-Null
    if (-not $Platform) { $Platform = Newest @("$env:ProgramFiles\1cv8\8.*\bin\1cv8.exe", "${env:ProgramFiles(x86)}\1cv8\8.*\bin\1cv8.exe") }
    if (-not $EdtCli) {
        $EdtCli = Newest @("$env:LOCALAPPDATA\1C\1cedtstart\installations\*\1cedt\1cedtcli.exe",
            "$env:ProgramFiles\1C\1CE\components\1c-edt-*\1cedtcli.exe")
    }
    if (-not $Platform -or -not (Test-Path $Platform)) { throw 'не знайдено 1cv8.exe: вкажіть -Platform' }
    if (-not $EdtCli -or -not (Test-Path $EdtCli)) { throw 'не знайдено 1cedtcli.exe: вкажіть -EdtCli' }
    Log "platform $Platform"
    Log "EDT CLI $EdtCli"

    # Проєкт поставки генерується з вихідників розширення прямо в робочий каталог.
    $project = Join-Path $WorkDir 'projects\mcp1c-delivery'
    $generator = Join-Path $PSScriptRoot 'build_delivery.py'
    $output1 = & $Python $generator --out $project 2>&1
    $generatorExit = $LASTEXITCODE
    $output1 | ForEach-Object { Log "  [build_delivery] $_" }
    if ($generatorExit -ne 0) { throw 'build_delivery.py: у коді лишився API новіший за 8.3.6' }

    $workspace = "-data $(Quote (Join-Path $WorkDir 'workspace')) -command"
    $xml = Join-Path $WorkDir 'xml'
    if ((Run 'edt-export' $EdtCli "$workspace export --project $(Quote $project) --configuration-files $(Quote $xml)") -ne 0) {
        throw 'EDT CLI не вивантажив конфігурацію'
    }
    $issues = Join-Path $WorkDir 'edt-validate.tsv'
    if ((Run 'edt-validate' $EdtCli "$workspace validate --file $(Quote $issues) --project-name-list mcp1c-delivery") -ne 0 -or
        -not (Test-Path $issues)) {
        throw 'EDT CLI не перевірив проєкт'
    }
    # EDT підтримує режим сумісності від 8.3.8: зауваження про сам режим 8.3.6 очікуване.
    $found = @(Get-Content $issues -Encoding UTF8 | Where-Object { $_.Trim() -and $_ -notmatch 'configuration-compatibility-mode' })
    foreach ($line in $found) {
        # Колонки: час, важливість, вид, проєкт, перевірка, об'єкт, місце, текст.
        $columns = $line -split "`t"
        Log ('  EDT: {0} {1} {2}: {3} ({4})' -f $columns[1], $columns[5], $columns[6], $columns[7], $columns[4])
    }
    Log "EDT validate: $($found.Count) issue(s)"
    if ($found.Count -gt 0 -and -not $NoValidate) { throw "перевірка проєкту EDT: зауважень $($found.Count)" }

    $infobase = Join-Path $WorkDir 'infobase'
    $cf = Join-Path $WorkDir 'mcp1c-delivery.cf'
    $designer = "DESIGNER /F $(Quote $infobase) /DisableStartupDialogs /DisableStartupMessages"
    function OutLog([string]$Step) { "/Out $(Quote (Join-Path $WorkDir "$Step.log"))" }
    if ((Run 'ib-create' $Platform "CREATEINFOBASE File=$(Quote $infobase) $(OutLog 'ib-create')") -ne 0) { throw 'не створено тимчасову базу' }
    if ((Run 'ib-load' $Platform "$designer $(OutLog 'ib-load') /LoadConfigFromFiles $(Quote $xml) /UpdateDBCfg") -ne 0) {
        throw 'не завантажено конфігурацію'
    }
    if (-not $NoCheck) {
        $check = "/CheckConfig -ConfigLogIntegrity -IncorrectReferences -ThinClient -WebClient -Server -ExternalConnection " +
            "-ThickClientOrdinaryApplication -HandlersExistence -EmptyHandlers -ExtendedModulesCheck"
        if ((Run 'ib-check' $Platform "$designer $(OutLog 'ib-check') $check") -ne 0) { throw 'перевірка конфігурації знайшла помилки' }
    }
    if ((Run 'ib-dump' $Platform "$designer $(OutLog 'ib-dump') /DumpCfg $(Quote $cf)") -ne 0) { throw 'не вивантажено .cf' }

    New-Item -ItemType Directory -Force -Path (Split-Path $Output) | Out-Null
    Copy-Item $cf $Output -Force
    Log ('{0}: {1} bytes, SHA-256 {2}' -f (Resolve-Path $Output).Path, (Get-Item $Output).Length,
        (Get-FileHash $Output -Algorithm SHA256).Hash)
} catch {
    if (Test-Path $WorkDir) { Log ('ERROR ' + $_.Exception.Message) } else { Write-Host ('ERROR ' + $_.Exception.Message) }
    exit 1
}
