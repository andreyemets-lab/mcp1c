"""Чат з AI (ТЗ п. 9.4, 9.6): провайдер моделі, переписка, повідомлення; відповідь готує фонове завдання. Запропоновані
моделлю зміни даних - таблиця «було - стане», яку записує користувач."""
from formxml import Attr, Button, Col, Command, Field, Form, Group, Label, Table

PATH = "CommonForms/mcp1c_ЧатAI/Form.form"


def change(name: str, title: str, width: int) -> Field:
    return Field("Изменения" + name, f"Изменения.{name}", title=title, read_only=True, width=width)


FORM = Form(
    title="Чат з AI",
    events={"OnCreateAtServer": "ПриСозданииНаСервере", "BeforeClose": "ПередЗакрытием", "OnClose": "ПриЗакрытии"},
    auto_fill=False,
    buttons=[
        Button("ФормаНоваяБеседа", "НоваяБеседа"),
        Button("ФормаОткатитьИзменения", "ОткатитьИзменения", visible=False),
        Button("ФормаЗакрыть", "Form.StandardCommand.Close"),
    ],
    items=[
        Group(
            "ГруппаПровайдер",
            Field("Провайдер", "Провайдер", title="Модель", list_choice=True, hstretch=True,
                  events={"OnChange": "ПровайдерПриИзменении"}),
            Field("ИскатьВИнтернете", "ИскатьВИнтернете", type="CheckBoxField", title="Шукати в інтернеті",
                  title_location="Right", visible=False,
                  tooltip="Модель зможе шукати на сайтах те, чого немає в базі, наприклад вагу товару. Пошук виконує "
                          "провайдер моделі й бере за нього окрему плату"),
            Label("ДекорацияКлиент", "", hstretch=True),
            group="Horizontal",
        ),
        Label("ДекорацияВнешняяМодель", "", hstretch=True, color="SpecialTextColor"),
        Label("ДекорацияСвояМодель", "", hstretch=True),
        Field("СтраницаПереписки", "СтраницаПереписки", type="HTMLDocumentField", title_location="None", width=60,
              height=8, hstretch=True, vstretch=True, events={"OnClick": "СтраницаПерепискиПриНажатии"}),
        Group(
            "ГруппаИзменения",
            Table(
                "Изменения", "Изменения",
                Field("ИзмененияПометка", "Изменения.Пометка", type="CheckBoxField", title=" "),
                change("Элемент", "Елемент", 30),
                change("ЗаголовокПоля", "Поле", 18),
                change("Было", "Було", 16),
                change("Стало", "Стане", 16),
                change("Источник", "Звідки", 24),
                change("Состояние", "Стан", 20),
                height_rows=5,
                buttons=[
                    Button("ИзмененияЗаписать", "ЗаписатьИзменения", representation="Text"),
                    Button("ИзмененияОтклонить", "ОтклонитьИзменения"),
                    Button("ИзмененияПометитьВсе", "ПометитьВсеИзменения"),
                    Button("ИзмененияСнятьПометки", "СнятьПометкиИзменений"),
                ],
                events={"Selection": "ИзмененияВыбор"},
            ),
            title="Запропоновані зміни", show_title=True, representation="NormalSeparation", visible=False,
            hstretch=True, vstretch=True,
        ),
        Group(
            "ГруппаСообщение",
            Field("Сообщение", "Сообщение", title_location="None", multiline=True, height=3, hstretch=True,
                  vstretch=False, input_hint="Запитайте про дані бази: залишки, продажі, борги, документи..."),
            Group(
                "ГруппаКнопки",
                Button("КнопкаОтправить", "Отправить", default=True, width=12),
                Button("КнопкаОтменить", "Отменить", visible=False, width=12),
            ),
            group="Horizontal",
        ),
        Label("ДекорацияСостояние", "", hstretch=True),
    ],
    attributes=[
        Attr("Провайдер", "CatalogRef.mcp1c_ПровайдерыAI", title="Модель"),
        Attr("ИскатьВИнтернете", "Boolean", title="Шукати в інтернеті"),
        Attr("Переписка", "String"),
        Attr("СтраницаПереписки", "String", title="Переписка"),
        Attr("Сообщение", "String", title="Повідомлення"),
        Attr("Изменения", "ValueTable", columns=[
            Col("Пометка", "Boolean"),
            Col("Номер", "Number(10,0)"),
            Col("Элемент", "String(255)"),
            Col("ЗаголовокПоля", "String(255)"),
            Col("Было", "String"),
            Col("Стало", "String"),
            Col("Источник", "String(500)"),
            Col("Состояние", "String(1000)"),
            Col("Адрес", "String(500)"),
        ]),
        Attr("ИсторияJSON", "String"),
        Attr("Задание", "UUID"),
        Attr("АдресРезультата", "String"),
        Attr("ТокеновВсего", "Number(15,0)"),
        Attr("ТокеновИзКэша", "Number(15,0)"),
        Attr("ВнешниеПровайдеры", "ValueList"),
        Attr("ПровайдерыСПоиском", "ValueList"),
        Attr("АдресИзменений", "String"),
        Attr("АдресОчереди", "String"),
        Attr("ПоследнийНомер", "Number(10,0)"),
        Attr("ИдетЗапись", "Boolean"),
        Attr("ЭтоОткат", "Boolean"),
        Attr("ИдентификаторПакета", "String(36)"),
        Attr("МоментПакета", "Date"),
        Attr("Записано", "Number(10,0)"),
        Attr("ОшибкиЗаписи", "ValueList"),
        Attr("ДляМоделиЗаписано", "Number(10,0)"),
        Attr("ДляМоделиОтклонено", "Number(10,0)"),
        Attr("ДляМоделиОтменено", "Number(10,0)"),
        Attr("ДляМоделиОшибки", "ValueList"),
        Attr("ЗакрытьБезВопроса", "Boolean"),
    ],
    commands=[
        Command("Отправить", "Надіслати", "Надіслати повідомлення моделі (Ctrl+Enter)"),
        Command("Отменить", "Скасувати", "Скасувати підготовку відповіді"),
        Command("НоваяБеседа", "Нова розмова", "Почати розмову спочатку: модель забуде попередні питання"),
        Command("ЗаписатьИзменения", "Записати позначені",
                "Записати позначені зміни в базу: з вашими правами й перевірками, як із форми елемента"),
        Command("ОтклонитьИзменения", "Відхилити",
                "Прибрати з таблиці всі зміни, які ще не записано: у базі нічого не зміниться"),
        Command("ПометитьВсеИзменения", "Позначити всі", "Позначити всі зміни", picture="StdPicture.CheckAll"),
        Command("СнятьПометкиИзменений", "Зняти позначки", "Зняти позначки з усіх змін",
                picture="StdPicture.UncheckAll"),
        Command("ОткатитьИзменения", "Відкотити зміни", "Повернути значення, які були до вашого останнього запису з чату"),
    ],
)
