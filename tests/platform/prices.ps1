<#
Ціни конкурентів (docs/prices.md): перевірка на КОПІЇ бази через зовнішнє з'єднання з макетом моделі.

  python tools\model_stub.py
  powershell -ExecutionPolicy Bypass -File tests\platform\prices.ps1 -Connection 'File="C:\Bases\Copy";Usr="Адміністратор";Pwd="";'

Створює завдання й провайдерів з позначкою «(тест)», прибирає їх clean.ps1; даних конфігурації не змінює. -PagesFile -
файл із рядками «адреса|ціна|валюта»: сторінки магазинів, на яких перевіряється розбір ціни. Підсумок - останній рядок
журналу.
#>
param([Parameter(Mandatory = $true)] [string]$Connection, [string]$Stub = 'http://localhost:8391/v1',
    [string]$Object = 'Справочник.Номенклатура', [string]$Log = '', [int]$Count = 12, [string]$PagesFile = '')
. "$PSScriptRoot\common.ps1"
$prices = Module 'mcp1c_ЦеныКонкурентов'
$history = Module 'mcp1c_ИсторияЦен'
$own = Module 'mcp1c_ЦеныБазы'
$pages = Module 'mcp1c_СтраницыТоваров'
$web = Module 'mcp1c_ИсходящиеЗапросы'
$sites = 'shop.kz', 'al-style.kz'
function TaskObject([string]$name, [string]$mode, [int]$batch, [hashtable]$values = @{}) {
    $o = Edit 'mcp1c_ЗаданияЦен' $name
    $o.Объект = $Object; S1 $o 'Провайдер' (Provider $mode); $o.ЭлементовВЗапросе = $batch; $o.Потоков = 1
    $o.Страна = 'Казахстан'; $o.Валюта = 'kzt'; $o.ПроверятьСтраницы = $false; $o.МинимумПредложений = 2; $o.ЗапросЦен = ''
    S1 $o 'Способ' (ValueOf 'mcp1c_СпособыЦен' 'Минимум')
    Fill-Table (P $o 'Источники') ('Наименование', 'Артикул' | ForEach-Object { @{ 'Поле' = $_ } })
    Fill-Table (P $o 'Сайты') ($sites | ForEach-Object { @{ 'Сайт' = "https://www.$_/" } })
    foreach ($k in $values.Keys) { S1 $o $k $values[$k] }
    , $o
}
function Task([string]$name, [string]$mode, [int]$batch, [hashtable]$values = @{}) { , (Save (TaskObject $name $mode $batch $values) $name) }
function ItemData($task, $ref) { , (M $prices 'ДанныеЭлемента' @($task, (Id $ref))) }
function PriceOf($task, $ref) { , (P (ItemData $task $ref) 'Цена') }
function Approved($task, $ref, $since = [datetime]'1900-01-01') { $r = M (M $prices 'УтвержденныеЦены' @($task, (NewArray (, $ref)), $since)) 'Получить' (, $ref); if ($null -ne $r) { [decimal](P $r 'Цена') } else { 0 } }
function OfferText($o) { '{0} {1} {2} врах.={3} підтв.={4} {5}' -f (P $o 'Сайт'), (P $o 'Цена'), (P $o 'Валюта'), (P $o 'Учтено'), (P $o 'Подтверждена'), (P $o 'Примечание') }
function SayItem($task, $ref) {
    $d = ItemData $task $ref; $p = P $d 'Цена'
    Say ("      {0} | {1} | {2}" -f (P $d 'Представление'), (P $p 'Цена'), (P $p 'Замечания'))
    foreach ($o in (Items (P $d 'Предложения'))) { Say ('         ' + (OfferText $o)) }
}

$refs = FirstRefs $Object $Count
$n = $refs.Count
Say "Товарів для перевірки: $n"

Section 'Перевірка картки завдання' {
    $o = TaskObject 'Помилки (тест)' 'ok' 20 @{ 'Валюта' = 'Гривня'; 'Потоков' = 9; 'ЗапросЦен' = 'ВЫБРАТЬ 1 КАК Цена'; 'ИсключенныеСайты' = 'shop.kz' }
    Fill-Table (P $o 'Источники') @(@{ 'Поле' = 'НемаєТакогоПоля' })
    [void](Messages); $ok = M $o 'ПроверитьЗаполнение' @(); $m = Messages
    Check 'помилкове завдання відхилено' (-not $ok) $m
    foreach ($p in 'Товарів у запиті', 'Запитів одночасно', 'код валюти', 'Запит нашої ціни', 'НемаєТакогоПоля', 'серед виключених') { Check "повідомлення: $p" ($m -like "*$p*") }
    $o = TaskObject 'Помилки (тест)' 'ok' 1; S1 $o 'Способ' (ValueOf 'mcp1c_СпособыЦен' 'ПорядокСайтов'); M (P $o 'Сайты') 'Очистить' @() | Out-Null
    [void](Messages); $ok = M $o 'ПроверитьЗаполнение' @(); Check 'порядок сайтів без сайтів' (-not $ok) (Messages)
    foreach ($q in 'ВЫБРАТЬ 1', 'ВЫБРАТЬ Т.Ссылка, 1 КАК Цена ИЗ Справочник.Номенклатура КАК Т', 'ВЫБРАТЬ Т.Ссылка, 1 КАК Цена ИЗ Справочник.Номенклатура КАК Т ГДЕ Т.Ссылка В (&Ссылки) И Т.Код = &Код', 'ВЫБРАТЬ ИЗ') {
        $e = [string](M $own 'ОшибкаЗапроса' @($q)); Check 'помилковий запит відхилено' ($e -ne '') "$q => $e"
    }
}

$ownQuery = ''
Section 'Наша ціна: готові запити' {
    $list = M $own 'ВариантыЗапроса' @($Object)
    Check 'варіанти знайдено' ([int](M $list 'Количество' @()) -gt 0) "$(M $list 'Количество' @())"
    foreach ($v in (Items $list)) {
        $q = [string](P $v 'Значение'); $e = [string](M $own 'ОшибкаЗапроса' @($q))
        $r = [string](M $own 'ПроверкаЗапроса' @($Object, $q))
        Say ("      {0} | {1} | {2}" -f (P $v 'Представление'), $e, ($r -replace '\s*\n\s*', ' ; '))
        if ($e -ne '' -or $r -like 'Запит не виконано*') { Check 'запит виконується' $false $q }
        if ($ownQuery -eq '' -and $r -match 'із ціною: [1-9]') { $script:ownQuery = $q }
    }
    Check 'є запит, який повертає ціни' ($ownQuery -ne '') $ownQuery
}

$task = $null
Section 'Пошук, пачка' {
    $script:task = Task 'Ціни (тест)' 'ok' 5
    Check 'сайти записано доменами' ([string](P (M (P (M $task 'ПолучитьОбъект' @()) 'Сайты') 'Получить' @(0)) 'Сайт') -eq 'shop.kz')
    Clear-Task $prices $task
    Say (M $prices 'ПримерЗапроса' (, $task))
    Check 'додано в чергу' ((AddRefs $prices $task $refs) -eq $n) (StateText (State $task))
    Check 'повторне додавання нічого не додає' ((AddRefs $prices $task $refs) -eq 0)
    Work $task; $s = State $task
    Check 'усі на перевірці без зауважень' ([int](P $s 'НаПроверке') -eq $n -and [int](P $s 'СЗамечаниями') -eq 0) ((StateText $s) + ' | ' + (P $s 'Остановка'))
    $p = PriceOf $task $refs[0]
    Check 'найменша ціна з першого сайту' ([decimal](P $p 'Цена') -eq 1010 -and [string](P $p 'Сайт') -eq 'shop.kz' -and [int](P $p 'Предложений') -eq 3) ([string](M (Module 'mcp1c_ПравилаЦен') 'ПояснениеЦены' (, $p)))
    SayItem $task $refs[0]
}

Section 'Ручна ціна, затвердження, новий пошук, повернення, історія' {
    $r = $refs[0]; $id = Id $r
    Check 'ручну ціну прийнято' ([string](M $prices 'УстановитьЦену' @($task, $id, 2000.004, '', '')) -eq '')
    Check 'від''ємну відхилено' ([string](M $prices 'УстановитьЦену' @($task, $id, -5, '', '')) -ne '')
    $o = M $prices 'Утвердить' @($task, (Ids (, $r))); Check 'затверджено' ([int](P $o 'Готово') -eq 1) (Outcome $o)
    Check 'код отримує затверджену' ((Approved $task $r) -eq 2000) "$(Approved $task $r)"
    Check 'за назвою завдання' ((Approved 'Ціни (тест)' $r) -eq 2000)
    Check 'не старіша за завтра - немає' ((Approved $task $r ((Get-Date).AddDays(1))) -eq 0)
    Check 'затверджену не змінити' ([string](M $prices 'УстановитьЦену' @($task, $id, 5, '', '')) -ne '')
    Start-Sleep 2
    Check 'знову в чергу' ([int](M $prices 'ИскатьЗаново' @($task, (Ids (, $r)), 'чорний')) -eq 1)
    Work $task; $p = PriceOf $task $r
    Check 'нова ціна на перевірці, діє попередня' ([decimal](P $p 'Цена') -eq 1010 -and (Approved $task $r) -eq 2000) (P $p 'Замечания')
    Check 'зауваження про зміну' ([string](P $p 'Замечания') -like '*було*') (P $p 'Замечания')
    $o = M $prices 'Утвердить' @($task, (Ids (, $r))); Check 'діє нова' ((Approved $task $r) -eq 1010) (Outcome $o)
    $o = M $prices 'ВернутьНаПроверку' @($task, (Ids (, $r))); Check 'після повернення знову діє попередня' ((Approved $task $r) -eq 2000) (Outcome $o)
    $h = Items (P (ItemData $task $r) 'История'); foreach ($x in $h) { Say ("      історія {0} | {1} | затв. {2}" -f (P $x 'Найдено'), (P $x 'Цена'), (P $x 'УтвержденнаяЦена')) }
    Check 'в історії два пошуки' (@($h).Count -eq 2)
}

Section 'Відхилити, додати нові й давні' {
    Check 'відхилено' ([int](M $prices 'Отклонить' @($task, (Ids (, $refs[3])))) -eq 1)
    $added = AddKind $prices $task 'Незаполненные'; Check 'відхилений сам не додається' (InState $task $refs[3] 'Отклонено') "додано нових: $added"
    Start-Sleep 2
    $added = AddKind $prices $task 'Устаревшие' 0; Check 'давні знайдено' ($added -ge $n - 1) "додано давніх: $added"
    Check 'відхилений серед давніх не додається' (InState $task $refs[3] 'Отклонено')
}

function Scenario([string]$mode, [int]$batch, [string]$title, [hashtable]$values, [scriptblock]$expect) {
    Section "$title ($mode)" {
        $t = Task "Режим $mode (тест)" $mode $batch $values
        Clear-Task $prices $t; [void](AddRefs $prices $t $refs); Work $t
        $s = State $t; Say ("      " + (StateText $s) + ' | ' + (P $s 'Остановка')); SayItem $t $refs[0]; . $expect
    }
}
$none = @{}
Scenario 'spread' 3 'Одна ціна надто далека' $none { Check 'її не враховано' ([decimal](P (PriceOf $t $refs[0]) 'Цена') -eq 1010) }
Scenario 'bad' 3 'Непридатні пропозиції' $none { Check 'ціни немає, причини є' ([decimal](P (PriceOf $t $refs[0]) 'Цена') -eq 0 -and [int](P $s 'СЗамечаниями') -eq $n)
    $o = M $prices 'Утвердить' @($t, (Ids (, $refs[0]))); Check 'порожню ціну не затвердити' ([int](P $o 'Ошибок') -eq 1) (Outcome $o) }
Scenario 'none' 3 'Нічого не знайдено' $none { Check 'усі із зауваженням' ([int](P $s 'СЗамечаниями') -eq $n) }
Scenario 'skip' 4 'Модель пропустила товар' $none { Check 'пропущені - з помилкою' ([int](P $s 'Ошибка') -eq [math]::Ceiling($n / 4) -and [int](P $s 'ВОчереди') -eq 0) }
Scenario 'batch' 5 'Пачку не розібрано: по одному' $none { Check 'усі на перевірці' ([int](P $s 'НаПроверке') -eq $n) }
Scenario 'reject-all' 4 'Відхилено все' $none { Check "п'ять помилок і зупинка" ([int](P $s 'Ошибка') -eq 5 -and [string](P $s 'Остановка') -ne '') }
Scenario 'key' 4 'Невірний ключ' $none { Check 'зупинка без помилок товарів' ([int](P $s 'Ошибка') -eq 0 -and [int](P $s 'ВОчереди') -eq $n -and [string](P $s 'Остановка') -like '*401*') }

Section 'Медіана, порядок сайтів, наша ціна' {
    $refs2 = $refs[0..2]
    $t = Task 'Медіана (тест)' 'ok' 1 @{ 'Способ' = (ValueOf 'mcp1c_СпособыЦен' 'Медиана'); 'ЗапросЦен' = $ownQuery }
    Clear-Task $prices $t; [void](AddRefs $prices $t $refs2); Work $t
    $p = PriceOf $t $refs[0]; Check 'медіана' ([decimal](P $p 'Цена') -eq 1060.5) ([string](M (Module 'mcp1c_ПравилаЦен') 'ПояснениеЦены' (, $p)))
    $with = 0; foreach ($r in $refs2) { if ([decimal](P (PriceOf $t $r) 'НашаЦена') -gt 0) { $with++ } }
    Say "      з нашою ціною: $with з $($refs2.Count)"
    $t = Task 'Порядок (тест)' 'ok' 1 @{ 'Способ' = (ValueOf 'mcp1c_СпособыЦен' 'ПорядокСайтов') }
    $o = M $t 'ПолучитьОбъект' @(); Fill-Table (P $o 'Сайты') @(@{ 'Сайт' = 'al-style.kz' }, @{ 'Сайт' = 'shop.kz' }); $t = Save $o 'Порядок (тест)'
    Clear-Task $prices $t; [void](AddRefs $prices $t $refs2); Work $t
    Check 'перший сайт зі списку' ([string](P (PriceOf $t $refs[0]) 'Сайт') -eq 'al-style.kz')
}

Section 'Справжні сторінки' {
    $t = Task 'Сторінки (тест)' 'pages' 1 @{ 'ПроверятьСтраницы' = $true }
    Clear-Task $prices $t; [void](AddRefs $prices $t $refs[0..0]); Work $t; SayItem $t $refs[0]
    $offers = Items (P (ItemData $t $refs[0]) 'Предложения')
    $notes = ($offers | ForEach-Object { [string](P $_ 'Примечание') }) -join ' ; '
    Check 'немає сторінки - не враховано, ціни не видно - без підтвердження' ($notes -like '*404*' -and $notes -like '*не видно*') $notes
    foreach ($u in 'http://localhost:8391/v1', 'http://192.168.0.1/', 'http://server/x') { $x = M $web 'ПрочитатьСтраницу' @($u, 5); Check "не відкривається $u" ([int](P $x 'Код') -eq 0 -and [string](P $x 'Ошибка') -like '*поза інтернетом*') (P $x 'Ошибка') }
    if ($PagesFile) {
        foreach ($line in [IO.File]::ReadAllLines($PagesFile, [Text.Encoding]::UTF8)) {
            $u, $v, $cur = $line.Trim() -split '\|'; if (-not $u) { continue }
            $sw = [Diagnostics.Stopwatch]::StartNew(); $x = M $web 'ПрочитатьСтраницу' @([string]$u, 15); $ms = $sw.ElapsedMilliseconds; $sw.Restart()
            $text = [string](P $x 'Текст'); $i = M $pages 'СведенияСтраницы' @($text, [double]$v, [string]$cur)
            Say ("      HTTP {0} {1} | {2} симв. | {3} + {4} мс | видно {5} | розмітка {6} | наявність {7} | {8}" -f (P $x 'Код'), (P $x 'Ошибка'), $text.Length, $ms, $sw.ElapsedMilliseconds, (P $i 'Видна'), (P $i 'Цена'), (P $i 'Наличие'), $u)
        }
    }
}

Section 'Код документа' {
    $t = Task 'Документ (тест)' 'ok' 5; Clear-Task $prices $t
    Check 'товари в черзі' ([int](M $prices 'ДобавитьВОчередь' @('Документ (тест)', (NewArray $refs))) -eq $n)
    $e = [string](M $prices 'НачатьПоиск' @('Документ (тест)')); Check 'пошук запущено' ($e -eq '') $e
    for ($i = 0; $i -lt 20; $i++) { Start-Sleep 2; $s = State $t; if ([int](P $s 'НаПроверке') -eq $n) { break } }
    Say ("      у фоні: " + (StateText $s) + ' обробників ' + (P $s 'Обработчиков') + ' | ' + (P $s 'Остановка'))
}

Section 'Прибрати' {
    Clear-Task $prices $task
    foreach ($reg in 'mcp1c_ОчередьЭлементов', 'mcp1c_ЦеныЭлементов', 'mcp1c_ЦеныПредложения', 'mcp1c_ЦеныИстория') {
        $left = [int](Scalar "ВЫБРАТЬ КОЛИЧЕСТВО(*) КАК Итог ИЗ РегистрСведений.$reg КАК Тбл ГДЕ Тбл.Задание = &Зад" @{ 'Зад' = $task }); Check "$reg порожній" ($left -eq 0) "$left"
    }
}
Finish
