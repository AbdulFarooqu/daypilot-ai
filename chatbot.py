from datetime import date, timedelta
import re

from database import (
    add_task,
    get_tasks_by_date,
    get_all_tasks,
    search_tasks_by_title,
    search_tasks_general,
    get_tasks_by_status,
    get_tasks_by_category,
    get_tasks_by_priority,
    delete_task,
    mark_task_completed,
    update_task_datetime,
    get_task_by_id,
)

from scheduler import check_time_clash, is_valid_time_range


WEEKDAY_MAP = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

CATEGORY_ALIASES = {
    "routine": "Routine",
    "routines": "Routine",
    "work": "Work",
    "study": "Study",
    "studies": "Study",
    "job hunt": "Job Hunt",
    "job": "Job Hunt",
    "jobs": "Job Hunt",
    "health": "Health",
    "personal": "Personal",
    "travel": "Travel",
    "general": "General",
}

PRIORITY_ALIASES = {
    "high": "High",
    "important": "High",
    "urgent": "High",
    "medium": "Medium",
    "normal": "Medium",
    "low": "Low",
}


def get_today_date():
    return date.today().strftime("%Y-%m-%d")


def get_tomorrow_date():
    return (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")


def detect_date_from_message(message):
    """
    Detects simple date words from the user message.
    For now, supports today and tomorrow.
    """
    message = message.lower()

    if "tomorrow" in message:
        return get_tomorrow_date()

    if "today" in message:
        return get_today_date()

    return None


def detect_date_or_default_today(message):
    """
    For adding or moving tasks, if no date is mentioned, assume today.
    """
    detected_date = detect_date_from_message(message)

    if detected_date:
        return detected_date

    return get_today_date()


def extract_task_id(message):
    """
    Extracts task ID from messages like:
    - delete task 12
    - complete task 5
    - move task 8 tomorrow from 7pm to 8pm
    - mark task 3 as completed
    """
    message = message.lower().strip()

    patterns = [
        r"task\s+(\d+)",
        r"id\s+(\d+)",
        r"#(\d+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            return int(match.group(1))

    return None


def convert_user_time_to_24hr(time_text):
    """
    Converts time like 7pm, 7:30pm, 10am into 24-hour HH:MM format.
    """
    time_text = time_text.lower().strip()

    match = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)$", time_text)

    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2)) if match.group(2) else 0
    period = match.group(3)

    if hour < 1 or hour > 12:
        return None

    if minute < 0 or minute > 59:
        return None

    if period == "pm" and hour != 12:
        hour += 12

    if period == "am" and hour == 12:
        hour = 0

    return f"{hour:02d}:{minute:02d}"


def extract_time_range(message):
    """
    Extracts time range from common phrases:
    - 7pm to 8pm
    - from 7pm to 8pm
    - between 7pm and 8pm
    """
    message = message.lower()

    time_pattern = r"(\d{1,2}(?::\d{2})?\s*(?:am|pm))"

    patterns = [
        rf"from\s+{time_pattern}\s+to\s+{time_pattern}",
        rf"{time_pattern}\s+to\s+{time_pattern}",
        rf"between\s+{time_pattern}\s+and\s+{time_pattern}",
    ]

    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            start_time = convert_user_time_to_24hr(match.group(1))
            end_time = convert_user_time_to_24hr(match.group(2))
            return start_time, end_time

    return None, None


def remove_time_range_from_message(message):
    """
    Removes time expressions from the message.
    This helps extract cleaner task names.
    """
    message = message.lower()

    message = re.sub(
        r"from\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\s+to\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)",
        " ",
        message,
    )

    message = re.sub(
        r"between\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\s+and\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)",
        " ",
        message,
    )

    message = re.sub(
        r"\d{1,2}(?::\d{2})?\s*(?:am|pm)\s+to\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)",
        " ",
        message,
    )

    message = re.sub(r"\d{1,2}(?::\d{2})?\s*(?:am|pm)", " ", message)

    return message


def detect_recurrence_type(message):
    """
    Detects recurring routine phrases.

    Supported:
    - every day
    - daily
    - every weekday
    - weekdays
    - every monday/tuesday/etc.
    """
    message = message.lower()

    if "every weekday" in message or "weekdays" in message:
        return "weekday", None

    if "every day" in message or "daily" in message:
        return "daily", None

    for weekday_name, weekday_number in WEEKDAY_MAP.items():
        if f"every {weekday_name}" in message:
            return "weekly", weekday_number

    return None, None


def generate_recurring_dates(recurrence_type, weekday_number=None):
    """
    Generates dates for recurring routines.

    daily: next 7 days including today
    weekday: next 7 weekdays
    weekly: next 4 matching weekdays
    """
    today = date.today()
    dates = []

    if recurrence_type == "daily":
        for i in range(7):
            dates.append(today + timedelta(days=i))

    elif recurrence_type == "weekday":
        current_date = today

        while len(dates) < 7:
            if current_date.weekday() < 5:
                dates.append(current_date)

            current_date += timedelta(days=1)

    elif recurrence_type == "weekly":
        current_date = today

        while len(dates) < 4:
            if current_date.weekday() == weekday_number:
                dates.append(current_date)

            current_date += timedelta(days=1)

    return [selected_date.strftime("%Y-%m-%d") for selected_date in dates]


def clean_task_title(message):
    """
    Extracts the actual task name from a natural language sentence used for adding tasks.
    """
    message = message.lower().strip()

    remove_phrases = [
        "please remind me to",
        "remind me to",
        "add",
        "schedule",
        "i have",
        "i need to",
        "put",
        "create",
        "book",
        "task",
        "today",
        "tomorrow",
        "from",
        "every day",
        "daily",
        "every weekday",
        "weekdays",
    ]

    for weekday_name in WEEKDAY_MAP.keys():
        remove_phrases.append(f"every {weekday_name}")

    for phrase in remove_phrases:
        message = message.replace(phrase, " ")

    message = remove_time_range_from_message(message)

    unwanted_words = ["to", "between", "and"]
    words = message.split()
    words = [word for word in words if word not in unwanted_words]

    title = " ".join(words).strip()

    if not title:
        return "Untitled Task"

    return title.title()


def clean_task_title_for_action(message):
    """
    Extracts task title from delete/complete commands.
    """
    message = message.lower().strip()
    message = remove_time_range_from_message(message)

    remove_phrases = [
        "delete",
        "remove",
        "cancel",
        "mark",
        "as completed",
        "as complete",
        "completed",
        "complete",
        "done",
        "finish",
        "finished",
        "task",
        "today",
        "tomorrow",
    ]

    for phrase in remove_phrases:
        message = message.replace(phrase, " ")

    message = re.sub(r"\bid\s+\d+\b", " ", message)
    message = re.sub(r"\btask\s+\d+\b", " ", message)
    message = re.sub(r"#\d+", " ", message)

    title = " ".join(message.split()).strip()
    return title


def clean_task_title_for_move(message):
    """
    Extracts the task title from move/reschedule/change commands.
    """
    message = message.lower().strip()
    message = remove_time_range_from_message(message)

    remove_phrases = [
        "move",
        "reschedule",
        "change",
        "shift",
        "update",
        "task",
        "today",
        "tomorrow",
    ]

    for phrase in remove_phrases:
        message = message.replace(phrase, " ")

    message = re.sub(r"\bid\s+\d+\b", " ", message)
    message = re.sub(r"\btask\s+\d+\b", " ", message)
    message = re.sub(r"#\d+", " ", message)

    title = " ".join(message.split()).strip()
    return title


def clean_search_keyword(message):
    """
    Extracts search keyword from commands like:
    - find gym
    - search apply for jobs
    - show tasks about gym
    """
    message = message.lower().strip()

    remove_phrases = [
        "find",
        "search",
        "search for",
        "show",
        "tasks",
        "task",
        "about",
        "related to",
        "with",
    ]

    for phrase in remove_phrases:
        message = message.replace(phrase, " ")

    keyword = " ".join(message.split()).strip()
    return keyword


def format_tasks_for_chat(tasks, heading):
    """
    Converts task rows into a clean Markdown chatbot response.
    """
    if not tasks:
        return f"### {heading}\n\nNo tasks found."

    response = f"### {heading}\n\n"

    for task in tasks:
        task_id, title, task_date, start_time, end_time, category, priority, reminder, status = task

        response += (
            f"**{title}**\n\n"
            f"- **Task ID:** {task_id}\n"
            f"- **Date:** {task_date}\n"
            f"- **Time:** {start_time} to {end_time}\n"
            f"- **Category:** {category}\n"
            f"- **Priority:** {priority}\n"
            f"- **Status:** {status}\n\n"
            f"---\n\n"
        )

    return response


def format_single_task(task):
    """
    Formats one task in Markdown.
    """
    task_id, title, task_date, start_time, end_time, category, priority, reminder, status = task

    return (
        f"**{title}**\n\n"
        f"- **Task ID:** {task_id}\n"
        f"- **Date:** {task_date}\n"
        f"- **Time:** {start_time} to {end_time}\n"
        f"- **Category:** {category}\n"
        f"- **Priority:** {priority}\n"
        f"- **Status:** {status}"
    )


def help_message():
    return (
        "### DayPilot AI Command Guide\n\n"
        "You can speak naturally. Try:\n\n"
        "### View schedules\n\n"
        "- What is my plan today?\n"
        "- Show me tomorrow's schedule\n"
        "- Show all my tasks\n\n"
        "### Search and filter tasks\n\n"
        "- Show pending tasks\n"
        "- Show completed tasks\n"
        "- Show routine tasks\n"
        "- Show work tasks\n"
        "- Show job hunt tasks\n"
        "- Show high priority tasks\n"
        "- Find gym\n"
        "- Search apply for jobs\n\n"
        "### Add tasks\n\n"
        "- Add gym today from 7pm to 8pm\n"
        "- I have work tomorrow from 6pm to 11pm\n"
        "- Remind me to apply for jobs tomorrow from 10am to 12pm\n\n"
        "### Recurring routines\n\n"
        "- Add wake up every day from 7am to 7:30am\n"
        "- Add gym every monday from 7pm to 8pm\n"
        "- Remind me to apply for jobs every weekday from 10am to 12pm\n\n"
        "### Complete tasks\n\n"
        "- Mark gym as completed\n"
        "- Complete apply for jobs\n"
        "- Complete task 12\n"
        "- Mark task 8 as completed\n\n"
        "### Delete tasks\n\n"
        "- Delete grocery shopping\n"
        "- Cancel work tomorrow\n"
        "- Delete task 12\n"
        "- Remove task 5\n\n"
        "### Move or reschedule tasks\n\n"
        "- Move gym tomorrow from 7pm to 8pm\n"
        "- Reschedule apply for jobs today from 2pm to 4pm\n"
        "- Move task 10 tomorrow from 7pm to 8pm\n\n"
        "### Coming next\n\n"
        "- Export schedule\n"
        "- GitHub project cleanup"
    )


def is_show_today_request(message):
    return any(
        phrase in message
        for phrase in [
            "show today",
            "today schedule",
            "plan today",
            "my plan today",
            "what is my plan today",
            "what do i have today",
            "today's schedule",
        ]
    )


def is_show_tomorrow_request(message):
    return any(
        phrase in message
        for phrase in [
            "show tomorrow",
            "tomorrow schedule",
            "plan tomorrow",
            "my plan tomorrow",
            "what do i have tomorrow",
            "tomorrow's schedule",
            "show me tomorrow",
            "show me tomorrow's schedule",
        ]
    )


def is_show_all_request(message):
    return any(
        phrase in message
        for phrase in [
            "show all",
            "all tasks",
            "show my tasks",
            "show everything",
            "all schedule",
            "all my tasks",
        ]
    )


def is_filter_status_request(message):
    return (
        "pending" in message
        or "completed" in message
        or "complete tasks" in message
        or "done tasks" in message
    )


def is_filter_category_request(message):
    return any(category_word in message for category_word in CATEGORY_ALIASES.keys())


def is_filter_priority_request(message):
    return any(priority_word in message for priority_word in PRIORITY_ALIASES.keys())


def is_search_task_request(message):
    return (
        message.startswith("find ")
        or message.startswith("search ")
        or "search for" in message
    )


def is_add_task_request(message):
    add_words = [
        "add",
        "schedule",
        "remind me",
        "i have",
        "i need to",
        "put",
        "create",
        "book",
    ]

    has_add_word = any(word in message for word in add_words)
    has_time_range = extract_time_range(message)[0] is not None

    return has_add_word and has_time_range


def is_recurring_task_request(message):
    recurrence_type, weekday_number = detect_recurrence_type(message)
    return recurrence_type is not None and is_add_task_request(message)


def is_delete_task_request(message):
    delete_words = [
        "delete",
        "remove",
        "cancel",
    ]

    return any(word in message for word in delete_words)


def is_complete_task_request(message):
    complete_phrases = [
        "mark",
        "complete",
        "completed",
        "done",
        "finished",
        "i finished",
    ]

    return any(phrase in message for phrase in complete_phrases)


def is_move_task_request(message):
    move_words = [
        "move",
        "reschedule",
        "change",
        "shift",
        "update",
    ]

    has_move_word = any(word in message for word in move_words)
    has_time_range = extract_time_range(message)[0] is not None

    return has_move_word and has_time_range


def handle_filter_status(message):
    if "pending" in message:
        tasks = get_tasks_by_status("Pending")
        return format_tasks_for_chat(tasks, "Pending Tasks")

    if "completed" in message or "complete tasks" in message or "done tasks" in message:
        tasks = get_tasks_by_status("Completed")
        return format_tasks_for_chat(tasks, "Completed Tasks")

    return "I could not identify the status filter."


def handle_filter_category(message):
    for category_word, category_name in CATEGORY_ALIASES.items():
        if category_word in message:
            tasks = get_tasks_by_category(category_name)
            return format_tasks_for_chat(tasks, f"{category_name} Tasks")

    return "I could not identify the category filter."


def handle_filter_priority(message):
    for priority_word, priority_name in PRIORITY_ALIASES.items():
        if priority_word in message:
            tasks = get_tasks_by_priority(priority_name)
            return format_tasks_for_chat(tasks, f"{priority_name} Priority Tasks")

    return "I could not identify the priority filter."


def handle_search_tasks(message):
    keyword = clean_search_keyword(message)

    if not keyword:
        return "Please tell me what you want to search for. Example: `find gym`"

    tasks = search_tasks_general(keyword)
    return format_tasks_for_chat(tasks, f"Search Results for '{keyword}'")


def handle_add_task(message):
    task_date = detect_date_or_default_today(message)
    start_time, end_time = extract_time_range(message)
    title = clean_task_title(message)

    if not start_time or not end_time:
        return (
            "I understood that you want to add a task, but I could not find the time.\n\n"
            "Try something like:\n\n"
            "`Add gym today from 7pm to 8pm`"
        )

    if not is_valid_time_range(start_time, end_time):
        return "The end time must be after the start time."

    clashes = check_time_clash(task_date, start_time, end_time)

    if clashes:
        clash_text = "### Timing Clash Detected\n\nThis task clashes with:\n\n"

        for clash in clashes:
            clash_text += (
                f"**{clash['title']}**\n\n"
                f"- **Time:** {clash['start_time']} to {clash['end_time']}\n"
                f"- **Status:** {clash['status']}\n\n"
            )

        return clash_text

    add_task(
        title=title,
        task_date=task_date,
        start_time=start_time,
        end_time=end_time,
        category="General",
        priority="Medium",
        reminder_minutes=30,
    )

    return (
        "### Task Added Successfully\n\n"
        f"**{title}**\n\n"
        f"- **Date:** {task_date}\n"
        f"- **Time:** {start_time} to {end_time}\n"
        f"- **Category:** General\n"
        f"- **Priority:** Medium\n"
        f"- **Reminder:** 30 minutes before"
    )


def handle_recurring_task(message):
    recurrence_type, weekday_number = detect_recurrence_type(message)
    recurring_dates = generate_recurring_dates(recurrence_type, weekday_number)

    start_time, end_time = extract_time_range(message)
    title = clean_task_title(message)

    if not start_time or not end_time:
        return (
            "I understood that you want to create a recurring routine, but I could not find the time.\n\n"
            "Try something like:\n\n"
            "`Add wake up every day from 7am to 7:30am`"
        )

    if not is_valid_time_range(start_time, end_time):
        return "The end time must be after the start time."

    added_dates = []
    skipped_dates = []

    for task_date in recurring_dates:
        clashes = check_time_clash(task_date, start_time, end_time)

        if clashes:
            skipped_dates.append(
                {
                    "date": task_date,
                    "clashes": clashes,
                }
            )
            continue

        add_task(
            title=title,
            task_date=task_date,
            start_time=start_time,
            end_time=end_time,
            category="Routine",
            priority="Medium",
            reminder_minutes=30,
        )

        added_dates.append(task_date)

    response = "### Recurring Routine Created\n\n"
    response += f"**{title}**\n\n"
    response += f"- **Time:** {start_time} to {end_time}\n"
    response += f"- **Category:** Routine\n"
    response += f"- **Reminder:** 30 minutes before\n\n"

    if recurrence_type == "daily":
        response += "- **Pattern:** Every day for the next 7 days\n\n"
    elif recurrence_type == "weekday":
        response += "- **Pattern:** Every weekday for the next 7 weekdays\n\n"
    elif recurrence_type == "weekly":
        weekday_name = [name for name, number in WEEKDAY_MAP.items() if number == weekday_number][0]
        response += f"- **Pattern:** Every {weekday_name.title()} for the next 4 occurrences\n\n"

    if added_dates:
        response += "### Added Dates\n\n"
        for added_date in added_dates:
            response += f"- {added_date}\n"

    if skipped_dates:
        response += "\n### Skipped Dates Because of Clashes\n\n"

        for skipped in skipped_dates:
            response += f"**{skipped['date']}**\n\n"
            for clash in skipped["clashes"]:
                response += f"- Clash with **{clash['title']}** from {clash['start_time']} to {clash['end_time']}\n"
            response += "\n"

    return response


def find_matching_task_for_action(message):
    """
    Finds a task for delete/complete actions.
    First checks if a Task ID is given.
    Otherwise, searches by title.
    """
    task_id = extract_task_id(message)

    if task_id:
        task = get_task_by_id(task_id)

        if not task:
            return None, f"I could not find a task with ID **{task_id}**."

        return task, None

    title_keyword = clean_task_title_for_action(message)
    task_date = detect_date_from_message(message)

    if not title_keyword:
        return None, "I could not identify which task you mean."

    matching_tasks = search_tasks_by_title(title_keyword, task_date)

    if not matching_tasks:
        return None, f"I could not find a task matching **{title_keyword}**."

    if len(matching_tasks) > 1:
        response = (
            "I found multiple matching tasks. Please use the Task ID for accuracy.\n\n"
        )
        response += format_tasks_for_chat(matching_tasks, "Matching Tasks")
        response += "\nExample: `delete task 12` or `complete task 12`"
        return None, response

    return matching_tasks[0], None


def find_matching_task_for_move(message):
    """
    Finds a task for move/reschedule actions.
    First checks if a Task ID is given.
    Otherwise, searches by title.
    """
    task_id = extract_task_id(message)

    if task_id:
        task = get_task_by_id(task_id)

        if not task:
            return None, f"I could not find a task with ID **{task_id}**."

        return task, None

    title_keyword = clean_task_title_for_move(message)

    if not title_keyword:
        return None, "I could not identify which task you want to move."

    matching_tasks = search_tasks_by_title(title_keyword)

    if not matching_tasks:
        return None, f"I could not find a task matching **{title_keyword}**."

    if len(matching_tasks) > 1:
        response = (
            "I found multiple matching tasks. Please use the Task ID for accuracy.\n\n"
        )
        response += format_tasks_for_chat(matching_tasks, "Matching Tasks")
        response += "\nExample: `move task 10 tomorrow from 7pm to 8pm`"
        return None, response

    return matching_tasks[0], None


def handle_delete_task(message):
    task, error_message = find_matching_task_for_action(message)

    if error_message:
        return error_message

    delete_task(task[0])

    return (
        "### Task Deleted Successfully\n\n"
        f"The following task was removed:\n\n"
        f"{format_single_task(task)}"
    )


def handle_complete_task(message):
    task, error_message = find_matching_task_for_action(message)

    if error_message:
        return error_message

    mark_task_completed(task[0])

    return (
        "### Task Marked as Completed\n\n"
        f"The following task is now completed:\n\n"
        f"{format_single_task(task)}"
    )


def handle_move_task(message):
    task, error_message = find_matching_task_for_move(message)

    if error_message:
        return error_message

    task_id, title, old_date, old_start, old_end, category, priority, reminder, status = task

    new_task_date = detect_date_or_default_today(message)
    new_start_time, new_end_time = extract_time_range(message)

    if not new_start_time or not new_end_time:
        return (
            "I understood that you want to move a task, but I could not find the new time.\n\n"
            "Try something like:\n\n"
            "`Move task 10 tomorrow from 7pm to 8pm`"
        )

    if not is_valid_time_range(new_start_time, new_end_time):
        return "The end time must be after the start time."

    clashes = check_time_clash(new_task_date, new_start_time, new_end_time)

    real_clashes = [clash for clash in clashes if clash["id"] != task_id]

    if real_clashes:
        clash_text = "### Cannot Move Task — Timing Clash Detected\n\nThe new time clashes with:\n\n"

        for clash in real_clashes:
            clash_text += (
                f"**{clash['title']}**\n\n"
                f"- **Time:** {clash['start_time']} to {clash['end_time']}\n"
                f"- **Status:** {clash['status']}\n\n"
            )

        return clash_text

    update_task_datetime(
        task_id=task_id,
        new_task_date=new_task_date,
        new_start_time=new_start_time,
        new_end_time=new_end_time,
    )

    return (
        "### Task Rescheduled Successfully\n\n"
        f"**{title}**\n\n"
        "### Previous Schedule\n\n"
        f"- **Date:** {old_date}\n"
        f"- **Time:** {old_start} to {old_end}\n\n"
        "### New Schedule\n\n"
        f"- **Date:** {new_task_date}\n"
        f"- **Time:** {new_start_time} to {new_end_time}"
    )


def handle_chat_message(message):
    """
    Main chatbot brain.
    This is still rule-based, but it understands more natural language.
    """
    message = message.lower().strip()

    if message in ["help", "commands", "what can you do"]:
        return help_message()

    if is_show_today_request(message):
        tasks = get_tasks_by_date(get_today_date())
        return format_tasks_for_chat(tasks, "Today's Schedule")

    if is_show_tomorrow_request(message):
        tasks = get_tasks_by_date(get_tomorrow_date())
        return format_tasks_for_chat(tasks, "Tomorrow's Schedule")

    if is_show_all_request(message):
        tasks = get_all_tasks()
        return format_tasks_for_chat(tasks, "All Tasks")

    # Move should be checked before add, because move commands also contain time ranges.
    if is_move_task_request(message):
        return handle_move_task(message)

    # Recurring should be checked before normal add.
    if is_recurring_task_request(message):
        return handle_recurring_task(message)

    if is_add_task_request(message):
        return handle_add_task(message)

    if is_delete_task_request(message):
        return handle_delete_task(message)

    if is_complete_task_request(message):
        return handle_complete_task(message)

    # Filters and search are checked after action commands.
    if is_search_task_request(message):
        return handle_search_tasks(message)

    if is_filter_status_request(message):
        return handle_filter_status(message)

    if is_filter_priority_request(message):
        return handle_filter_priority(message)

    if is_filter_category_request(message):
        return handle_filter_category(message)

    return (
        "I understood your message, but I am not fully trained for that command yet.\n\n"
        "Try saying:\n\n"
        "- What is my plan today?\n"
        "- Show pending tasks\n"
        "- Show routine tasks\n"
        "- Find gym\n"
        "- Add gym today from 7pm to 8pm\n"
        "- Complete task 12\n"
        "- Delete task 12\n"
        "- Move task 10 tomorrow from 7pm to 8pm\n\n"
        "Or type `help` to see what I can do."
    )