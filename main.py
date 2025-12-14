from logic import DB_Manager
from config import *
from telebot import TeleBot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telebot import types
import os

bot = TeleBot(TOKEN)

# Эта клавиатура используется чтобы скрыть предыдущую reply-клавиатуру
hideBoard = types.ReplyKeyboardRemove() 

# Кнопка отмены для reply-маркировок
cancel_button = "Отмена 🚫"

def cancel(message):
    bot.send_message(message.chat.id, "Чтобы посмотреть команды, используй - /info", reply_markup=hideBoard)
  
def no_projects(message):
    bot.send_message(message.chat.id, 'У тебя пока нет проектов!\nМожешь добавить их с помошью команды /new_project')

def gen_inline_markup(rows):
    markup = InlineKeyboardMarkup()
    markup.row_width = 1
    for row in rows:
        markup.add(InlineKeyboardButton(row, callback_data=row))
    return markup

def gen_markup(rows):
    markup = ReplyKeyboardMarkup(resize_keyboard=True,one_time_keyboard=True)
    markup.row_width = 1
    for row in rows:
        markup.add(KeyboardButton(row))
    markup.add(KeyboardButton(cancel_button))
    return markup

attributes_of_projects = {'Имя проекта' : ["Введите новое имя проекта", "project_name"],
                          "Описание" : ["Введите новое описание проекта", "description"],
                          "Ссылка" : ["Введите новую ссылку на проект", "url"],
                          "Статус" : ["Выберите новый статус задачи", "status_id"]}



# Команда /start - приветствие и краткая информация о боте
@bot.message_handler(commands=['start'])
def start_command(message):
    bot.send_message(message.chat.id, """ 👋 Привет! Я бот-менеджер проектов
Помогу тебе сохранить твои проекты и информацию о них!) 
""")
    info(message)
    
# Команда /info - информация о командах бота
@bot.message_handler(commands=['info'])
def info(message):
    bot.send_message(message.chat.id, """
📌 Вот команды которые могут тебе помочь:

🆕 /new_project — добавить новый проект  
📁 /projects — показать список твоих проектов  
🧠 /skills — добавить навык к проекту  
❌ /delete — удалить проект  
🔄 /update_projects — изменить данные проекта  
ℹ️ /info — показать это справочное меню

📎 Также можешь просто ввести имя проекта, чтобы узнать о нем информацию!""")
    

# Начало создания проекта - последовательный сбор данных от пользователя про проекты
@bot.message_handler(commands=['new_project'])
def addtask_command(message):
    """Начинаем последовательный ввод для создания проекта."""
    bot.send_message(message.chat.id, " 📝Введите название проекта:")
    bot.register_next_step_handler(message, name_project)

def name_project(message):
    """Считываем название проекта."""
    name = message.text
    user_id = message.from_user.id
    data = [user_id, name]
    
    bot.send_message(message.chat.id, "🧾 Введите описание проекта:")
    bot.register_next_step_handler(message, description_project, data=data)

def description_project(message, data):
    """Получаем описание проекта"""
    description = message.text
    data.append(description)

    bot.send_message(
        message.chat.id,
        "📸 Отправь фото проекта (или напиши 'пропустить')"
    )
    bot.register_next_step_handler(message, photo_project, data=data)


PHOTO_DIR = "project_photos"
os.makedirs(PHOTO_DIR, exist_ok=True)

def photo_project(message, data):
    """ фото проекта полуечено или пропущено"""
    if message.text and message.text.lower() == "пропустить":
        data.append(None)
    elif message.photo:
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        filename = f"{message.from_user.id}_{file_id}.jpg"
        filepath = os.path.join(PHOTO_DIR, filename)

        with open(filepath, 'wb') as f:
            f.write(downloaded_file)

        data.append(filename)
    else:
        bot.send_message(
            message.chat.id,
            "❗ Отправь фото или напиши 'пропустить'"
        )
        bot.register_next_step_handler(message, photo_project, data=data)
        return

    bot.send_message(message.chat.id, "🔗 Введите ссылку на проект:")
    bot.register_next_step_handler(message, link_project, data=data)

def link_project(message, data):
    """Считываем ссылку и просим выбрать статус из списка."""
    data.append(message.text)
    statuses = [x[0] for x in manager.get_statuses()] 
    bot.send_message(message.chat.id, " 🧾 Введите текущий статус проекта", reply_markup=gen_markup(statuses))
    bot.register_next_step_handler(message, callback_project, data=data, statuses=statuses)

def callback_project(message, data, statuses):
    """Обработка выбранного статуса."""
    status = message.text
    if message.text == cancel_button:
        cancel(message)
        return
    if status not in statuses:
        bot.send_message(message.chat.id, " ⚠️ Ты выбрал статус не из списка, попробуй еще раз!)", reply_markup=gen_markup(statuses))
        bot.register_next_step_handler(message, callback_project, data=data, statuses=statuses)
        return
    status_id = manager.get_status_id(status)
    data.append(status_id)
    manager.insert_project([tuple(data)])
    bot.send_message(message.chat.id, f"✅ Проект *{data[1]}* сохранён!", parse_mode='Markdown', reply_markup=hideBoard)

# Добавление навыка к проекту 
@bot.message_handler(commands=['skills'])
def skill_handler(message):
    """Показываем список проектов для выбора."""
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)
    if projects:
        projects = [x[2] for x in projects]
        bot.send_message(message.chat.id, '🧩Выбери проект для которого нужно выбрать навык', reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, skill_project, projects=projects)
    else:
        no_projects(message)


def skill_project(message, projects):
    """Выбор проекта для навыка."""
    project_name = message.text
    if message.text == cancel_button:
        cancel(message)
        return
        
    if project_name not in projects:
        bot.send_message(message.chat.id, 'У тебя нет такого проекта, попробуй еще раз!) Выбери проект для которого нужно выбрать навык', reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, skill_project, projects=projects)
    else:
        skills = [x[1] for x in manager.get_skills()]
        bot.send_message(message.chat.id, ' ✍️ Выбери навык  для добавления:', reply_markup=gen_markup(skills))
        bot.register_next_step_handler(message, set_skill, project_name=project_name, skills=skills)

def set_skill(message, project_name, skills):
    """Сохраняем выбранный навык в проект."""
    skill = message.text
    user_id = message.from_user.id
    if message.text == cancel_button:
        cancel(message)
        return
        
    if skill not in skills:
        bot.send_message(message.chat.id, ' ⚠️  Видимо, ты выбрал навык не из спика, попробуй еще раз!) Выбери навык', reply_markup=gen_markup(skills))
        bot.register_next_step_handler(message, set_skill, project_name=project_name, skills=skills)
        return
    manager.insert_skill(user_id, project_name, skill )
    bot.send_message(message.chat.id, f'Навык {skill} добавлен проекту {project_name}')

# Показ проектов пользователя
@bot.message_handler(commands=['projects'])
def get_projects(message):
    """Показываем список проектов как inline-кнопки."""
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)
    if projects:
        text = "\n".join([f"Project name:{x[2]} \nLink:{x[4]}\n" for x in projects])
        bot.send_message(message.chat.id, text, reply_markup=gen_inline_markup([x[2] for x in projects]))
    else:
        no_projects(message)

# Обработка callback на inline-кнопках
@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    """Показываем информацию о проекте по нажатию inline-кнопки."""
    project_name = call.data
    info_project(call.message, call.from_user.id, project_name)

# Функция информация о проекте
def info_project(message, user_id, project_name):
    info = manager.get_project_info(user_id, project_name)[0]
    skills = manager.get_project_skills(project_name)
    skills = skills if skills else 'Навыки пока не добавлены'
    bot.send_message(
        message.chat.id,
        f"📌 *{info[0]}*\n"
        f"📝 Описание: {info[1]}\n"
        f"📸 Фото: {info[2] if info[2] else 'Фото не добавлено'}\n"
        f"🔗 Ссылка: {info[3]}\n"
        f"📌 Статус: {info[4]}\n"
        f"🧠 Навыки: {skills}"
    )

# Добавление нового статуса
@bot.message_handler(commands=['add_status'])
def add_status(message):
    bot.send_message(message.chat.id, "Введите новый статус:")
    bot.register_next_step_handler(message, save_status)

def save_status(message):
    manager.insert_status(message.text)
    bot.send_message(message.chat.id, "✅ Статус добавлен")

# Добавление нового навыка в глобальный список
@bot.message_handler(commands=['add_skill'])
def add_skill(message):
    bot.send_message(message.chat.id, "Введите новый навык:")
    bot.register_next_step_handler(message, save_skill)

def save_skill(message):
    manager.insert_skill_global(message.text)
    bot.send_message(message.chat.id, "✅ Навык добавлен")

# Удаление проекта 
@bot.message_handler(commands=['delete'])
def delete_handler(message):
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)
    if projects:
        text = "\n".join([f"Project name:{x[2]} \nLink:{x[4]}\n" for x in projects])
        projects = [x[2] for x in projects]
        bot.send_message(message.chat.id, "📛 Выбери проект для удаления:\n\n" + text, reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, delete_project, projects=projects)
    else:
        no_projects(message)

def delete_project(message, projects):
    """Удаляем проект."""
    project = message.text
    user_id = message.from_user.id

    if message.text == cancel_button:
        cancel(message)
        return
    if project not in projects:
        bot.send_message(message.chat.id, 'У тебя нет такого проекта, попробуй выбрать еще раз!', reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, delete_project, projects=projects)
        return
    project_id = manager.get_project_id(project, user_id)
    manager.delete_project(user_id, project_id)
    bot.send_message(message.chat.id,
        f"🗑️ Проект *{project}* удалён!",
        reply_markup=hideBoard)

# Обновление проекта 
@bot.message_handler(commands=['update_projects'])
def update_project(message):
    """Просим выбрать проект для обновления."""
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)
    if projects:
        projects = [x[2] for x in projects]
        bot.send_message(message.chat.id, "🔁 Выбери проект, который хочешь изменить", reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, update_project_step_2, projects=projects )
    else:
        no_projects(message)

def update_project_step_2(message, projects):
    """Обработка выбора проекта для обновления."""
    project_name = message.text
    if message.text == cancel_button:
        cancel(message)
        return
    if project_name not in projects:
        bot.send_message(message.chat.id, "Что-то пошло не так!) Выбери проект, который хочешь изменить еще раз:", reply_markup=gen_markup(projects))
        bot.register_next_step_handler(message, update_project_step_2, projects=projects )
        return
    bot.send_message(message.chat.id, "🛠️ Выбери, что требуется изменить в проекте", reply_markup=gen_markup(attributes_of_projects.keys()))
    bot.register_next_step_handler(message, update_project_step_3, project_name=project_name)

def update_project_step_3(message, project_name):
    """Выбор, что именно менять."""
    attribute = message.text
    reply_markup = None 
    if message.text == cancel_button:
        cancel(message)
        return
    if attribute not in attributes_of_projects.keys():
        bot.send_message(message.chat.id, "Кажется, ты ошибся, попробуй еще раз!)", reply_markup=gen_markup(attributes_of_projects.keys()))
        bot.register_next_step_handler(message, update_project_step_3, project_name=project_name)
        return
    elif attribute == "Статус":
        rows = manager.get_statuses()
        reply_markup=gen_markup([x[0] for x in rows])
    bot.send_message(message.chat.id, attributes_of_projects[attribute][0], reply_markup = reply_markup)
    bot.register_next_step_handler(message, update_project_step_4, project_name=project_name, attribute=attributes_of_projects[attribute][1])

def update_project_step_4(message, project_name, attribute): 
    """Фиксация обновлённого значения и запись в базу."""
    update_info = message.text
    if attribute== "status_id":
        rows = manager.get_statuses()
        if update_info in [x[0] for x in rows]:
            update_info = manager.get_status_id(update_info)
        elif update_info == cancel_button:
            cancel(message)
        else:
            bot.send_message(message.chat.id, "⚠️ Был выбран неверный статус, попробуй еще раз!)", reply_markup=gen_markup([x[0] for x in rows]))
            bot.register_next_step_handler(message, update_project_step_4, project_name=project_name, attribute=attribute)
            return
    user_id = message.from_user.id
    data = (update_info, project_name, user_id)
    manager.update_projects(attribute, data)
    bot.send_message(message.chat.id, "Готово! Обновления внесены!)")

# Обработчик всех прочих сообщений
@bot.message_handler(func=lambda message: True)
def text_handler(message):
    """Если введён текст, совпадающий с именем проекта — показываем его данные."""
    user_id = message.from_user.id
    projects =[ x[2] for x in manager.get_projects(user_id)]
    project = message.text
    if project in projects:
        info_project(message, user_id, project)
        return
    bot.reply_to(message, " ❓ Тебе нужна помощь?")
    info(message)

    
if __name__ == '__main__':
    manager = DB_Manager(DATABASE)
    bot.infinity_polling()
