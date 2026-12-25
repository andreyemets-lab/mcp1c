# Спільне для content.ps1, prices.ps1 і clean.ps1: з'єднання через COM, журнал, перевірки, провайдер-заглушка, завдання.
# Лише для КОПІЇ бази: створює дані з позначкою «(тест)».
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if (-not $Log) { $Log = Join-Path $env:TEMP ('mcp1c-' + [IO.Path]::GetFileNameWithoutExtension($MyInvocation.ScriptName) + '.log') }
# Властивість і метод об'єкта 1С. Аргументи - масив: одиночний об'єкт передається як (, $x).
function P($o, [string]$p) { , ([System.__ComObject].InvokeMember($p, [Reflection.BindingFlags]::GetProperty, $null, $o, $null)) }
function M($o, [string]$m, [object[]]$a) { , ([System.__ComObject].InvokeMember($m, [Reflection.BindingFlags]::InvokeMethod, $null, $o, $a)) }
$script:Fails = 0
$script:Checks = 0
[IO.File]::WriteAllText($Log, "=== $(Get-Date -Format s)`r`n", [Text.Encoding]::UTF8)
function Say([string]$t) { [IO.File]::AppendAllText($Log, $t + "`r`n", [Text.Encoding]::UTF8) }
function Msg($e) { $x = $e.Exception; while ($x.InnerException) { $x = $x.InnerException }; ($x.Message -replace '\s+', ' ') }
function Check([string]$name, $ok, [string]$detail = '') {
    $script:Checks++; if (-not $ok) { $script:Fails++ }
    Say ("{0}  {1}{2}" -f $(if ($ok) { 'PASS' } else { 'FAIL' }), $name, $(if ($detail) { " | $detail" } else { '' }))
}
function Section([string]$name, [scriptblock]$body) {
    Say "--- $name"
    try { . $body } catch { $script:Fails++; Say ("FAIL  $name перервано | " + (Msg $_) + ' | рядок ' + $_.InvocationInfo.ScriptLineNumber) }
}
$b = (New-Object -ComObject V83.COMConnector).Connect($Connection)
# Рядок з конвеєра PowerShell загорнуто в PSObject, і 1С отримала б COM-об'єкт: приводимо до [string].
function S1($o, [string]$p, $v) {
    $a = [object[]](, $v); if ($v -is [string]) { $a[0] = [string]$v }
    [void][System.__ComObject].InvokeMember($p, [Reflection.BindingFlags]::SetProperty, $null, $o, $a)
}
# Елементи масиву 1С - одним масивом: єдиний елемент-структуру PowerShell перебирав би за полями.
function Items($o) {
    $n = [int](M $o 'Количество' @()); $l = New-Object 'object[]' $n
    for ($i = 0; $i -lt $n; $i++) { $l[$i] = M $o 'Получить' @($i) }
    , $l
}
function NewArray($values) { $a = M $b 'NewObject' @('Массив'); foreach ($v in $values) { M $a 'Добавить' (, $v) | Out-Null }; , $a }
function Rows([string]$text, [hashtable]$params = @{}) {
    $q = M $b 'NewObject' @('Запрос', $text)
    foreach ($k in $params.Keys) { M $q 'УстановитьПараметр' @([string]$k, $params[$k]) | Out-Null }
    , (M (M $q 'Выполнить' @()) 'Выбрать' @())
}
function Scalar([string]$text, [hashtable]$params = @{}) { $s = Rows $text $params; if (M $s 'Следующий' @()) { P $s 'Итог' } }
function Catalog([string]$n) { , (P (P $b 'Справочники') $n) }
function Module([string]$n) { , (P $b $n) }
function Find([string]$n, [string]$name) { , (M (Catalog $n) 'НайтиПоНаименованию' @($name, $true)) }
function ValueOf([string]$n, [string]$v) { , (P (P (P $b 'Перечисления') $n) $v) }
function Edit([string]$n, [string]$name) {
    $ref = Find $n $name
    if (M $ref 'Пустая' @()) { $o = M (Catalog $n) 'СоздатьЭлемент' @(); M $o 'Заполнить' @(, $null) | Out-Null; $o.Наименование = $name } else { $o = M $ref 'ПолучитьОбъект' @() }
    , $o
}
function Messages() { $l = @(); foreach ($m in (Items (M $b 'ПолучитьСообщенияПользователю' @($true)))) { $l += [string](P $m 'Текст') }; $l -join '; ' }
function Provider([string]$mode) {
    $o = Edit 'mcp1c_ПровайдерыAI' "Заглушка $mode (тест)"
    S1 $o 'ВидПровайдера' (ValueOf 'mcp1c_ВидыПровайдеровAI' 'OpenAIСовместимый')
    $o.Адрес = $Stub; $o.Модель = $mode; $o.Внешний = $false
    M $o 'Записать' @() | Out-Null; , (P $o 'Ссылка')
}
function Fill-Table($table, $rows) {
    M $table 'Очистить' @() | Out-Null
    foreach ($d in $rows) { $r = M $table 'Добавить' @(); foreach ($k in $d.Keys) { S1 $r $k $d[$k] } }
}
function Save($o, [string]$name) {
    [void](Messages)
    if (-not (M $o 'ПроверитьЗаполнение' @())) { throw "завдання «$name» не пройшло перевірку: $(Messages)" }
    M $o 'Записать' @() | Out-Null; , (P $o 'Ссылка')
}
$back = Module 'mcp1c_ФоноваяПодготовка'
$items = Module 'mcp1c_ЭлементыСправочников'
$queue = Module 'mcp1c_ОчередьЭлементов'
function Id($ref) { [string](M $items 'ИдентификаторСсылки' (, $ref)) }
function Ids($refs) { $l = @(); foreach ($r in $refs) { $l += (Id $r) }; , (NewArray $l) }
function State($task) { , (M $back 'СостояниеЗадания' (, $task)) }
function StateText($s) { ('ВОчереди', 'Выполняется', 'НаПроверке', 'СЗамечаниями', 'Утверждено', 'Отклонено', 'Ошибка', 'Токенов', 'Поисков' | ForEach-Object { "$_=" + (P $s $_) }) -join ' ' }
function AddRefs($module, $task, $refs) { $o = M $items 'НовыйОтбор' @('Выбранные'); S1 $o 'Ссылки' (NewArray $refs); [int](M $module 'Добавить' @($task, $o)) }
function AddKind($module, $task, [string]$kind, [int]$days = 30, [int]$limit = 50) { $o = M $items 'НовыйОтбор' @($kind); $o.Предел = $limit; $o.Дней = $days; [int](M $module 'Добавить' @($task, $o)) }
function Work($task) { M $back 'ОбработатьОчередь' @($task, 1) | Out-Null }
function InState($task, $ref, [string]$state) {
    [int](Scalar "ВЫБРАТЬ КОЛИЧЕСТВО(*) КАК Итог ИЗ РегистрСведений.mcp1c_ОчередьЭлементов КАК Тбл ГДЕ Тбл.Задание = &Зад И Тбл.Идентификатор = &Ид И Тбл.Состояние = ЗНАЧЕНИЕ(Перечисление.mcp1c_СостоянияЭлементов.$state)" @{ 'Зад' = $task; 'Ид' = (Id $ref) }) -eq 1
}
function Clear-Task($module, $task) {
    $ids = @(); $sel = Rows 'ВЫБРАТЬ Тбл.Идентификатор КАК Ид ИЗ РегистрСведений.mcp1c_ОчередьЭлементов КАК Тбл ГДЕ Тбл.Задание = &Зад' @{ 'Зад' = $task }
    while (M $sel 'Следующий' @()) { $ids += [string](P $sel 'Ид') }
    if ($ids.Count) { M $module 'Убрать' @($task, (NewArray $ids)) | Out-Null }
}
# Використане завдання видаляється разом зі своїми записами в регістрах.
function Check-Delete($task, [string[]]$registers) {
    M (M $task 'ПолучитьОбъект' @()) 'Удалить' @() | Out-Null
    foreach ($reg in $registers) {
        $left = [int](Scalar "ВЫБРАТЬ КОЛИЧЕСТВО(*) КАК Итог ИЗ РегистрСведений.$reg КАК Тбл ГДЕ Тбл.Задание = &Зад" @{ 'Зад' = $task })
        Check "$reg порожній" ($left -eq 0) "$left"
    }
}
function Outcome($r) { "Готово=$(P $r 'Готово') Ошибок=$(P $r 'Ошибок') $(P $r 'ПоследняяОшибка')" }
function FirstRefs([string]$object, [int]$count) {
    $l = @(); $sel = Rows "ВЫБРАТЬ ПЕРВЫЕ $count Тбл.Ссылка КАК Ссылка ИЗ $object КАК Тбл ГДЕ НЕ Тбл.ПометкаУдаления И НЕ Тбл.ЭтоГруппа УПОРЯДОЧИТЬ ПО Тбл.Наименование"
    while (M $sel 'Следующий' @()) { $l += , (P $sel 'Ссылка') }
    , $l
}
function Finish() { Say "=== Перевірок: $script:Checks, не пройшло: $script:Fails" }
Say ("mcp1c " + (M (Module 'mcp1c_Служебный') 'ВерсияСервера' @()))
