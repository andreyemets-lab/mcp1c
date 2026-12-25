"""Завдання наповнення довідника (ТЗ п. 9.9): що отримує модель, які тексти готує, вказівки, зразок, параметри запиту."""
from formxml import Attr, Button, Command, Field, Form, Group, Label, Page, Pages, Table

PATH = "Catalogs/mcp1c_ЗаданияНаполнения/Forms/ФормаЭлемента/Form.form"

EFFORTS = [("", "Як у моделі"), ("none", "Без міркувань"), ("low", "Невеликі"), ("medium", "Середні"), ("high", "Глибокі")]


def obj(name: str, **kwargs) -> Field:
    return Field(name, "Объект." + name, **kwargs)


def ts(table: str, name: str, title: str | None = None, **kwargs) -> Field:
    return Field(table + name, f"Объект.{table}.{name}", title=title, **kwargs)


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
                  input_hint="наприклад «Описи для сайту» або «Переклад назв»"),
            Button("КнопкаШаблон", "ЗаполнитьПоШаблону"),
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
                "СтраницаПоля", "Поля й тексти",
                Table(
                    "Источники", "Объект.Источники",
                    ts("Источники", "Поле", width=34, choice_button=True,
                       events={"StartChoice": "ИсточникиПолеНачалоВыбора"}),
                    ts("Источники", "Название", width=30),
                    title="Що отримує модель", title_location="Top", change_row_set=True, change_row_order=True,
                    auto_fill=True, height_rows=6,
                    buttons=[Button("ИсточникиПодобрать", "ПодобратьИсточники")],
                ),
                Table(
                    "Результаты", "Объект.Результаты",
                    ts("Результаты", "Название", width=20),
                    ts("Результаты", "Реквизит", width=20, choice_button=True,
                       events={"StartChoice": "РезультатыРеквизитНачалоВыбора"}),
                    ts("Результаты", "Язык", width=11, drop_list_button=True),
                    ts("Результаты", "Формат", width=11),
                    ts("Результаты", "ПереводПоля", width=16, choice_button=True,
                       events={"StartChoice": "РезультатыПереводПоляНачалоВыбора"}),
                    ts("Результаты", "МаксимумДлины", width=8),
                    ts("Результаты", "Указание", width=24),
                    title="Що готує модель", title_location="Top", change_row_set=True, change_row_order=True,
                    auto_fill=True, height_rows=5,
                ),
            ),
            Page(
                "СтраницаУказания", "Вказівки й зразок",
                obj("Инструкции", title_location="Top", multiline=True, height=6, hstretch=True, vstretch=True,
                    input_hint="Для кого текст, про що писати, чого не писати"),
                obj("Образец", title_location="Top", multiline=True, height=6, hstretch=True, vstretch=True,
                    input_hint="Готовий опис одного товару: модель візьме з нього будову й стиль"),
            ),
            Page(
                "СтраницаМодель", "Модель",
                Group(
                    "ГруппаПоиск",
                    obj("Поиск", type="CheckBoxField", title_location="Right"),
                    obj("Сайты", hstretch=True, input_hint="bosch.ua, epicentrk.ua"),
                    group="Horizontal",
                ),
                obj("УровеньРазмышлений", width=18, list_choice=True, choice_list=EFFORTS),
                obj("ЭлементовВЗапросе", width=6, min_value=1, max_value=50),
                obj("Потоков", width=6, min_value=1, max_value=5),
                obj("Комментарий", title_location="Top", multiline=True, height=3, hstretch=True, vstretch=False),
            ),
            Page(
                "СтраницаЗапрос", "Запит до моделі",
                Group(
                    "ГруппаЗапрос",
                    Button("КнопкаПоказатьЗапрос", "ПоказатьЗапрос"),
                    Label("ДекорацияЗапрос", "Що саме отримає модель: інструкції та дані одного елемента довідника. "
                          "Нічого не надсилається.", hstretch=True),
                    group="Horizontal",
                ),
                Field("ТекстЗапроса", "ТекстЗапроса", title_location="None", multiline=True, read_only=True, height=14,
                      hstretch=True, vstretch=True),
            ),
            representation="TabsOnTop",
        ),
    ],
    attributes=[
        Attr("Объект", "CatalogObject.mcp1c_ЗаданияНаполнения", main=True, saved=True),
        Attr("ТекстЗапроса", "String"),
    ],
    commands=[
        Command("ЗаполнитьПоШаблону", "Заповнити за шаблоном",
                "Готові вказівки й тексти: опис товару, переклад назв, SEO"),
        Command("ОткрытьЭлементы", "Елементи й тексти", "Черга елементів, перевірка й затвердження текстів"),
        Command("ПодобратьИсточники", "Підібрати поля", "Позначити реквізити й табличні частини довідника"),
        Command("ПоказатьЗапрос", "Показати запит", "Інструкції та дані одного елемента, як їх отримає модель"),
    ],
)
