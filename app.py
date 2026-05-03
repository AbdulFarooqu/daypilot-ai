import streamlit as st
import pandas as pd
from datetime import date, datetime, time

from streamlit_autorefresh import st_autorefresh

from database import (
    create_tasks_table,
    add_task,
    get_tasks_by_date,
    get_all_tasks,
    delete_task,
    mark_task_completed,
    get_app_state,
    set_app_state,
)

from scheduler import check_time_clash, is_valid_time_range
from chatbot import handle_chat_message
from email_alerts import (
    send_test_email,
    check_and_send_task_reminders,
    send_daily_summary_email,
)


# Create database table when app starts
create_tasks_table()


st.set_page_config(
    page_title="DayPilot AI",
    page_icon="🗓️",
    layout="wide"
)


# Auto-refresh app every 60 seconds
refresh_count = st_autorefresh(
    interval=60 * 1000,
    key="daypilot_auto_refresh"
)


# Automatic task reminder checking
if "last_auto_reminder_check" not in st.session_state:
    st.session_state.last_auto_reminder_check = None

current_minute_key = datetime.now().strftime("%Y-%m-%d %H:%M")

if st.session_state.last_auto_reminder_check != current_minute_key:
    auto_result = check_and_send_task_reminders()
    st.session_state.last_auto_reminder_check = current_minute_key

    if auto_result["sent"] > 0:
        st.toast(
            f"DayPilot AI sent {auto_result['sent']} reminder email(s).",
            icon="📧"
        )


# Automatic daily schedule summary
SUMMARY_SEND_TIME = time(8, 0)  # 8:00 AM

now = datetime.now()
today_str = now.strftime("%Y-%m-%d")

last_daily_summary_sent_date = get_app_state(
    "last_daily_summary_sent_date",
    default=None
)

if (
    now.time() >= SUMMARY_SEND_TIME
    and last_daily_summary_sent_date != today_str
):
    success, message = send_daily_summary_email(today_str)

    if success:
        set_app_state("last_daily_summary_sent_date", today_str)
        last_daily_summary_sent_date = today_str

        st.toast(
            "DayPilot AI sent today's schedule summary email.",
            icon="📧"
        )


st.title("🗓️ DayPilot AI")
st.subheader("Personal Schedule Chatbot with Clash Detection and Email Alerts")


def tasks_to_dataframe(tasks):
    """
    Converts database task rows into a pandas DataFrame.
    """
    if not tasks:
        return pd.DataFrame(
            columns=[
                "ID",
                "Title",
                "Date",
                "Start Time",
                "End Time",
                "Category",
                "Priority",
                "Reminder Minutes",
                "Status",
            ]
        )

    return pd.DataFrame(
        tasks,
        columns=[
            "ID",
            "Title",
            "Date",
            "Start Time",
            "End Time",
            "Category",
            "Priority",
            "Reminder Minutes",
            "Status",
        ],
    )


def dataframe_to_csv_bytes(df):
    """
    Converts a DataFrame into CSV bytes for Streamlit download buttons.
    """
    return df.to_csv(index=False).encode("utf-8")


def get_today_task_stats():
    """
    Calculates simple dashboard statistics for today's tasks.
    """
    today_tasks = get_tasks_by_date(date.today().strftime("%Y-%m-%d"))

    total_tasks = len(today_tasks)
    completed_tasks = len([task for task in today_tasks if task[8] == "Completed"])
    pending_tasks = len([task for task in today_tasks if task[8] != "Completed"])

    return today_tasks, total_tasks, completed_tasks, pending_tasks


def get_next_upcoming_task(today_tasks):
    """
    Finds the next upcoming pending task for today.
    """
    current_time = datetime.now().time()

    upcoming_tasks = []

    for task in today_tasks:
        task_id, title, task_date, start_time, end_time, category, priority, reminder, status = task

        if status == "Completed":
            continue

        task_start_time = datetime.strptime(start_time, "%H:%M").time()

        if task_start_time >= current_time:
            upcoming_tasks.append(task)

    if not upcoming_tasks:
        return None

    upcoming_tasks.sort(key=lambda task: task[3])
    return upcoming_tasks[0]


def format_next_task_card(task):
    """
    Formats the next upcoming task for dashboard display.
    """
    if not task:
        return "No upcoming pending tasks for today."

    task_id, title, task_date, start_time, end_time, category, priority, reminder, status = task

    return (
        f"**{title}**\n\n"
        f"- **Time:** {start_time} to {end_time}\n"
        f"- **Category:** {category}\n"
        f"- **Priority:** {priority}\n"
        f"- **Reminder:** {reminder} minutes before\n"
        f"- **Status:** {status}"
    )


# Sidebar
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose a page",
    [
        "Dashboard",
        "Add Task",
        "Today Schedule",
        "All Tasks",
        "Chatbot",
        "Email Alerts",
        "Export",
    ]
)


# Page 0: Dashboard
if page == "Dashboard":
    st.header("Dashboard")

    today_tasks, total_tasks, completed_tasks, pending_tasks = get_today_task_stats()
    next_task = get_next_upcoming_task(today_tasks)

    st.write(
        "A quick overview of your day, your task progress, and your email automation status."
    )

    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

    with metric_col1:
        st.metric("Today's Tasks", total_tasks)

    with metric_col2:
        st.metric("Pending", pending_tasks)

    with metric_col3:
        st.metric("Completed", completed_tasks)

    with metric_col4:
        completion_rate = 0
        if total_tasks > 0:
            completion_rate = round((completed_tasks / total_tasks) * 100)
        st.metric("Completion", f"{completion_rate}%")

    st.divider()

    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("Next Upcoming Task")
        st.markdown(format_next_task_card(next_task))

    with right_col:
        st.subheader("Automation Status")

        latest_summary_date = get_app_state(
            "last_daily_summary_sent_date",
            default="Not sent yet"
        )

        st.write("**Automatic reminders:** Enabled")
        st.write("**Reminder check frequency:** Every 60 seconds")
        st.write("**Automatic daily summary:** Enabled")
        st.write("**Daily summary time:** 08:00 AM")
        st.write(f"**Last daily summary sent date:** {latest_summary_date}")
        st.write(f"**Last reminder check:** {st.session_state.last_auto_reminder_check}")

    st.divider()

    st.subheader("Today's Schedule Preview")

    today_df = tasks_to_dataframe(today_tasks)

    if today_df.empty:
        st.info("No tasks scheduled for today.")
    else:
        st.dataframe(today_df, use_container_width=True)

        st.download_button(
            label="Download Today's Schedule as CSV",
            data=dataframe_to_csv_bytes(today_df),
            file_name=f"daypilot_today_schedule_{today_str}.csv",
            mime="text/csv",
        )

    st.divider()

    st.subheader("Quick Actions")

    quick_col1, quick_col2, quick_col3 = st.columns(3)

    with quick_col1:
        if st.button("Go to Chatbot"):
            st.info("Use the sidebar to open Chatbot.")

    with quick_col2:
        if st.button("Send Today's Summary"):
            success, message = send_daily_summary_email(today_str)

            if success:
                st.success("Today's schedule summary email sent successfully.")
            else:
                st.error(message)

    with quick_col3:
        if st.button("Check Reminders Now"):
            result = check_and_send_task_reminders()
            st.write(f"Tasks checked: {result['checked']}")
            st.write(f"Reminder emails sent: {result['sent']}")

            for message in result["messages"]:
                if message.startswith("Reminder sent"):
                    st.success(message)
                elif message.startswith("Failed"):
                    st.error(message)
                else:
                    st.info(message)


# Page 1: Add Task
elif page == "Add Task":
    st.header("Add a New Task")

    with st.form("add_task_form"):
        title = st.text_input("Task Title", placeholder="Example: Apply for jobs")
        task_date = st.date_input("Date", value=date.today())
        start_time = st.time_input("Start Time")
        end_time = st.time_input("End Time")

        category = st.selectbox(
            "Category",
            ["General", "Study", "Work", "Job Hunt", "Health", "Personal", "Travel"]
        )

        priority = st.selectbox(
            "Priority",
            ["Low", "Medium", "High"]
        )

        reminder_minutes = st.selectbox(
            "Reminder Before Task",
            [0, 10, 15, 30, 60],
            index=3
        )

        submitted = st.form_submit_button("Add Task")

    if submitted:
        task_date_str = task_date.strftime("%Y-%m-%d")
        start_time_str = start_time.strftime("%H:%M")
        end_time_str = end_time.strftime("%H:%M")

        if not title.strip():
            st.error("Please enter a task title.")

        elif not is_valid_time_range(start_time_str, end_time_str):
            st.error("End time must be after start time.")

        else:
            clashes = check_time_clash(task_date_str, start_time_str, end_time_str)

            if clashes:
                st.error("This task clashes with existing task(s):")
                for clash in clashes:
                    st.warning(
                        f"{clash['title']} — {clash['start_time']} to {clash['end_time']}"
                    )
            else:
                add_task(
                    title=title.strip(),
                    task_date=task_date_str,
                    start_time=start_time_str,
                    end_time=end_time_str,
                    category=category,
                    priority=priority,
                    reminder_minutes=reminder_minutes,
                )
                st.success("Task added successfully!")


# Page 2: Today Schedule
elif page == "Today Schedule":
    st.header("Today's Schedule")

    today_str = date.today().strftime("%Y-%m-%d")
    tasks = get_tasks_by_date(today_str)
    df = tasks_to_dataframe(tasks)

    if df.empty:
        st.info("No tasks scheduled for today.")
    else:
        st.dataframe(df, use_container_width=True)

        st.download_button(
            label="Download Today's Schedule as CSV",
            data=dataframe_to_csv_bytes(df),
            file_name=f"daypilot_today_schedule_{today_str}.csv",
            mime="text/csv",
        )

        st.subheader("Update Task Status")
        task_id = st.number_input(
            "Enter Task ID to mark as completed",
            min_value=1,
            step=1
        )

        if st.button("Mark Completed"):
            mark_task_completed(task_id)
            st.success("Task marked as completed. Refresh or change page to see update.")


# Page 3: All Tasks
elif page == "All Tasks":
    st.header("All Tasks")

    tasks = get_all_tasks()
    df = tasks_to_dataframe(tasks)

    if df.empty:
        st.info("No tasks found.")
    else:
        st.dataframe(df, use_container_width=True)

        st.download_button(
            label="Download All Tasks as CSV",
            data=dataframe_to_csv_bytes(df),
            file_name="daypilot_all_tasks.csv",
            mime="text/csv",
        )

        st.subheader("Delete a Task")
        task_id = st.number_input(
            "Enter Task ID to delete",
            min_value=1,
            step=1
        )

        if st.button("Delete Task"):
            delete_task(task_id)
            st.success("Task deleted. Refresh or change page to see update.")


# Page 4: Chatbot
elif page == "Chatbot":
    st.header("Chat with DayPilot AI")

    st.write("You can speak naturally. Try:")
    st.code("What is my plan today?")
    st.code("Show pending tasks")
    st.code("Find gym")
    st.code("I have work tomorrow from 6pm to 11pm")
    st.code("Move task 10 tomorrow from 7pm to 8pm")
    st.code("Add wake up every day from 7am to 7:30am")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for chat in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(chat["user"])

        with st.chat_message("assistant"):
            st.markdown(chat["assistant"])

    user_message = st.chat_input("Type your schedule message here...")

    if user_message:
        response = handle_chat_message(user_message)

        st.session_state.chat_history.append(
            {
                "user": user_message,
                "assistant": response,
            }
        )

        with st.chat_message("user"):
            st.write(user_message)

        with st.chat_message("assistant"):
            st.markdown(response)

    if st.button("Clear Chat History"):
        st.session_state.chat_history = []
        st.rerun()


# Page 5: Email Alerts
elif page == "Email Alerts":
    st.header("Email Alerts Setup")

    st.write(
        "Use this page to test email setup, manage task reminders, and send schedule summaries."
    )

    st.info(
        "Automatic reminder checking is enabled while this app is running. "
        "The app refreshes every 60 seconds and checks whether any reminder emails should be sent."
    )

    st.subheader("1. Test Email Setup")

    if st.button("Send Test Email"):
        success, message = send_test_email()

        if success:
            st.success(message)
        else:
            st.error(message)

    st.divider()

    st.subheader("2. Manual Reminder Check")

    st.write(
        "You can still manually check today's pending tasks. "
        "If the current time is at or after the reminder time, DayPilot AI will send an email reminder."
    )

    if st.button("Check Reminder Emails Now"):
        result = check_and_send_task_reminders()

        st.write(f"Tasks checked: {result['checked']}")
        st.write(f"Reminder emails sent: {result['sent']}")

        for message in result["messages"]:
            if message.startswith("Reminder sent"):
                st.success(message)
            elif message.startswith("Failed"):
                st.error(message)
            else:
                st.info(message)

    st.divider()

    st.subheader("3. Send Daily Schedule Summary")

    st.write(
        "This sends an email summary of today's full schedule to your configured email address."
    )

    if st.button("Send Today's Schedule Summary"):
        today_str = date.today().strftime("%Y-%m-%d")
        success, message = send_daily_summary_email(today_str)

        if success:
            st.success("Today's schedule summary email sent successfully.")
        else:
            st.error(message)

    st.divider()

    st.subheader("4. Automatic Daily Summary Status")

    latest_summary_date = get_app_state(
        "last_daily_summary_sent_date",
        default="Not sent yet"
    )

    st.write("Automatic daily schedule summary is enabled.")
    st.write("Daily summary send time: 08:00 AM")
    st.write(f"Last daily summary sent date: {latest_summary_date}")

    st.divider()

    st.subheader("5. Automatic Reminder Status")

    st.write(f"Auto-refresh count: {refresh_count}")
    st.write(
        "Last automatic reminder check: "
        f"{st.session_state.last_auto_reminder_check}"
    )


# Page 6: Export
elif page == "Export":
    st.header("Export Schedule")

    st.write(
        "Download your schedule data as CSV files. "
        "These files can be opened in Excel, Google Sheets, or used for analysis."
    )

    today_tasks = get_tasks_by_date(date.today().strftime("%Y-%m-%d"))
    today_df = tasks_to_dataframe(today_tasks)

    all_tasks = get_all_tasks()
    all_tasks_df = tasks_to_dataframe(all_tasks)

    st.subheader("1. Export Today's Schedule")

    if today_df.empty:
        st.info("No tasks scheduled for today.")
    else:
        st.dataframe(today_df, use_container_width=True)

        st.download_button(
            label="Download Today's Schedule CSV",
            data=dataframe_to_csv_bytes(today_df),
            file_name=f"daypilot_today_schedule_{today_str}.csv",
            mime="text/csv",
        )

    st.divider()

    st.subheader("2. Export All Tasks")

    if all_tasks_df.empty:
        st.info("No tasks found.")
    else:
        st.dataframe(all_tasks_df, use_container_width=True)

        st.download_button(
            label="Download All Tasks CSV",
            data=dataframe_to_csv_bytes(all_tasks_df),
            file_name="daypilot_all_tasks.csv",
            mime="text/csv",
        )