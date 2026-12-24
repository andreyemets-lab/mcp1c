"""Ключ API провайдера моделі (ТЗ п. 9.4): вводиться в режимі пароля, зберігається на сервері, не показується.
Перевірка надсилає провайдеру короткий запит з відповіддю за схемою."""
from formxml import Attr, Button, Command, Field, Form, Label, Param

PATH = "CommonForms/mcp1c_КлючПровайдераAI/Form.form"

FORM = Form(
    title="Ключ API провайдера",
    events={"OnCreateAtServer": "ПриСозданииНаСервере"},
    auto_fill=False,
    window_mode="LockOwnerWindow",
    buttons=[
        Button("ФормаЗаписать", "Записать", default=True),
        Button("ФормаПроверить", "Проверить"),
        Button("ФормаУдалить", "УдалитьКлюч"),
        Button("ФормаЗакрыть", "Form.StandardCommand.Close"),
    ],
    items=[
        Label("ДекорацияПровайдер", "", hstretch=True),
        Field("Ключ", "Ключ", title="Новий ключ API", password=True, hstretch=True,
              input_hint="вставте ключ з кабінету провайдера"),
        Label("ДекорацияСостояние", "", hstretch=True, color="SpecialTextColor"),
    ],
    attributes=[
        Attr("Провайдер", "CatalogRef.mcp1c_ПровайдерыAI"),
        Attr("Ключ", "String(1000)", title="Ключ API"),
    ],
    commands=[
        Command("Записать", "Зберегти", "Зберегти ключ на сервері: після збереження його не можна переглянути"),
        Command("Проверить", "Перевірити", "Зберегти введений ключ і надіслати провайдеру короткий пробний запит"),
        Command("УдалитьКлюч", "Видалити ключ", "Видалити ключ API провайдера"),
    ],
    parameters=[Param("Провайдер", "CatalogRef.mcp1c_ПровайдерыAI")],
)
