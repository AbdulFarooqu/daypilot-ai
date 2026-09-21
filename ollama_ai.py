import json
import urllib.request
import urllib.error
from datetime import date, timedelta


OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:3b"


def get_date_context():
    """
    Builds a rich date context for the AI prompt.
    Includes today, tomorrow, current weekday name, the next occurrence of every
    weekday (always at least 1 day ahead), next-week Monday, and the current year
    for resolving specific dates like "15 June".
    """
    today = date.today()
    tomorrow = today + timedelta(days=1)
    today_weekday = today.weekday()  # 0=Monday … 6=Sunday

    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    today_name = day_names[today_weekday]

    # Next occurrence of each weekday — always at least 1 day ahead
    next_dates = {}
    for i, name in enumerate(day_names):
        days_ahead = i - today_weekday
        if days_ahead <= 0:
            days_ahead += 7
        next_dates[name] = today + timedelta(days=days_ahead)

    # Next calendar week starts on the Monday after this week
    next_week_monday = today + timedelta(days=7 - today_weekday)

    return {
        "today": today.strftime("%Y-%m-%d"),
        "tomorrow": tomorrow.strftime("%Y-%m-%d"),
        "today_name": today_name,
        "current_year": str(today.year),
        "next_monday": next_dates["Monday"].strftime("%Y-%m-%d"),
        "next_tuesday": next_dates["Tuesday"].strftime("%Y-%m-%d"),
        "next_wednesday": next_dates["Wednesday"].strftime("%Y-%m-%d"),
        "next_thursday": next_dates["Thursday"].strftime("%Y-%m-%d"),
        "next_friday": next_dates["Friday"].strftime("%Y-%m-%d"),
        "next_saturday": next_dates["Saturday"].strftime("%Y-%m-%d"),
        "next_sunday": next_dates["Sunday"].strftime("%Y-%m-%d"),
        "next_week_monday": next_week_monday.strftime("%Y-%m-%d"),
    }


def extract_json_from_text(text):
    """
    Extracts the first JSON object from the model response.
    Ollama may sometimes return extra explanation text, so this function
    tries to safely find the JSON part only.
    """
    if not text:
        return None

    start_index = text.find("{")
    end_index = text.rfind("}")

    if start_index == -1 or end_index == -1 or end_index <= start_index:
        return None

    json_text = text[start_index:end_index + 1]

    try:
        return json.loads(json_text)
    except json.JSONDecodeError:
        return None


def ask_ollama(prompt):
    """
    Sends a prompt to Ollama and returns the raw text response.
    """
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1
        }
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response_data = response.read().decode("utf-8")
            parsed_response = json.loads(response_data)
            return parsed_response.get("response", "")

    except urllib.error.URLError as error:
        return f"OLLAMA_ERROR: Could not connect to Ollama. Details: {error}"

    except Exception as error:
        return f"OLLAMA_ERROR: {error}"


def normalize_ai_result(parsed_json):
    """
    Cleans and normalizes Ollama JSON output.

    This helps protect the app from imperfect model outputs.
    """
    if not isinstance(parsed_json, dict):
        return {"intent": "unknown"}

    intent = parsed_json.get("intent", "unknown")

    normalized = {
        "intent": intent,
        "title": parsed_json.get("title"),
        "task_id": parsed_json.get("task_id"),
        "date": parsed_json.get("date"),
        "start_time": parsed_json.get("start_time"),
        "end_time": parsed_json.get("end_time"),
        "date_filter": parsed_json.get("date_filter"),
        "keyword": parsed_json.get("keyword"),
    }

    # Sometimes the model may return "duration" instead of calculating end_time.
    # For now, if start_time or end_time is not a clean string, set it to None.
    if not isinstance(normalized["start_time"], str):
        normalized["start_time"] = None

    if not isinstance(normalized["end_time"], str):
        normalized["end_time"] = None

    if normalized["start_time"] == "":
        normalized["start_time"] = None

    if normalized["end_time"] == "":
        normalized["end_time"] = None

    if normalized["date"] == "":
        normalized["date"] = None

    if normalized["title"] == "":
        normalized["title"] = None

    if normalized["keyword"] == "":
        normalized["keyword"] = None

    return normalized


def understand_user_message_with_ai(user_message):
    """
    Uses Ollama to convert a natural language message into a structured action.

    Supported intents:
    - add_task
    - show_tasks
    - delete_task
    - complete_task
    - move_task
    - search_tasks
    - unknown
    """
    date_context = get_date_context()

    system_prompt = f"""
You are a strict JSON parser for a personal schedule app called DayPilot AI.

Your only job is to convert the user's message into exactly one valid JSON object.

Return JSON only.
Do not explain.
Do not use markdown.
Do not include comments.
Do not include extra text before or after JSON.

--- DATE REFERENCE ---
Today is: {date_context["today"]} ({date_context["today_name"]})
Tomorrow is: {date_context["tomorrow"]}
Current year: {date_context["current_year"]}

Upcoming weekday dates:
- Next Monday: {date_context["next_monday"]}
- Next Tuesday: {date_context["next_tuesday"]}
- Next Wednesday: {date_context["next_wednesday"]}
- Next Thursday: {date_context["next_thursday"]}
- Next Friday: {date_context["next_friday"]}
- Next Saturday: {date_context["next_saturday"]}
- Next Sunday: {date_context["next_sunday"]}
- Next week (starts Monday): {date_context["next_week_monday"]}
----------------------

Allowed intents:
- add_task
- show_tasks
- delete_task
- complete_task
- move_task
- search_tasks
- unknown

Required JSON format:

For add_task:
{{
  "intent": "add_task",
  "title": "Task title",
  "task_id": null,
  "date": "YYYY-MM-DD",
  "start_time": "HH:MM",
  "end_time": "HH:MM",
  "date_filter": null,
  "keyword": null
}}

For show_tasks:
{{
  "intent": "show_tasks",
  "title": null,
  "task_id": null,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": "today",
  "keyword": null
}}

For delete_task:
{{
  "intent": "delete_task",
  "title": "Task title or null",
  "task_id": 12,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": null
}}

For complete_task:
{{
  "intent": "complete_task",
  "title": "Task title or null",
  "task_id": 12,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": null
}}

For move_task:
{{
  "intent": "move_task",
  "title": "Task title or null",
  "task_id": 10,
  "date": "YYYY-MM-DD",
  "start_time": "HH:MM",
  "end_time": "HH:MM",
  "date_filter": null,
  "keyword": null
}}

For search_tasks:
{{
  "intent": "search_tasks",
  "title": null,
  "task_id": null,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": "search keyword"
}}

Rules:
- Always use 24-hour time format HH:MM.
- Always use full date format YYYY-MM-DD.
- If the user says "today", use {date_context["today"]}.
- If the user says "tomorrow", use {date_context["tomorrow"]}.
- If the user says "next Monday", use {date_context["next_monday"]}.
- If the user says "next Tuesday", use {date_context["next_tuesday"]}.
- If the user says "next Wednesday", use {date_context["next_wednesday"]}.
- If the user says "next Thursday", use {date_context["next_thursday"]}.
- If the user says "next Friday", use {date_context["next_friday"]}.
- If the user says "next Saturday", use {date_context["next_saturday"]}.
- If the user says "next Sunday", use {date_context["next_sunday"]}.
- If the user says "this weekend" or just "weekend", use {date_context["next_saturday"]} (Saturday).
- If the user says "next week" without specifying a day, use {date_context["next_week_monday"]}.
- If the user says a specific date like "15 June" or "June 15" or "15th June", build the date as {date_context["current_year"]}-MM-DD using the correct month number (January=01, February=02, March=03, April=04, May=05, June=06, July=07, August=08, September=09, October=10, November=11, December=12).
- If no date is mentioned for add_task, use {date_context["today"]}.
- If no date is mentioned for move_task, use {date_context["today"]}.
- If task ID is mentioned, extract it as a number.
- If task ID is not mentioned, use null.
- If title is unknown, use null.
- If time is unknown, use null.
- If user says "morning" and gives duration but no exact time, use start_time "09:00".
- If user says "afternoon" and gives duration but no exact time, use start_time "14:00".
- If user says "evening" and gives duration but no exact time, use start_time "18:00".
- If user says "night" and gives duration but no exact time, use start_time "20:00".
- If user gives "for two hours", calculate end_time by adding two hours to start_time.
- If user gives "for one hour", calculate end_time by adding one hour to start_time.
- If user gives "for 30 minutes", calculate end_time by adding 30 minutes to start_time.
- If user says "find", "search", or "look for", use search_tasks.
- If user asks for pending tasks, date_filter should be "pending".
- If user asks for completed tasks, date_filter should be "completed".
- If user asks for routine tasks, date_filter should be "routine".
- If user asks for work tasks, date_filter should be "work".
- If user asks for study tasks, date_filter should be "study".
- If user asks for job hunt or job tasks, date_filter should be "job_hunt".
- If user asks for high priority tasks, date_filter should be "high_priority".
- If user asks for medium priority tasks, date_filter should be "medium_priority".
- If user asks for low priority tasks, date_filter should be "low_priority".
- If user asks for today's tasks, date_filter should be "today".
- If user asks for tomorrow's tasks, date_filter should be "tomorrow".
- If user asks for all tasks, date_filter should be "all".

Examples:

User: I need to prepare for interviews tomorrow morning for two hours
{{
  "intent": "add_task",
  "title": "Prepare for interviews",
  "task_id": null,
  "date": "{date_context["tomorrow"]}",
  "start_time": "09:00",
  "end_time": "11:00",
  "date_filter": null,
  "keyword": null
}}

User: I want to go gym today evening for one hour
{{
  "intent": "add_task",
  "title": "Go gym",
  "task_id": null,
  "date": "{date_context["today"]}",
  "start_time": "18:00",
  "end_time": "19:00",
  "date_filter": null,
  "keyword": null
}}

User: Add gym next Monday from 7pm to 8pm
{{
  "intent": "add_task",
  "title": "Gym",
  "task_id": null,
  "date": "{date_context["next_monday"]}",
  "start_time": "19:00",
  "end_time": "20:00",
  "date_filter": null,
  "keyword": null
}}

User: I have a dentist appointment on 15 June from 10am to 11am
{{
  "intent": "add_task",
  "title": "Dentist appointment",
  "task_id": null,
  "date": "{date_context["current_year"]}-06-15",
  "start_time": "10:00",
  "end_time": "11:00",
  "date_filter": null,
  "keyword": null
}}

User: Add workout this weekend from 8am to 9am
{{
  "intent": "add_task",
  "title": "Workout",
  "task_id": null,
  "date": "{date_context["next_saturday"]}",
  "start_time": "08:00",
  "end_time": "09:00",
  "date_filter": null,
  "keyword": null
}}

User: Schedule a team meeting next week from 2pm to 3pm
{{
  "intent": "add_task",
  "title": "Team meeting",
  "task_id": null,
  "date": "{date_context["next_week_monday"]}",
  "start_time": "14:00",
  "end_time": "15:00",
  "date_filter": null,
  "keyword": null
}}

User: show me my pending tasks
{{
  "intent": "show_tasks",
  "title": null,
  "task_id": null,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": "pending",
  "keyword": null
}}

User: delete task 12
{{
  "intent": "delete_task",
  "title": null,
  "task_id": 12,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": null
}}

User: mark task 8 as completed
{{
  "intent": "complete_task",
  "title": null,
  "task_id": 8,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": null
}}

User: move task 10 tomorrow from 7pm to 8pm
{{
  "intent": "move_task",
  "title": null,
  "task_id": 10,
  "date": "{date_context["tomorrow"]}",
  "start_time": "19:00",
  "end_time": "20:00",
  "date_filter": null,
  "keyword": null
}}

User: move task 5 to next Friday from 3pm to 4pm
{{
  "intent": "move_task",
  "title": null,
  "task_id": 5,
  "date": "{date_context["next_friday"]}",
  "start_time": "15:00",
  "end_time": "16:00",
  "date_filter": null,
  "keyword": null
}}

User: find gym
{{
  "intent": "search_tasks",
  "title": null,
  "task_id": null,
  "date": null,
  "start_time": null,
  "end_time": null,
  "date_filter": null,
  "keyword": "gym"
}}

Now parse this user message:
{user_message}
"""

    raw_response = ask_ollama(system_prompt)

    if raw_response.startswith("OLLAMA_ERROR"):
        return {
            "intent": "ollama_error",
            "error": raw_response
        }

    parsed_json = extract_json_from_text(raw_response)

    if parsed_json is None:
        return {
            "intent": "unknown",
            "raw_response": raw_response
        }

    return normalize_ai_result(parsed_json)


def test_ollama_parser():
    """
    Simple test function. This is useful for checking the parser manually.
    """
    test_messages = [
        # Existing patterns
        "I need to prepare for interviews tomorrow morning for two hours",
        "I want to go gym today evening for one hour",
        "show me my pending tasks",
        "delete task 12",
        "mark task 8 as completed",
        "move task 10 tomorrow from 7pm to 8pm",
        "find gym",
        "search apply for jobs",
        # Relative date patterns
        "Add gym next Monday from 7pm to 8pm",
        "I have a dentist appointment on 15 June from 10am to 11am",
        "Schedule a team meeting next week from 2pm to 3pm",
        "Add workout this weekend from 8am to 9am",
        "Move task 5 to next Friday from 3pm to 4pm",
    ]

    for message in test_messages:
        print("=" * 80)
        print("User message:", message)
        print("AI parsed result:")
        print(understand_user_message_with_ai(message))


if __name__ == "__main__":
    test_ollama_parser()