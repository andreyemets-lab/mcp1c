"""Завдання пошуку цін (ТЗ п. 9.10): що отримує модель, де шукати, яку ціну брати, наша ціна, параметри запиту."""
from formxml import Attr, Button, Command, Field, Form, Group, Label, Page, Pages, Table

PATH = "Catalogs/mcp1c_ЗаданияЦен/Forms/ФормаЭлемента/Form.form"

EFFORTS = [("", "Як у моделі"), ("none", "Без міркувань"), ("low", "Невеликі"), ("medium", "Середні"), ("high", "Глибокі")]


def obj(name: str, **kwargs) -> Field:
    return Field(name, "Объект." + name, **kwargs)


def check(name: str) -> Field:
    return obj(name, type="CheckBoxField", title_location="Right")


def ts(table: str, name: str, **kwargs) -> Field:
    return Field(table + name, f"Объект.{table}.{name}", **kwargs)


FORM = Form(
    kind="object",
    events={
        "OnCreateAtServer": "ПриСозданииНаСервере",
        "AfterWriteAtServer": "ПослеЗаписиНаСервере",
        "AfterWrite": "ПослеЗаписи",
    },
    items=[
        Group(
            "ГруппаШапка",
            Field("Наименование", "Объект.Description", title="Завдання", hstretch=True,
                  input_hint="наприклад «Ціни для сайту»"),
            Button("КнопкаЭлементы", "ОткрытьЭлементы"),
            group="Horizontal",
        ),
        Group(
            "ГруппаСправочник",
            obj("Объект", hstretch=True, choice_button=True, input_hint="почніть вводити назву довідника",
                events={"AutoComplete": "ОбъектАвтоПодбор", "StartChoice": "ОбъектНачалоВыбора",
                        "TextEditEnd": "ОбъектОкончаниеВводаТекста", "OnChange": "ОбъектПриИзменении"}),
            obj("Провайдер", hstretch=True, events={"OnChange": "ПровайдерПриИзменении"}),
            group="Horizontal",
        ),
        Label("ДекорацияВнешний", "", hstretch=True),
        Pages(
            "Страницы",
            Page(
                "СтраницаПоля", "Що шукати",
                Table(
                    "Источники", "Объект.Источники",
                    ts("Источники", "Поле", width=34, choice_button=True,
                       events={"StartChoice": "ИсточникиПолеНачалоВыбора"}),
                    ts("Источники", "Название", width=30),
                    title="Що отримує модель", title_location="Top", change_row_set=True, change_row_order=True,
                    auto_fill=True, height_rows=6,
                    buttons=[Button("ИсточникиПодобрать", "ПодобратьИсточники")],
                ),
                obj("Инструкции", title_location="Top", multiline=True, height=5, hstretch=True, vstretch=True,
                    input_hint="Що ще врахувати: наприклад «ціни лише для чорного кольору, якщо колір не вказано»"),
            ),
            Page(
                "СтраницаСайты", "Де шукати",
                Group(
                    "ГруппаСтрана",
                    obj("Страна", width=24, input_hint="Україна"),
                    obj("Валюта", width=8, drop_list_button=True),
                    group="Horizontal",
                ),
                Table(
                    "Сайты", "Объект.Сайты",
                    ts("Сайты", "Сайт", width=40),
                    title="Сайти за порядком важливості", title_location="Top", change_row_set=True,
                    change_row_order=True, auto_fill=True, height_rows=8,
                ),
                check("ТолькоСайты"),
                obj("ИсключенныеСайты", hstretch=True, input_hint="ваш сайт, olx.ua"),
            ),
            Page(
                "СтраницаВыбор", "Яку ціну брати",
                obj("Способ", width=24),
                check("ТолькоВНаличии"),
                check("ПроверятьСтраницы"),
                obj("МинимумПредложений", width=6, min_value=0, max_value=8),
                obj("ОтклонениеПредложений", width=6, min_value=0, max_value=999),
                obj("ОтклонениеЦены", width=6, min_value=0, max_value=999),
            ),
            Page(
                "СтраницаНашаЦена", "Наша ціна",
                Group(
                    "ГруппаЗапросЦен",
                    Button("КнопкаСоставить", "СоставитьЗапрос"),
                    Button("КнопкаПроверить", "ПроверитьЗапрос"),
                    Label("ДекорацияЗапросЦен", "Запит повертає колонки Ссылка і Цена (у валюті завдання), параметри - "
                          "&Ссылки і &Дата. Наша ціна потрібна лише для порівняння: моделі вона не надсилається.",
                          hstretch=True),
                    group="Horizontal",
                ),
                obj("ЗапросЦен", title_location="None", multiline=True, height=10, hstretch=True, vstretch=True),
                Field("ИтогЗапроса", "ИтогЗапроса", title="Перевірка", title_location="Top", multiline=True,
                      read_only=True, height=5, hstretch=True, vstretch=False),
            ),
            Page(
                "СтраницаМодель", "Модель",
                obj("УровеньРазмышлений", width=18, list_choice=True, choice_list=EFFORTS),
                obj("МаксимумПоисков", width=6, min_value=0, max_value=99),
                obj("ЭлементовВЗапросе", width=6, min_value=1, max_value=10),
                obj("Потоков", width=6, min_value=1, max_value=5),
                obj("Комментарий", title_location="Top", multiline=True, height=3, hstretch=True, vstretch=False),
            ),
            Page(
                "СтраницаЗапрос", "Запит до моделі",
                Group(
                    "ГруппаЗапрос",
                    Button("КнопкаПоказатьЗапрос", "ПоказатьЗапрос"),
                    Label("ДекорацияЗапрос", "Що саме отримає модель: інструкції та дані одного товару. Нічого не "
                          "надсилається.", hstretch=True),
                    group="Horizontal",
                ),
                Field("ТекстЗапроса", "ТекстЗапроса", title_location="None", multiline=True, read_only=True, height=14,
                      hstretch=True, vstretch=True),
            ),
            representation="TabsOnTop",
        ),
    ],
    attributes=[
        Attr("Объект", "CatalogObject.mcp1c_ЗаданияЦен", main=True, saved=True),
        Attr("ТекстЗапроса", "String"),
        Attr("ИтогЗапроса", "String"),
    ],
    commands=[
        Command("ОткрытьЭлементы", "Товари й ціни", "Черга товарів, пропозиції магазинів, затвердження й історія цін"),
        Command("ПодобратьИсточники", "Підібрати поля", "Позначити реквізити й табличні частини довідника"),
        Command("СоставитьЗапрос", "Скласти запит...", "Вибрати вид ціни з регістрів конфігурації"),
        Command("ПроверитьЗапрос", "Перевірити", "Виконати запит для перших товарів довідника"),
        Command("ПоказатьЗапрос", "Показати запит", "Інструкції та дані одного товару, як їх отримає модель"),
    ],
)
