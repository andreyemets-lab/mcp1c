"""Отримувач звітів контролера (ТЗ п. 9.8): чат Telegram і розклад, перевірки з порогами, вигляд звіту, перегляд."""
from formxml import Attr, Button, Command, Field, Form, Group, Label, Page, Pages, Table

PATH = "Catalogs/mcp1c_ПолучателиКонтроля/Forms/ФормаЭлемента/Form.form"

DAYS = [("Понедельник", "Пн"), ("Вторник", "Вт"), ("Среда", "Ср"), ("Четверг", "Чт"), ("Пятница", "Пт"),
        ("Суббота", "Сб"), ("Воскресенье", "Нд")]


def obj(name: str, **kwargs) -> Field:
    return Field(name, "Объект." + name, **kwargs)


def check(name: str, title: str | None = None, **kwargs) -> Field:
    return Field(name, "Объект." + name, type="CheckBoxField", title=title, title_location="Right", **kwargs)


def ts(table: str, name: str, title: str | None = None, **kwargs) -> Field:
    return Field(table + name, f"Объект.{table}.{name}", title=title, **kwargs)


FORM = Form(
    kind="object",
    events={
        "OnCreateAtServer": "ПриСозданииНаСервере",
        "AfterWriteAtServer": "ПослеЗаписиНаСервере",
        "OnClose": "ПриЗакрытии",
    },
    items=[
        Group(
            "ГруппаШапка",
            Field("Наименование", "Объект.Description", title="Отримувач", hstretch=True,
                  input_hint="наприклад «Головний бухгалтер» або «Група обліку»"),
            check("Включен"),
            group="Horizontal",
        ),
        Label("ДекорацияСостояние", "", hstretch=True),
        Group(
            "ГруппаПредупреждение",
            Label("ДекорацияПредупреждение", "", hstretch=True, color="SpecialTextColor"),
            Button("КнопкаНастройкиКонтроля", "ОткрытьНастройки", type="Hyperlink"),
            group="Horizontal",
            visible=False,
        ),
        Pages(
            "Страницы",
            Page(
                "СтраницаРасписание", "Чат і розклад",
                Group(
                    "ГруппаЧат",
                    Group(
                        "ГруппаЧатПоля",
                        obj("НазваниеЧата", title="Чат", hstretch=True, input_hint="заповниться після під'єднання"),
                        obj("Чат", title="Ідентифікатор", width=18),
                        obj("ТемаЧата", width=8, tooltip="Ідентифікатор теми в групі з темами; 0 - загальна стрічка"),
                        group="Horizontal",
                    ),
                    Group(
                        "ГруппаЧатКоманды",
                        Button("КнопкаПодключитьЧат", "ПодключитьЧат"),
                        Button("КнопкаПробное", "ОтправитьПробное"),
                        check("БезЗвука"),
                        group="Horizontal",
                    ),
                    Group(
                        "ГруппаПодключение",
                        Label("ДекорацияПодключение", "Надішліть посилання отримувачу. Людина відкриває перше й натискає "
                              "«Start»; для групи відкрийте друге й виберіть групу - бот додасться до неї сам. Потім "
                              "натисніть «Перевірити».", hstretch=True),
                        Field("СсылкаЧеловеку", "СсылкаЧеловеку", title="Для людини", read_only=True, hstretch=True),
                        Field("СсылкаГруппе", "СсылкаГруппе", title="Для групи", read_only=True, hstretch=True),
                        Field("КомандаКода", "КомандаКода", title="Або команда в групі", read_only=True, hstretch=True),
                        Button("КнопкаПроверитьПодключение", "ПроверитьПодключение"),
                        title="Під'єднання чату", show_title=True, representation="NormalSeparation", visible=False,
                    ),
                    title="Чат Telegram", show_title=True, representation="WeakSeparation",
                ),
                Group(
                    "ГруппаРасписание",
                    Group(
                        "ГруппаДни",
                        obj("ВремяОтправки", title="О котрій", width=6, format="ДФ=HH:mm", edit_format="ДФ=HH:mm"),
                        *[check(name, title) for name, title in DAYS],
                        group="Horizontal",
                    ),
                    obj("УсловиеОтправки", width=26),
                    title="Коли надсилати", show_title=True, representation="WeakSeparation",
                ),
            ),
            Page(
                "СтраницаПроверки", "Перевірки",
                obj("Клиент", hstretch=True, events={"OnChange": "КлиентПриИзменении"}),
                Group(
                    "ГруппаПериод",
                    obj("Период", hstretch=True, events={"OnChange": "ПериодПриИзменении"}),
                    obj("ДеньЗакрытия", width=4),
                    group="Horizontal",
                ),
                Table(
                    "Проверки", "Объект.Проверки",
                    ts("Проверки", "Инструмент", "Перевірка", width=40, choice_button=True,
                       events={"StartChoice": "ПроверкиИнструментНачалоВыбора"}),
                    ts("Проверки", "ПорогКоличества", "Проблема від кількості", width=12),
                    ts("Проверки", "ПорогСуммы", "або від суми", width=12),
                    title="Перевірки (порожньо - усі перевірки профілю клієнта)", title_location="Top",
                    change_row_set=True, change_row_order=True, auto_fill=True, height_rows=6,
                    buttons=[Button("ПроверкиЗаполнить", "ЗаполнитьПроверки")],
                ),
                Table(
                    "Отборы", "Объект.Отборы",
                    ts("Отборы", "Представление", "Значення", read_only=True),
                    ts("Отборы", "ТипЗначения", "Довідник", read_only=True, width=24),
                    title="Окремо за організаціями чи іншими значеннями (порожньо - уся база)", title_location="Top",
                    change_row_set=True, change_row_order=True, height_rows=3,
                    buttons=[
                        Button("ОтборыДобавить", "ДобавитьОтбор", representation="PictureAndText"),
                        Button("ОтборыУдалить", "Form.Item.Отборы.StandardCommand.Delete"),
                        Button("ОтборыВверх", "Form.Item.Отборы.StandardCommand.MoveUp"),
                        Button("ОтборыВниз", "Form.Item.Отборы.StandardCommand.MoveDown"),
                    ],
                ),
            ),
            Page(
                "СтраницаВид", "Вигляд звіту",
                obj("СтрокНаПроверку", width=4, min_value=0, max_value=20,
                    tooltip="Скільки нових рядків показувати в повідомленні під кожною перевіркою; 0 - лише підсумки"),
                check("ФайлСПеречнем"),
                check("Пояснение", events={"OnChange": "ПояснениеПриИзменении"}),
                Group(
                    "ГруппаПояснение",
                    obj("Провайдер", hstretch=True),
                    obj("Указания", title_location="Top", multiline=True, height=3, hstretch=True, vstretch=False,
                        input_hint="наприклад: найважливіше - дебіторка понад 100 тис. грн і ПДВ до 15 числа"),
                ),
                obj("Комментарий", title_location="Top", multiline=True, height=3, hstretch=True, vstretch=False),
            ),
            Page(
                "СтраницаПросмотр", "Перегляд",
                Group(
                    "ГруппаПросмотрКоманды",
                    Button("КнопкаПоказать", "ПоказатьОтчет"),
                    Button("КнопкаОтправить", "ОтправитьСейчас"),
                    Label("ДекорацияХод", "", hstretch=True),
                    group="Horizontal",
                ),
                Field("Просмотр", "Просмотр", type="HTMLDocumentField", title_location="None", width=60, height=16,
                      hstretch=True, vstretch=True),
            ),
            representation="TabsOnTop",
        ),
    ],
    attributes=[
        Attr("Объект", "CatalogObject.mcp1c_ПолучателиКонтроля", main=True, saved=True),
        Attr("СсылкаЧеловеку", "String"),
        Attr("СсылкаГруппе", "String"),
        Attr("КомандаКода", "String"),
        Attr("КодПодключения", "String(20)"),
        Attr("Просмотр", "String"),
        Attr("Задание", "String(36)"),
        Attr("АдресОтчета", "String"),
        Attr("Отправляется", "Boolean"),
    ],
    commands=[
        Command("ОткрытьНастройки", "Налаштування контролера", "Бот Telegram, назва бази у звітах, стан розкладу"),
        Command("ПодключитьЧат", "Під'єднати чат", "Отримати посилання, за яким людина чи група під'єднується до бота"),
        Command("ПроверитьПодключение", "Перевірити", "Знайти чат, у якому відкрили посилання"),
        Command("ОтправитьПробное", "Пробне повідомлення", "Надіслати в чат коротке повідомлення без перевірок"),
        Command("ЗаполнитьПроверки", "Усі перевірки профілю", "Додати в таблицю всі перевірки, які дає профіль клієнта"),
        Command("ДобавитьОтбор", "Додати", "Вибрати організацію чи інше значення, за яким звіт ділиться на частини",
                picture="StdPicture.CreateListItem"),
        Command("ПоказатьОтчет", "Переглянути звіт", "Виконати перевірки й показати звіт, не надсилаючи його"),
        Command("ОтправитьСейчас", "Надіслати зараз", "Виконати перевірки й надіслати звіт отримувачу"),
    ],
)
