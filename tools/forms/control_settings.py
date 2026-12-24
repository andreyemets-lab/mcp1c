"""Налаштування контролера (ТЗ п. 9.8): бот Telegram, назва бази у звітах, стан розкладу."""
from formxml import Attr, Button, Command, Field, Form, Group, Label

PATH = "CommonForms/mcp1c_НастройкиКонтроля/Form.form"

BOT_HINT = ("Звіти надсилає окремий бот Telegram. Щоб створити його, відкрийте в Telegram @BotFather, надішліть команду "
            "/newbot і дайте боту назву; @BotFather відповість токеном - вставте його сюди. Не беріть токен бота, "
            "який уже обслуговує іншу програму.")

FORM = Form(
    title="Налаштування контролера",
    events={"OnCreateAtServer": "ПриСозданииНаСервере"},
    auto_fill=False,
    buttons=[
        Button("ФормаЗаписать", "Записать", default=True),
        Button("ФормаПроверить", "Проверить"),
        Button("ФормаУдалитьТокен", "УдалитьТокен"),
        Button("ФормаЗакрыть", "Form.StandardCommand.Close"),
    ],
    items=[
        Group(
            "ГруппаБот",
            Label("ДекорацияБот", BOT_HINT, hstretch=True),
            Field("Токен", "Токен", title="Новий токен бота", password=True, hstretch=True,
                  input_hint="рядок на кшталт 123456789:AAE..."),
            Label("ДекорацияСостояниеБота", "", hstretch=True, color="SpecialTextColor"),
            title="Бот Telegram", show_title=True, representation="WeakSeparation",
        ),
        Field("НазваниеБазы", "НазваниеБазы", title="Назва бази у звітах", hstretch=True),
        Group(
            "ГруппаРасписание",
            Label("ДекорацияРасписание", "", hstretch=True),
            Button("КнопкаРазрешитьОтправку", "РазрешитьОтправку", type="Hyperlink"),
            title="Розклад", show_title=True, representation="WeakSeparation",
        ),
        Group(
            "ГруппаДополнительно",
            Field("АдресAPI", "АдресAPI", title="Адреса Bot API", hstretch=True,
                  tooltip="Змінюйте, лише якщо у вас свій сервер Bot API"),
            title="Додатково", show_title=True, behavior="Collapsible", collapsed=True,
        ),
    ],
    attributes=[
        Attr("Токен", "String(200)", title="Токен бота"),
        Attr("НазваниеБазы", "String(100)"),
        Attr("АдресAPI", "String(500)", title="Адреса Bot API"),
    ],
    commands=[
        Command("Записать", "Зберегти", "Зберегти налаштування; після збереження токен не можна переглянути"),
        Command("Проверить", "Перевірити бота", "Зберегти налаштування і запитати в Telegram ім'я бота"),
        Command("УдалитьТокен", "Видалити токен", "Видалити токен: звіти більше не надсилатимуться"),
        Command("РазрешитьОтправку", "Надсилати звіти з цієї бази",
                "Базу перенесено або це копія: дозволити їй надсилати звіти за розкладом"),
    ],
)
