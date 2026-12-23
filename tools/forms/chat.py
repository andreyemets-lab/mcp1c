"""Чат з AI (ТЗ п. 9.4): провайдер моделі, переписка, повідомлення; відповідь готує фонове завдання."""
from formxml import Attr, Button, Command, Field, Form, Group, Label

PATH = "CommonForms/mcp1c_ЧатAI/Form.form"

FORM = Form(
    title="Чат з AI",
    events={"OnCreateAtServer": "ПриСозданииНаСервере", "OnClose": "ПриЗакрытии"},
    auto_fill=False,
    buttons=[
        Button("ФормаНоваяБеседа", "НоваяБеседа"),
        Button("ФормаЗакрыть", "Form.StandardCommand.Close"),
    ],
    items=[
        Group(
            "ГруппаПровайдер",
            Field("Провайдер", "Провайдер", title="Модель", list_choice=True, hstretch=True,
                  events={"OnChange": "ПровайдерПриИзменении"}),
            Label("ДекорацияКлиент", "", hstretch=True),
            group="Horizontal",
        ),
        Label("ДекорацияПредупреждение", "", hstretch=True, color="SpecialTextColor"),
        Field("Переписка", "Переписка", title_location="None", read_only=True, multiline=True, height=20,
              hstretch=True, vstretch=True),
        Group(
            "ГруппаСообщение",
            Field("Сообщение", "Сообщение", title_location="None", multiline=True, height=3, hstretch=True,
                  input_hint="Запитайте про дані бази: залишки, продажі, борги, документи..."),
            Group(
                "ГруппаКнопки",
                Button("КнопкаОтправить", "Отправить", default=True),
                Button("КнопкаОтменить", "Отменить", visible=False),
            ),
            group="Horizontal",
        ),
        Label("ДекорацияСостояние", "", hstretch=True),
    ],
    attributes=[
        Attr("Провайдер", "CatalogRef.mcp1c_ПровайдерыAI", title="Модель"),
        Attr("Переписка", "String", title="Переписка"),
        Attr("Сообщение", "String", title="Повідомлення"),
        Attr("ИсторияJSON", "String"),
        Attr("Задание", "UUID"),
        Attr("АдресРезультата", "String"),
        Attr("ТокеновВсего", "Number(15,0)"),
        Attr("ТокеновИзКэша", "Number(15,0)"),
        Attr("ВнешниеПровайдеры", "ValueList"),
    ],
    commands=[
        Command("Отправить", "Надіслати", "Надіслати повідомлення моделі (Ctrl+Enter)"),
        Command("Отменить", "Скасувати", "Скасувати підготовку відповіді"),
        Command("НоваяБеседа", "Нова розмова", "Почати розмову спочатку: модель забуде попередні питання"),
    ],
)
