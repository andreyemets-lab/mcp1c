"""Журнал звітів контролера (ТЗ п. 9.8): кому й коли надіслано, чому не надіслано, текст звіту."""
from formxml import Attr, Field, Form, Table

PATH = "InformationRegisters/mcp1c_ОтправкиКонтроля/Forms/ФормаСписка/Form.form"


def column(name: str, title: str, width: int, type: str = "InputField") -> Field:
    return Field("Список" + name, "Список." + name, title=title, width=width, type=type)


FORM = Form(
    events={"OnCreateAtServer": "ПриСозданииНаСервере"},
    items=[
        Table(
            "Список", "Список",
            column("Период", "Коли", 14),
            column("Получатель", "Отримувач", 24),
            column("Состояние", "Стан", 12),
            column("Плановый", "За розкладом", 8, type="CheckBoxField"),
            column("Проблем", "З проблемами", 8),
            column("Новых", "Нових рядків", 8),
            column("Закрыто", "Закрито", 8),
            column("ДлительностьМс", "Тривалість, мс", 10),
            column("Ошибка", "Помилка", 40),
            read_only=True, dynamic=True, command_bar=False, height_rows=8,
            events={"Selection": "СписокВыбор", "OnActivateRow": "СписокПриАктивизацииСтроки"},
        ),
        Field("ТекстОтчета", "ТекстОтчета", title="Текст звіту", title_location="Top", read_only=True, multiline=True,
              height=10, hstretch=True, vstretch=True),
    ],
    attributes=[
        Attr("Список", "DynamicList", main=True, dynamic_list={
            "main_table": "InformationRegister.mcp1c_ОтправкиКонтроля"}),
        Attr("ТекстОтчета", "String"),
    ],
)
