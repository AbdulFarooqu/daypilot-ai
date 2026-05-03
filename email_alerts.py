import os
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
from dotenv import load_dotenv

from database import (
    get_tasks_for_reminders,
    mark_reminder_sent,
    get_tasks_by_date,
)


# Load email settings from .env file
load_dotenv()

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")


def send_email(subject, body, receiver_email=None):
    """
    Sends an email using Gmail SMTP.

    The sender email and app password are loaded from the .env file.
    If receiver_email is not provided, EMAIL_RECEIVER from .env will be used.
    """
    if receiver_email is None:
        receiver_email = EMAIL_RECEIVER

    if not EMAIL_ADDRESS or not EMAIL_APP_PASSWORD or not receiver_email:
        return False, "Email settings are missing. Please check your .env file."

    try:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = EMAIL_ADDRESS
        message["To"] = receiver_email
        message.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
            smtp.send_message(message)

        return True, "Email sent successfully."

    except Exception as error:
        return False, f"Email failed: {error}"


def send_test_email():
    """
    Sends a test email to confirm that the email setup is working.
    """
    subject = "DayPilot AI Test Email"

    body = """
Hi Abdul,

This is a test email from DayPilot AI.

Your email alert setup is working successfully.

Regards,
DayPilot AI
"""

    return send_email(subject, body)


def send_task_reminder_email(task):
    """
    Sends an email reminder for one task.
    """
    task_id, title, task_date, start_time, end_time, category, priority, reminder_minutes, status, reminder_sent = task

    subject = f"Reminder: {title} starts soon"

    body = f"""
Hi Abdul,

This is a reminder from DayPilot AI.

Your task is coming up:

Task: {title}
Date: {task_date}
Time: {start_time} to {end_time}
Category: {category}
Priority: {priority}
Reminder: {reminder_minutes} minutes before

Stay focused and complete it on time.

Regards,
DayPilot AI
"""

    return send_email(subject, body)


def check_and_send_task_reminders():
    """
    Checks today's tasks and sends reminder emails if reminder time has arrived.

    Reminder logic:
    - If a task starts at 19:00
    - And reminder_minutes is 30
    - Reminder time is 18:30
    - If current time is after reminder time and before task end time, send email

    The reminder is sent only once because reminder_sent is updated after sending.
    """
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")

    tasks = get_tasks_for_reminders(today_str)

    if not tasks:
        return {
            "checked": 0,
            "sent": 0,
            "messages": ["No pending reminders found for today."]
        }

    sent_count = 0
    messages = []

    for task in tasks:
        task_id, title, task_date, start_time, end_time, category, priority, reminder_minutes, status, reminder_sent = task

        task_start = datetime.strptime(f"{task_date} {start_time}", "%Y-%m-%d %H:%M")
        task_end = datetime.strptime(f"{task_date} {end_time}", "%Y-%m-%d %H:%M")

        reminder_minutes = reminder_minutes or 0
        reminder_time = task_start - timedelta(minutes=reminder_minutes)

        if reminder_time <= now <= task_end:
            success, email_message = send_task_reminder_email(task)

            if success:
                mark_reminder_sent(task_id)
                sent_count += 1
                messages.append(f"Reminder sent for: {title}")
            else:
                messages.append(f"Failed to send reminder for {title}: {email_message}")

        else:
            messages.append(
                f"Not time yet for: {title} "
                f"(Reminder time: {reminder_time.strftime('%H:%M')})"
            )

    return {
        "checked": len(tasks),
        "sent": sent_count,
        "messages": messages
    }


def build_daily_summary_email(task_date=None):
    """
    Builds the email body for the daily schedule summary.
    If task_date is not provided, today's date is used.
    """
    if task_date is None:
        task_date = datetime.now().strftime("%Y-%m-%d")

    tasks = get_tasks_by_date(task_date)

    if not tasks:
        return f"""
Hi Abdul,

You have no tasks scheduled for {task_date}.

This could be a good day to plan your priorities or add new activities into DayPilot AI.

Regards,
DayPilot AI
"""

    body = f"""
Hi Abdul,

Here is your schedule for {task_date}:

"""

    for index, task in enumerate(tasks, start=1):
        task_id, title, task_date, start_time, end_time, category, priority, reminder_minutes, status = task

        body += f"""
{index}. {title}
   Time: {start_time} to {end_time}
   Category: {category}
   Priority: {priority}
   Status: {status}
   Reminder: {reminder_minutes} minutes before

"""

    body += """
Have a productive day.

Regards,
DayPilot AI
"""

    return body


def send_daily_summary_email(task_date=None):
    """
    Sends today's schedule summary email.
    """
    if task_date is None:
        task_date = datetime.now().strftime("%Y-%m-%d")

    subject = f"DayPilot AI — Schedule Summary for {task_date}"
    body = build_daily_summary_email(task_date)

    return send_email(subject, body)