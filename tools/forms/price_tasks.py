"""Список завдань пошуку цін (ТЗ п. 9.10): довідник, модель, країна, спосіб вибору ціни."""
from formxml import Attr, Button, Command, Field, Form, Table

PATH = "Catalogs/mcp1c_ЗаданияЦен/Forms/ФормаСписка/Form.form"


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
            column("Способ", "Яку ціну брати", 16),
            column("Страна", "Країна", 12),
            column("Валюта", "Валюта", 6),
            Field("СписокСсылка", "Список.Ref", title="Посилання", user_visible=False),
            dynamic=True, command_bar=False, change_row_set=True,
        ),
    ],
    attributes=[
        Attr("Список", "DynamicList", main=True, dynamic_list={
            "main_table": "Catalog.mcp1c_ЗаданияЦен", "use_always": ["Ref"]}),
    ],
    commands=[
        Command("ОткрытьЭлементы", "Товари й ціни", "Черга товарів виділеного завдання, пропозиції магазинів, затвердження й історія цін"),
    ],
)
