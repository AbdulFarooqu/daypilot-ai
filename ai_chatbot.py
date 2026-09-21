from datetime import date, timedelta

from ollama_ai import understand_user_message_with_ai

import chatbot as rule_based_chatbot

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


def get_today_date():
    return date.today().strftime("%Y-%m-%d")


def get_tomorrow_date():
    return (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")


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


def get_task_from_ai_result(ai_result):
    """
    Finds a task using task_id first, then title.
    """
    task_id = ai_result.get("task_id")
    title = ai_result.get("title")

    if task_id:
        task = get_task_by_id(task_id)

        if not task:
            return None, f"I could not find a task with ID **{task_id}**."

        return task, None

    if title:
        matching_tasks = search_tasks_by_title(title)

        if not matching_tasks:
            return None, f"I could not find a task matching **{title}**."

        if len(matching_tasks) > 1:
            response = (
                "I found multiple matching tasks. Please use the Task ID for accuracy.\n\n"
            )
            response += format_tasks_for_chat(matching_tasks, "Matching Tasks")
            response += "\nExample: `delete task 12`, `complete task 12`, or `move task 12 tomorrow from 7pm to 8pm`"
            return None, response

        return matching_tasks[0], None

    return None, "I could not identify which task you mean."


def handle_ai_show_tasks(ai_result):
    """
    Handles AI parsed show_tasks intent.
    """
    date_filter = ai_result.get("date_filter")

    if date_filter == "today":
        tasks = get_tasks_by_date(get_today_date())
        return format_tasks_for_chat(tasks, "Today's Schedule")

    if date_filter == "tomorrow":
        tasks = get_tasks_by_date(get_tomorrow_date())
        return format_tasks_for_chat(tasks, "Tomorrow's Schedule")

    if date_filter == "all":
        tasks = get_all_tasks()
        return format_tasks_for_chat(tasks, "All Tasks")

    if date_filter == "pending":
        tasks = get_tasks_by_status("Pending")
        return format_tasks_for_chat(tasks, "Pending Tasks")

    if date_filter == "completed":
        tasks = get_tasks_by_status("Completed")
        return format_tasks_for_chat(tasks, "Completed Tasks")

    if date_filter == "routine":
        tasks = get_tasks_by_category("Routine")
        return format_tasks_for_chat(tasks, "Routine Tasks")

    if date_filter == "work":
        tasks = get_tasks_by_category("Work")
        return format_tasks_for_chat(tasks, "Work Tasks")

    if date_filter == "study":
        tasks = get_tasks_by_category("Study")
        return format_tasks_for_chat(tasks, "Study Tasks")

    if date_filter == "job_hunt":
        tasks = get_tasks_by_category("Job Hunt")
        return format_tasks_for_chat(tasks, "Job Hunt Tasks")

    if date_filter == "high_priority":
        tasks = get_tasks_by_priority("High")
        return format_tasks_for_chat(tasks, "High Priority Tasks")

    if date_filter == "medium_priority":
        tasks = get_tasks_by_priority("Medium")
        return format_tasks_for_chat(tasks, "Medium Priority Tasks")

    if date_filter == "low_priority":
        tasks = get_tasks_by_priority("Low")
        return format_tasks_for_chat(tasks, "Low Priority Tasks")

    tasks = get_all_tasks()
    return format_tasks_for_chat(tasks, "All Tasks")


def handle_ai_search_tasks(ai_result):
    """
    Handles AI parsed search_tasks intent.
    """
    keyword = ai_result.get("keyword")

    if not keyword:
        return "Please tell me what you want to search for. Example: `find gym`"

    tasks = search_tasks_general(keyword)
    return format_tasks_for_chat(tasks, f"Search Results for '{keyword}'")


def handle_ai_add_task(ai_result):
    """
    Handles AI parsed add_task intent.
    """
    title = ai_result.get("title")
    task_date = ai_result.get("date")
    start_time = ai_result.get("start_time")
    end_time = ai_result.get("end_time")

    if not title:
        return "I understood that you want to add a task, but I could not identify the task title."

    if not task_date:
        task_date = get_today_date()

    if not start_time or not end_time:
        return (
            "I understood that you want to add a task, but I could not identify the full time range.\n\n"
            "Try saying something like:\n\n"
            "`I need to prepare for interviews tomorrow morning for two hours`\n\n"
            "or\n\n"
            "`Add gym tomorrow from 7pm to 8pm`"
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
        "### Task Added Successfully Using AI Understanding\n\n"
        f"**{title}**\n\n"
        f"- **Date:** {task_date}\n"
        f"- **Time:** {start_time} to {end_time}\n"
        f"- **Category:** General\n"
        f"- **Priority:** Medium\n"
        f"- **Reminder:** 30 minutes before"
    )


def handle_ai_delete_task(ai_result):
    """
    Handles AI parsed delete_task intent.
    """
    task, error_message = get_task_from_ai_result(ai_result)

    if error_message:
        return error_message

    delete_task(task[0])

    return (
        "### Task Deleted Successfully\n\n"
        f"The following task was removed:\n\n"
        f"{format_single_task(task)}"
    )


def handle_ai_complete_task(ai_result):
    """
    Handles AI parsed complete_task intent.
    """
    task, error_message = get_task_from_ai_result(ai_result)

    if error_message:
        return error_message

    mark_task_completed(task[0])

    return (
        "### Task Marked as Completed\n\n"
        f"The following task is now completed:\n\n"
        f"{format_single_task(task)}"
    )


def handle_ai_move_task(ai_result):
    """
    Handles AI parsed move_task intent.
    """
    task, error_message = get_task_from_ai_result(ai_result)

    if error_message:
        return error_message

    task_id, title, old_date, old_start, old_end, category, priority, reminder, status = task

    new_task_date = ai_result.get("date") or get_today_date()
    new_start_time = ai_result.get("start_time")
    new_end_time = ai_result.get("end_time")

    if not new_start_time or not new_end_time:
        return (
            "I understood that you want to move a task, but I could not identify the new time.\n\n"
            "Try saying:\n\n"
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
        "### Task Rescheduled Successfully Using AI Understanding\n\n"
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
    Main AI-enhanced chatbot handler.

    First:
    - Try Ollama AI understanding.

    Fallback:
    - If AI fails, use the old rule-based chatbot.
    """
    try:
        ai_result = understand_user_message_with_ai(message)
    except Exception as error:
        return rule_based_chatbot.handle_chat_message(message)

    intent = ai_result.get("intent")

    if intent == "ollama_error":
        return (
            "Ollama is not available right now, so I used the backup chatbot.\n\n"
            + rule_based_chatbot.handle_chat_message(message)
        )

    if intent == "add_task":
        return handle_ai_add_task(ai_result)

    if intent == "show_tasks":
        return handle_ai_show_tasks(ai_result)

    if intent == "search_tasks":
        return handle_ai_search_tasks(ai_result)

    if intent == "delete_task":
        return handle_ai_delete_task(ai_result)

    if intent == "complete_task":
        return handle_ai_complete_task(ai_result)

    if intent == "move_task":
        return handle_ai_move_task(ai_result)

    # If AI does not understand, use the original chatbot.
    return rule_based_chatbot.handle_chat_message(message)