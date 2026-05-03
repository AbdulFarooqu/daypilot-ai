from datetime import datetime
from database import get_tasks_by_date


def convert_time_to_minutes(time_string):
    """
    Converts a time string like '09:30' into minutes.
    Example: 09:30 becomes 570 minutes.
    """
    time_object = datetime.strptime(time_string, "%H:%M").time()
    return time_object.hour * 60 + time_object.minute


def is_valid_time_range(start_time, end_time):
    """
    Checks whether the end time is after the start time.
    """
    start_minutes = convert_time_to_minutes(start_time)
    end_minutes = convert_time_to_minutes(end_time)

    return end_minutes > start_minutes


def check_time_clash(task_date, new_start_time, new_end_time):
    """
    Checks whether a new task clashes with existing tasks on the same date.

    Clash rule:
    new_start < existing_end AND new_end > existing_start
    """
    existing_tasks = get_tasks_by_date(task_date)

    new_start = convert_time_to_minutes(new_start_time)
    new_end = convert_time_to_minutes(new_end_time)

    clashes = []

    for task in existing_tasks:
        task_id, title, date, start_time, end_time, category, priority, reminder, status = task

        existing_start = convert_time_to_minutes(start_time)
        existing_end = convert_time_to_minutes(end_time)

        if new_start < existing_end and new_end > existing_start:
            clashes.append(
                {
                    "id": task_id,
                    "title": title,
                    "date": date,
                    "start_time": start_time,
                    "end_time": end_time,
                    "category": category,
                    "priority": priority,
                    "status": status,
                }
            )

    return clashes