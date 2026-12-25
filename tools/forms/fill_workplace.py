"""Наповнення довідників (ТЗ п. 9.9): черга елементів завдання, хід підготовки, перевірка й затвердження текстів."""
from formxml import Attr, Button, Col, Command, Field, Form, Group, Label, Page, Pages, Param, Table

PATH = "CommonForms/mcp1c_НаполнениеДанных/Form.form"

SHOW = [("Все", "Усі"), ("НаПроверке", "На перевірці"), ("СЗамечаниями", "На перевірці, із зауваженнями"),
        ("ВОчереди", "У черзі"), ("Утверждено", "Затверджені"), ("Отклонено", "Відхилені"), ("Ошибка", "З помилками")]


def column(name: str, title: str, width: int, **kwargs) -> Field:
    return Field("Список" + name, "Список." + name, title=title, width=width, **kwargs)


FORM = Form(
    title="Наповнення довідників",
    events={
        "OnCreateAtServer": "ПриСозданииНаСервере",
        "OnOpen": "ПриОткрытии",
        "NotificationProcessing": "ОбработкаОповещения",
        "OnClose": "ПриЗакрытии",
    },
    auto_fill=False,
    buttons=[
        Button("ФормаДобавить", "Добавить", representation="Text"),
        Button("ФормаНачать", "Начать", representation="Text"),
        Button("ФормаОстановить", "Остановить", representation="Text", visible=False),
        Button("ФормаУтвердить", "Утвердить", representation="Text"),
        Button("ФормаУтвердитьБезЗамечаний", "УтвердитьБезЗамечаний", representation="Text"),
        Button("ФормаОтклонить", "Отклонить", representation="Text"),
        Button("ФормаПодготовитьЗаново", "ПодготовитьЗаново", representation="Text"),
        Button("ФормаВернутьНаПроверку", "ВернутьНаПроверку", representation="Text"),
        Button("ФормаУбрать", "Убрать", representation="Text"),
        Button("ФормаНастроить", "Настроить", representation="Text"),
        Button("ФормаОбновить", "Обновить", representation="Text"),
        Button("ФормаЗакрыть", "Form.StandardCommand.Close"),
    ],
    parameters=[Param("Задание", ["CatalogRef.mcp1c_ЗаданияНаполнения", "String"])],
    items=[
        Group(
            "ГруппаЗадание",
            Field("Задание", "Задание", title="Завдання", hstretch=True, events={"OnChange": "ЗаданиеПриИзменении"}),
            Field("Показывать", "Показывать", title="Показувати", width=24, list_choice=True, choice_list=SHOW,
                  events={"OnChange": "ПоказыватьПриИзменении"}),
            group="Horizontal",
        ),
        Label("ДекорацияСостояние", "", hstretch=True),
        Label("ДекорацияСообщение", "", hstretch=True),
        Group(
            "ГруппаРабота",
            Table(
                "Список", "Список",
                column("Представление", "Елемент", 26),
                column("Состояние", "Стан", 12),
                column("Замечаний", "Зауважень", 5),
                column("Ошибка", "Чому не готово", 18),
                column("Обновлено", "Змінено", 10),
                column("Правлено", "Виправлено", 6, type="CheckBoxField", user_visible=False),
                column("Указание", "Вказівка", 16, user_visible=False),
                column("Токенов", "Токенів", 7, user_visible=False),
                column("Пользователь", "Користувач", 14, user_visible=False),
                read_only=True, dynamic=True, command_bar=False, selection="MultiRow",
                events={"Selection": "СписокВыбор", "OnActivateRow": "СписокПриАктивизацииСтроки"},
            ),
            Group(
                "ГруппаЭлемент",
                # Без ширини напис займав би місце за довжиною тексту і звужував список.
                Label("ДекорацияЭлемент", "", width=50, hstretch=True, hyperlink=True,
                      events={"Click": "ДекорацияЭлементНажатие"}),
                Label("ДекорацияОшибка", "", width=50, hstretch=True, color="SpecialTextColor"),
                Table(
                    "Тексты", "Тексты",
                    Field("ТекстыНазвание", "Тексты.Название", title="Текст", read_only=True, width=16),
                    Field("ТекстыРеквизит", "Тексты.Реквизит", title="Реквізит", read_only=True, width=12),
                    Field("ТекстыЗамечания", "Тексты.Замечания", title="Зауваження", read_only=True, width=28),
                    height_rows=3, command_bar=False, vstretch=False,
                    events={"OnActivateRow": "ТекстыПриАктивизацииСтроки"},
                ),
                Pages(
                    "СтраницыТекста",
                    Page(
                        "СтраницаПравка", "Новий текст",
                        Field("НовыйТекст", "НовыйТекст", title_location="None", multiline=True, height=8, width=50,
                              hstretch=True, vstretch=True, events={"OnChange": "НовыйТекстПриИзменении"}),
                    ),
                    Page(
                        "СтраницаПросмотр", "Перегляд",
                        Field("ПросмотрНового", "ПросмотрНового", type="HTMLDocumentField", title_location="None", width=50,
                              height=8, hstretch=True, vstretch=True),
                    ),
                    Page(
                        "СтраницаТекущее", "Зараз у картці",
                        Field("ПросмотрТекущего", "ПросмотрТекущего", type="HTMLDocumentField", title_location="None",
                              width=50, height=8, hstretch=True, vstretch=True),
                    ),
                    Page(
                        "СтраницаДанные", "Дані елемента",
                        Field("ДанныеЭлемента", "ДанныеЭлемента", title_location="None", multiline=True, read_only=True,
                              height=8, width=50, hstretch=True, vstretch=True),
                    ),
                    representation="TabsOnTop",
                ),
                hstretch=True, vstretch=True,
            ),
            group="Horizontal", hstretch=True, vstretch=True,
        ),
    ],
    attributes=[
        Attr("Задание", "CatalogRef.mcp1c_ЗаданияНаполнения", title="Завдання"),
        Attr("Показывать", "String(20)", title="Показувати"),
        Attr("Список", "DynamicList", dynamic_list={
            "main_table": "InformationRegister.mcp1c_ОчередьЭлементов",
            "use_always": ["Идентификатор", "Состояние"], "order": ["Представление"]}),
        Attr("Тексты", "ValueTable", columns=[
            Col("Ключ", "String(10)"),
            Col("Название", "String(100)"),
            Col("Реквизит", "String(255)"),
            Col("ЭтоHTML", "Boolean"),
            Col("Новое", "String"),
            Col("Замечания", "String(1000)"),
            Col("СтраницаНового", "String"),
            Col("СтраницаТекущего", "String"),
        ]),
        Attr("НовыйТекст", "String", title="Новий текст"),
        Attr("ПросмотрНового", "String"),
        Attr("ПросмотрТекущего", "String"),
        Attr("ДанныеЭлемента", "String"),
        Attr("ТекущийИдентификатор", "String(36)"),
        Attr("ТекущееСостояние", "EnumRef.mcp1c_СостоянияЭлементов"),
        Attr("КлючТекста", "String(10)"),
        Attr("ФоновоеЗадание", "UUID"),
        Attr("АдресИтога", "String"),
        Attr("ПрежнееСостояние", "String"),
    ],
    commands=[
        Command("Добавить", "Додати...", "Додати елементи довідника в чергу"),
        Command("Начать", "Підготувати тексти", "Надіслати елементи з черги моделі. Підготовка триває і після закриття форми"),
        Command("Остановить", "Зупинити", "Зупинити підготовку: елементи, на які модель не відповіла, повернуться в чергу"),
        Command("Утвердить", "Затвердити", "Записати тексти виділених елементів у довідник: з вашими правами й перевірками"),
        Command("УтвердитьБезЗамечаний", "Затвердити всі без зауважень",
                "Записати в довідник усі тексти, які на перевірці й не мають зауважень"),
        Command("Отклонить", "Відхилити", "Не записувати тексти виділених елементів і не готувати їх автоматично знову"),
        Command("ПодготовитьЗаново", "Підготувати знову...", "Попросити модель скласти тексти виділених елементів ще раз"),
        Command("ВернутьНаПроверку", "Повернути на перевірку",
                "Повернути виділені елементи на перевірку: у довідник запишеться те, що було до затвердження"),
        Command("Убрать", "Прибрати зі списку", "Прибрати виділені елементи разом із текстами; довідник не змінюється"),
        Command("Настроить", "Налаштувати завдання", "Поля, тексти, вказівки й модель завдання"),
        Command("Обновить", "Оновити", "Оновити список і стан підготовки"),
    ],
)
