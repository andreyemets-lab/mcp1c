# Прибирає з КОПІЇ бази завдання й провайдерів-заглушок з позначкою «(тест)», які створили content.ps1 і prices.ps1.
param([Parameter(Mandatory = $true)] [string]$Connection, [string]$Log = '')
. "$PSScriptRoot\common.ps1"
foreach ($pair in @('mcp1c_ЗаданияНаполнения', '%(тест)'), @('mcp1c_ЗаданияЦен', '%(тест)'), @('mcp1c_ПровайдерыAI', 'Заглушка %(тест)')) {
    $list = @(); $sel = Rows ("ВЫБРАТЬ Тбл.Ссылка КАК Ссылка ИЗ Справочник." + $pair[0] + " КАК Тбл ГДЕ Тбл.Наименование ПОДОБНО &Маска") @{ 'Маска' = $pair[1] }
    while (M $sel 'Следующий' @()) { $list += , (P $sel 'Ссылка') }
    foreach ($r in $list) { try { M (M $r 'ПолучитьОбъект' @()) 'Удалить' @() | Out-Null } catch { Say ('не вилучено ' + (Msg $_)) } }
    Say ("{0}: {1}" -f $pair[0], $list.Count)
}
