<#
Наповнення довідників (docs/content.md): перевірка на КОПІЇ бази через зовнішнє з'єднання з макетом моделі.

  python tools\model_stub.py
  powershell -ExecutionPolicy Bypass -File tests\platform\content.ps1 -Connection 'File="C:\Bases\Copy";Usr="Адміністратор";Pwd="";'

Створює завдання й провайдерів з позначкою «(тест)» і міняє реквізит -Target кількох елементів. Прибирає за собою
clean.ps1; змінені елементи лишаються. Підсумок - останній рядок журналу.
#>
param([Parameter(Mandatory = $true)] [string]$Connection, [string]$Stub = 'http://localhost:8391/v1',
    [string]$Object = 'Справочник.Номенклатура', [string]$Target = 'Описание', [string]$Log = '', [int]$Count = 12)
. "$PSScriptRoot\common.ps1"
$fill = Module 'mcp1c_Наполнение'
$html = ValueOf 'mcp1c_ФорматыНаполнения' 'HTML'
$sources = 'Наименование', 'Артикул', 'ВидНоменклатуры'
$results = @(
    [ordered]@{ 'Название' = 'Опис українською'; 'Реквизит' = $Target; 'Язык' = 'українська'; 'Формат' = $html; 'МаксимумДлины' = 1500 },
    [ordered]@{ 'Название' = 'Назва англійською'; 'Язык' = 'англійська'; 'ПереводПоля' = 'Наименование'; 'МаксимумДлины' = 200 }
)
function TaskObject([string]$name, [string]$mode, [int]$batch, $fields, $texts) {
    $o = Edit 'mcp1c_ЗаданияНаполнения' $name
    $o.Объект = $Object; S1 $o 'Провайдер' (Provider $mode); $o.ЭлементовВЗапросе = $batch; $o.Потоков = 1; $o.Инструкции = 'Коротко.'
    Fill-Table (P $o 'Источники') ($fields | ForEach-Object { @{ 'Поле' = $_ } })
    if ([int](M (P $o 'Результаты') 'Количество' @()) -eq 0) { Fill-Table (P $o 'Результаты') $texts }
    , $o
}
function Task([string]$name, [string]$mode, [int]$batch) { , (Save (TaskObject $name $mode $batch $sources $results) $name) }
function Value($ref, [string]$name) { [string](P (M $ref 'ПолучитьОбъект' @()) $name) }
function ItemData($task, $ref) { , (M $fill 'ДанныеЭлемента' @($task, (Id $ref))) }
function TextOf($data, [string]$name) { foreach ($t in (Items (P $data 'Тексты'))) { if ([string](P $t 'Название') -eq $name) { return , $t } } }

$refs = FirstRefs $Object $Count
$n = $refs.Count
Say "Елементів для перевірки: $n"

Section 'Перевірка картки завдання' {
    $o = TaskObject 'Помилки (тест)' 'ok' 1 @('Наименование', 'НемаєТакогоПоля', 'Наименование') @(
        [ordered]@{ 'Название' = 'А'; 'Реквизит' = 'ВидНоменклатуры' }, [ordered]@{ 'Название' = 'А'; 'Реквизит' = 'НемаєРеквізиту' },
        [ordered]@{ 'Название' = 'Б'; 'ПереводПоля' = 'Артикул' })
    [void](Messages); $ok = M $o 'ПроверитьЗаполнение' @(); $m = Messages
    Check 'помилкове завдання відхилено' (-not $ok) $m
    foreach ($p in 'НемаєТакогоПоля', 'вже є', 'типу рядок', 'НемаєРеквізиту', 'така назва', 'додайте в таблицю') { Check "повідомлення: $p" ($m -like "*$p*") }
}

$task = $null
Section 'Правильні тексти, пачка' {
    $script:task = Task 'Описи (тест)' 'ok' 5
    Clear-Task $fill $task
    Say (M $fill 'ПримерЗапроса' (, $task))
    $added = AddRefs $fill $task $refs
    Check 'додано в чергу' ($added -eq $n) (StateText (State $task))
    Check 'повторне додавання нічого не додає' ((AddRefs $fill $task $refs) -eq 0)
    Work $task; $s = State $task
    Check 'усі на перевірці' ([int](P $s 'НаПроверке') -eq $n) ((StateText $s) + ' | ' + (P $s 'Остановка'))
    Check 'токени враховано' ([int](P $s 'Токенов') -gt 0)
    foreach ($r in $refs[0..2]) { $d = ItemData $task $r; foreach ($t in (Items (P $d 'Тексты'))) { Say ("      " + (P $t 'Название') + ' [' + (P $t 'Замечания') + '] ' + (P $t 'Новое')) } }
}

Section 'Правка, затвердження, відкат' {
    $r = $refs[0]; $before = Value $r $Target
    $d = ItemData $task $r; $key = [string](P (TextOf $d 'Опис українською') 'Ключ')
    $e = M $fill 'ИсправитьТекст' @($task, (Id $r), $key, '<p>Опис 77777<script>alert(1)</script></p>')
    Check 'правку приведено до HTML' ([string](P $e 'Текст') -eq '<p>Опис 77777</p>') (P $e 'Текст')
    Check 'зауваження до правки' ([string](P $e 'Замечания') -like '*77777*') (P $e 'Замечания')
    $e = M $fill 'ИсправитьТекст' @($task, (Id $r), $key, '<p>Опис із правкою</p>')
    Check 'правка без зауважень' ([string](P $e 'Замечания') -eq '') (P $e 'Замечания')
    $o = M $fill 'Утвердить' @($task, (Ids $refs[0..1]))
    Check 'затверджено два' ([int](P $o 'Готово') -eq 2) (Outcome $o)
    Check 'опис записано в картку' ((Value $r $Target) -eq '<p>Опис із правкою</p>') (Value $r $Target)
    $rows = Scalar 'ВЫБРАТЬ КОЛИЧЕСТВО(*) КАК Итог ИЗ РегистрСведений.mcp1c_ЖурналИзменений КАК Тбл ГДЕ Тбл.Задание = &Зад И Тбл.Идентификатор = &Ид' @{ 'Зад' = $task; 'Ид' = (Id $r) }
    Check 'запис у журналі змін' ([int]$rows -gt 0) "$rows"
    $t = M $fill 'УтвержденныеТексты' @('Описи (тест)', (NewArray $refs))
    Check 'затверджені тексти для обміну' ([int](M $t 'Количество' @()) -eq 2) ([string](M (M $t 'Получить' (, $r)) 'Получить' @('Назва англійською')))
    $o = M $fill 'ВернутьНаПроверку' @($task, (Ids (, $r)))
    Check 'повернуто на перевірку' ([int](P $o 'Готово') -eq 1) (Outcome $o)
    Check 'попереднє значення повернулося' ((Value $r $Target).Trim() -eq $before.Trim())
    Check 'після повернення тексту для обміну немає' ([int](M (M $fill 'УтвержденныеТексты' @($task, (NewArray $refs))) 'Количество' @()) -eq 1)
}

Section 'Реквізит змінили після підготовки' {
    $r = $refs[2]; $manual = "Змінено вручну (тест) $(Get-Date -Format HHmmss)"
    $o = M $r 'ПолучитьОбъект' @(); S1 $o $Target $manual; M $o 'Записать' @() | Out-Null
    $x = M $fill 'Утвердить' @($task, (Ids (, $r)))
    Check 'застарілий елемент не записано' ([int](P $x 'Ошибок') -eq 1) (Outcome $x)
    Check 'ручне значення лишилося' ((Value $r $Target) -eq $manual)
    [void](ItemData $task $r)
    $x = M $fill 'Утвердить' @($task, (Ids (, $r)))
    Check 'після перегляду затверджується' ([int](P $x 'Готово') -eq 1) (Outcome $x)
}

Section 'Відхилити, підготувати знову, змінені й порожні' {
    Check 'відхилено' ([int](M $fill 'Отклонить' @($task, (Ids (, $refs[3])))) -eq 1)
    Check 'знову в чергу з вказівкою' ([int](M $fill 'ПодготовитьЗаново' @($task, (Ids (, $refs[4])), 'Вказівка перевірки 55')) -eq 1)
    Work $task
    $d = ItemData $task $refs[4]; Check 'вказівку збережено' ([string](P $d 'Указание') -like '*55*') (P (TextOf $d 'Опис українською') 'Новое')
    $added = AddKind $fill $task 'Незаполненные'
    Check 'відхилений сам не додається' (InState $task $refs[3] 'Отклонено') "додано порожніх: $added"
    $o = M $refs[1] 'ПолучитьОбъект' @(); $o.Артикул = 'Т' + (Get-Random -Maximum 99999); M $o 'Записать' @() | Out-Null
    $added = AddKind $fill $task 'Измененные'; Check 'змінений елемент знайдено' ($added -ge 1) "додано змінених: $added"
}

function Scenario([string]$mode, [int]$batch, [string]$title, [scriptblock]$expect) {
    Section "$title ($mode)" {
        $t = Task "Режим $mode (тест)" $mode $batch
        Clear-Task $fill $t; [void](AddRefs $fill $t $refs); Work $t
        $s = State $t; Say ("      " + (StateText $s) + ' | ' + (P $s 'Остановка')); . $expect
    }
}
Scenario 'numbers' 3 'Модель виправила за зауваженням' { Check 'зауважень немає' ([int](P $s 'НаПроверке') -eq $n -and [int](P $s 'СЗамечаниями') -eq 0) }
Scenario 'stubborn' 3 'Модель не виправила' {
    Check 'усі із зауваженнями' ([int](P $s 'СЗамечаниями') -eq $n)
    Check 'без зауважень нічого затверджувати' ([int](M (M $queue 'ЭлементыБезЗамечаний' (, $t)) 'Количество' @()) -eq 0)
}
Scenario 'markup' 1 'Небезпечна розмітка' {
    $x = [string](P (TextOf (ItemData $t $refs[0]) 'Опис українською') 'Новое')
    Check 'сценаріїв і чужих посилань немає' ($x -notmatch 'script|onclick|href|```') $x
    Check 'теги закрито' (([regex]::Matches($x, '<li>').Count) -eq ([regex]::Matches($x, '</li>').Count))
}
Scenario 'batch' 5 'Пачку не розібрано: по одному' { Check 'усі на перевірці' ([int](P $s 'НаПроверке') -eq $n) }
Scenario 'skip' 4 'Модель пропустила елемент' { Check 'пропущені - з помилкою' ([int](P $s 'Ошибка') -eq [math]::Ceiling($n / 4) -and [int](P $s 'ВОчереди') -eq 0) }
Scenario 'reject' 4 'Пачку відхилено: по одному' { Check 'усі на перевірці' ([int](P $s 'НаПроверке') -eq $n) }
Scenario 'reject-all' 4 'Відхилено все' { Check "п'ять помилок і зупинка" ([int](P $s 'Ошибка') -eq 5 -and [int](P $s 'ВОчереди') -eq ($n - 5) -and [string](P $s 'Остановка') -ne '') }
Scenario 'key' 4 'Невірний ключ' { Check 'зупинка без помилок елементів' ([int](P $s 'Ошибка') -eq 0 -and [int](P $s 'ВОчереди') -eq $n -and [string](P $s 'Остановка') -like '*401*') }
Section 'Модель не приймає рівня міркувань (no-effort)' {
    $o = TaskObject 'Міркування (тест)' 'no-effort' 4 $sources $results; $o.УровеньРазмышлений = 'low'; $t = Save $o 'Міркування (тест)'
    Clear-Task $fill $t; [void](AddRefs $fill $t $refs[0..2]); Work $t
    $s = State $t; Check 'запит повторено без рівня міркувань' ([int](P $s 'НаПроверке') -eq 3) ((StateText $s) + ' | ' + (P $s 'Остановка'))
}
Scenario 'busy' 4 'Провайдер перевантажений' { Check 'зупинка після повторів' ([int](P $s 'Ошибка') -eq 0 -and [int](P $s 'ВОчереди') -eq $n -and [string](P $s 'Остановка') -ne '') }
Section 'Видалити завдання' { Check-Delete $task 'mcp1c_ОчередьЭлементов', 'mcp1c_НаполнениеЗначения' }
Finish
