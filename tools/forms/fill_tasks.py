"""Список завдань наповнення довідників (ТЗ п. 9.9): довідник, модель, чи шукає вона в інтернеті."""
from formxml import Attr, Button, Command, Field, Form, Table

PATH = "Catalogs/mcp1c_ЗаданияНаполнения/Forms/ФормаСписка/Form.form"


def column(name: str, title: str, width: int, **kwargs) -> Field:
    return Field("Список" + name, "Список." + name, title=title, width=width, **kwargs)


FORM = Form(
    buttons=[Button("ФормаЭлементы", "ОткрытьЭлементы")],
    items=[
        Table(
            "Список", "Список",
            Field("СписокНаименование", "Список.Description", title="Завдання", width=30),
            column("Объект", "Довідник", 28),
            column("Провайдер", "Модель", 24),
            column("Поиск", "Шукає в інтернеті", 8, type="CheckBoxField"),
            Field("СписокСсылка", "Список.Ref", title="Посилання", user_visible=False),
            dynamic=True, command_bar=False, change_row_set=True,
        ),
    ],
    attributes=[
        Attr("Список", "DynamicList", main=True, dynamic_list={
            "main_table": "Catalog.mcp1c_ЗаданияНаполнения", "use_always": ["Ref"]}),
    ],
    commands=[
        Command("ОткрытьЭлементы", "Елементи й тексти", "Черга елементів виділеного завдання, перевірка й затвердження текстів"),
    ],
)
