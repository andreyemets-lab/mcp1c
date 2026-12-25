"""Журнал змін даних із чату (ТЗ п. 9.6) і наповнення (п. 9.9): хто, коли, що змінив, що було й стало, звідки."""
from formxml import Attr, Field, Form, Table

PATH = "InformationRegisters/mcp1c_ЖурналИзменений/Forms/ФормаСписка/Form.form"


def column(name: str, title: str, width: int, type: str = "InputField") -> Field:
    return Field("Список" + name, "Список." + name, title=title, width=width, type=type)


FORM = Form(
    items=[
        Table(
            "Список", "Список",
            column("Момент", "Коли", 14),
            column("Пользователь", "Хто", 18),
            column("ПредставлениеОбъекта", "Елемент", 28),
            column("Поле", "Поле", 18),
            column("Было", "Було", 16),
            column("Стало", "Стало", 16),
            column("Источник", "Звідки", 24),
            column("Отменено", "Відкочено", 8, type="CheckBoxField"),
            column("МоментОтмены", "Коли відкочено", 14),
            column("Объект", "Довідник", 20),
            column("Задание", "Завдання наповнення", 18),
            read_only=True, dynamic=True, command_bar=False, initial_view="Beginning",
            events={"Selection": "СписокВыбор"},
        ),
    ],
    attributes=[
        Attr("Список", "DynamicList", main=True, dynamic_list={
            "main_table": "InformationRegister.mcp1c_ЖурналИзменений",
            # Останні зміни згори, всередині пакета - як у таблиці чату.
            "order": ["Момент desc", "НомерИзменения"]}),
    ],
)
