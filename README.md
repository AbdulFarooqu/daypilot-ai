# DayPilot AI

**A personal scheduling assistant you can talk to.** DayPilot AI lets you manage your day in plain English, by typing or speaking. A local language model turns messages like "Add gym tomorrow from 7pm to 8pm" into structured actions, checks for time clashes, and stores everything in SQLite. It also sends email reminders and a daily summary.

Everything runs on your own machine. The language model (Ollama) and the speech recognition (Whisper) are both local, so your schedule is never sent to a third-party AI service.

Built with Python and Streamlit as a portfolio project to demonstrate practical work in LLM integration, automation, data handling and user-focused application design.

---

## Features

- **Natural language task management.** Add, view, search, move, complete and delete tasks by chatting.
- **AI intent parsing.** A local Ollama `llama3.2:3b` model converts each message into a structured JSON action (intent, title, date, times, filters). Relative dates such as "tomorrow", "next Friday" and "this weekend" are resolved against today's date.
- **Whisper voice input.** Record a command in the browser and it is transcribed locally with OpenAI Whisper, using a scheduling-specific vocabulary prompt to improve accuracy on times and days.
- **Clash detection.** New and moved tasks are checked against existing tasks on the same date, and overlaps are reported instead of saved.
- **Email reminders.** Each task can have a reminder (0, 10, 15, 30 or 60 minutes before). Reminder emails are sent once per task through Gmail SMTP.
- **Daily summary email.** A summary of the day's schedule is sent automatically after 08:00, once per day.
- **Dashboard.** Shows today's task count, pending and completed totals, a completion rate, the next upcoming task, and automation status.
- **CSV export.** Download today's schedule or all tasks.
- **Graceful fallback.** If Ollama is unavailable or does not understand a message, the request is handled by a rule-based chatbot, so the app keeps working.
- **Recurring routines.** The rule-based chatbot supports phrases like "add wake up every day from 7am to 7:30am" (daily, weekday and weekly patterns).

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python |
| UI | Streamlit, streamlit-autorefresh, custom CSS |
| Database | SQLite (`schedule.db`) |
| Language model | Ollama running `llama3.2:3b` locally |
| Speech to text | OpenAI Whisper (`small` model), ffmpeg |
| Email | Gmail SMTP over SSL, python-dotenv |
| Data | pandas |

## Architecture

```text
                          app.py  (Streamlit UI, auto-refresh,
                             |     reminder and summary triggers)
       +---------------------+----------------------+
       |                     |                      |
 voice_input.py         ai_chatbot.py          email_alerts.py
 (Whisper STT)          (AI chat handler)      (Gmail SMTP)
       |                     |                      |
       +--> text --> ai_chatbot.py                  |
                             |                      |
              +--------------+---------------+      |
              |                              |      |
        ollama_ai.py                    chatbot.py  |
        (Ollama HTTP client,            (rule-based |
         JSON intent parsing)            fallback)  |
              |                              |      |
              +--------------+---------------+------+
                             |
                   database.py + scheduler.py
                   (SQLite CRUD, time validation, clash checks)
```

**How a message flows.** The chat page in `app.py` sends typed text, or Whisper's transcription of a voice recording, to `ai_chatbot.handle_chat_message`. That function asks `ollama_ai.py` to parse the message into an intent. It then runs the matching action against the database. If Ollama is unreachable or the intent is unknown, the message goes to the original rule-based `chatbot.py` instead.

| File | Role |
|---|---|
| `app.py` | Streamlit interface with seven pages: Dashboard, Add Task, Today's Schedule, All Tasks, Chatbot, Email Alerts, Export. Also runs the 60 second auto-refresh, reminder checks and the daily summary. |
| `ai_chatbot.py` | AI-first chat handler that maps parsed intents to database actions and falls back to the rule-based bot. |
| `ollama_ai.py` | Ollama client. Builds a date-aware prompt, requests JSON, extracts and normalises the result. |
| `voice_input.py` | Loads Whisper once and transcribes audio recorded in the browser. |
| `chatbot.py` | Rule-based chatbot used as the fallback. Also handles recurring routines. |
| `database.py` | SQLite layer for tasks and app state (CRUD, search, reminder queries). |
| `scheduler.py` | Time range validation and clash detection. |
| `email_alerts.py` | Test email, task reminders and daily summary through Gmail SMTP. |
| `.streamlit/config.toml` | Dark theme settings. |

## Setup

**Prerequisites:** Python 3.9 or newer, [Ollama](https://ollama.com), [ffmpeg](https://ffmpeg.org), and a Gmail account with an [App Password](https://support.google.com/accounts/answer/185833) (requires 2-step verification).

1. **Clone the repository**

   ```bash
   git clone https://github.com/AbdulFarooqu/daypilot-ai.git
   cd daypilot-ai
   ```

2. **Create and activate a virtual environment**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Python dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Install Ollama and pull the model.** Make sure the Ollama app or server is running.

   ```bash
   ollama pull llama3.2:3b
   ```

5. **Install ffmpeg** (needed by Whisper). On macOS:

   ```bash
   brew install ffmpeg
   ```

6. **Create a `.env` file** in the project root with these keys and your own values. This file is git-ignored and must never be committed.

   ```text
   EMAIL_ADDRESS=
   EMAIL_APP_PASSWORD=
   EMAIL_RECEIVER=
   ```

7. **Run the app**

   ```bash
   streamlit run app.py
   ```

   Then open http://localhost:8501. The first voice command downloads and loads the Whisper model, so it takes longer than later ones. The SQLite database is created automatically on first run.

## Example Commands

Type these in the Chatbot page, or say them with the microphone:

```text
What is my plan today?
Show pending tasks
Add gym tomorrow from 7pm to 8pm
I need to prepare for interviews tomorrow morning for two hours
Add a team meeting next week from 2pm to 3pm
Move task 10 tomorrow from 7pm to 8pm
Complete task 8
Delete task 12
Find gym
Show high priority tasks
Add wake up every day from 7am to 7:30am
```

## Design Notes

- **Local first.** No cloud AI calls. The model and transcription run on your machine, and only email goes over the network.
- **Structured output from an LLM.** The prompt requires a fixed JSON schema, and the response is extracted and normalised before use, so malformed model output falls back safely instead of crashing.
- **Secrets stay out of the repo.** Email credentials are read from `.env`, and both `.env` and `schedule.db` are git-ignored.
- **Reminders run while the app is open.** The app refreshes every 60 seconds and checks for due reminders on each refresh. Each reminder is sent once.

## Roadmap

- Validate and repair time and date values returned by the model before they reach the database.
- Move reminders and the daily summary into a background scheduler so they no longer depend on an open browser session.
- Let chat commands set category, priority and reminder time (AI-added tasks currently use General, Medium and 30 minutes).
- Add unit tests for clash detection, date parsing and the intent normaliser.
- Support recurring routines in the AI path, not just the rule-based fallback.
- Add Docker packaging and screenshots to the documentation.
