# Прибирає з КОПІЇ бази завдання й провайдерів-заглушок з позначкою «(тест)», які створили content.ps1 і prices.ps1.
param([Parameter(Mandatory = $true)] [string]$Connection, [string]$Log = '')
. "$PSScriptRoot\common.ps1"
foreach ($pair in @('mcp1c_ЗаданияНаполнения', 'mcp1c_Наполнение'), @('mcp1c_ЗаданияЦен', 'mcp1c_ЦеныКонкурентов'), @('mcp1c_ПровайдерыAI', '')) {
    $list = @(); $sel = Rows ("ВЫБРАТЬ Тбл.Ссылка КАК Ссылка, Тбл.Наименование КАК Назва ИЗ Справочник." + $pair[0] + " КАК Тбл ГДЕ Тбл.Наименование ПОДОБНО ""%(тест)""" + $(if ($pair[1]) { '' } else { ' И Тбл.Наименование ПОДОБНО "Заглушка %"' }))
    while (M $sel 'Следующий' @()) { $list += , (P $sel 'Ссылка') }
    foreach ($r in $list) {
        if ($pair[1]) { Clear-Task (Module $pair[1]) $r }
        try { M (M $r 'ПолучитьОбъект' @()) 'Удалить' @() | Out-Null } catch { Say ('не вилучено ' + (Msg $_)) }
    }
    Say ("{0}: {1}" -f $pair[0], $list.Count)
}
