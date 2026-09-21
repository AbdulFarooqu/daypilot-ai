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
from ai_chatbot import handle_chat_message
from voice_input import transcribe_audio
from email_alerts import (
    send_test_email,
    check_and_send_task_reminders,
    send_daily_summary_email,
)


create_tasks_table()


st.set_page_config(
    page_title="DayPilot AI",
    page_icon="🗓️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* Global font */
.stApp, .stApp * {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Main content padding */
.main .block-container {
    padding: 2rem 2.5rem 3rem 2.5rem !important;
    max-width: 1400px !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #080D18 0%, #0D1220 50%, #111827 100%) !important;
    border-right: 1px solid #1E293B !important;
}

section[data-testid="stSidebar"] > div:first-child {
    padding-top: 0 !important;
}

/* Radio nav items */
.stRadio > label { display: none; }

div[data-testid="stRadio"] > div {
    gap: 2px !important;
}

div[data-testid="stRadio"] label {
    padding: 0.65rem 1rem !important;
    border-radius: 10px !important;
    color: #64748B !important;
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    cursor: pointer !important;
    transition: all 0.2s ease !important;
    width: 100% !important;
}

div[data-testid="stRadio"] label:hover {
    background: #1E293B !important;
    color: #CBD5E1 !important;
}

div[data-testid="stRadio"] label[data-baseweb] {
    background: transparent !important;
}

/* Hide the circle from radio buttons */
div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] {
    font-size: 0.88rem;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.55rem 1.4rem !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    letter-spacing: 0.02em !important;
    transition: all 0.25s ease !important;
    box-shadow: 0 4px 15px rgba(79, 70, 229, 0.35) !important;
}

.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 25px rgba(79, 70, 229, 0.5) !important;
}

.stButton > button:active {
    transform: translateY(0px) !important;
}

/* ── Download button ── */
[data-testid="stDownloadButton"] > button {
    background: linear-gradient(135deg, #059669 0%, #0D9488 100%) !important;
    box-shadow: 0 4px 15px rgba(5, 150, 105, 0.35) !important;
}

[data-testid="stDownloadButton"] > button:hover {
    box-shadow: 0 8px 25px rgba(5, 150, 105, 0.5) !important;
}

/* ── Form elements ── */
.stTextInput > div > div > input,
.stNumberInput > div > div > input {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #F1F5F9 !important;
    font-size: 0.9rem !important;
}

.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: #6366F1 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
}

div[data-baseweb="select"] > div {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #F1F5F9 !important;
}

div[data-baseweb="select"] > div:focus-within {
    border-color: #6366F1 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
}

/* ── Alerts ── */
div[data-testid="stAlert"] {
    border-radius: 12px !important;
    border-width: 0 0 0 4px !important;
}

/* ── Divider ── */
hr {
    border-color: #1E293B !important;
    margin: 1.5rem 0 !important;
}

/* ── Chat messages ── */
[data-testid="stChatMessage"] {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 16px !important;
    margin-bottom: 0.75rem !important;
    padding: 1rem 1.25rem !important;
}

[data-testid="stChatInput"] textarea {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 12px !important;
    color: #F1F5F9 !important;
}

[data-testid="stChatInput"] > div {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 14px !important;
}

/* ── Data frame ── */
[data-testid="stDataFrame"] {
    border-radius: 14px !important;
    overflow: hidden !important;
    border: 1px solid #1E293B !important;
}

/* ── Progress bar ── */
[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, #6366F1, #8B5CF6) !important;
    border-radius: 999px !important;
}

[data-testid="stProgressBar"] > div {
    background: #1E293B !important;
    border-radius: 999px !important;
    height: 10px !important;
}

/* ── Metric ── */
[data-testid="stMetric"] {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 16px !important;
    padding: 1.25rem !important;
}

/* ── Audio input ── */
[data-testid="stAudioInput"] {
    background: rgba(99, 102, 241, 0.06) !important;
    border: 2px dashed rgba(99, 102, 241, 0.35) !important;
    border-radius: 16px !important;
}

/* ── Code blocks ── */
code {
    background: #1E293B !important;
    color: #A5B4FC !important;
    border-radius: 6px !important;
    padding: 2px 6px !important;
}

/* ── Toast ── */
[data-testid="stToast"] {
    background: #1E293B !important;
    border: 1px solid #334155 !important;
    border-radius: 12px !important;
    color: #F1F5F9 !important;
}

/* ── Pulse animation ── */
@keyframes pulse-dot {
    0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.4); }
    50% { opacity: 0.85; box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
}

@keyframes fade-in {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

.dp-animate { animation: fade-in 0.4s ease forwards; }
</style>
""", unsafe_allow_html=True)


# ── Auto Refresh ───────────────────────────────────────────────────────────────
refresh_count = st_autorefresh(interval=60 * 1000, key="daypilot_auto_refresh")


# ── Auto Reminder Check ────────────────────────────────────────────────────────
if "last_auto_reminder_check" not in st.session_state:
    st.session_state.last_auto_reminder_check = None

current_minute_key = datetime.now().strftime("%Y-%m-%d %H:%M")

if st.session_state.last_auto_reminder_check != current_minute_key:
    auto_result = check_and_send_task_reminders()
    st.session_state.last_auto_reminder_check = current_minute_key
    if auto_result["sent"] > 0:
        st.toast(f"📧 DayPilot AI sent {auto_result['sent']} reminder email(s).")


# ── Auto Daily Summary ─────────────────────────────────────────────────────────
SUMMARY_SEND_TIME = time(8, 0)
now = datetime.now()
today_str = now.strftime("%Y-%m-%d")

last_daily_summary_sent_date = get_app_state("last_daily_summary_sent_date", default=None)

if now.time() >= SUMMARY_SEND_TIME and last_daily_summary_sent_date != today_str:
    success, message = send_daily_summary_email(today_str)
    if success:
        set_app_state("last_daily_summary_sent_date", today_str)
        last_daily_summary_sent_date = today_str
        st.toast("📧 Today's schedule summary email sent.")


# ── UI Helper Components ───────────────────────────────────────────────────────
def page_header(icon, title, subtitle):
    st.markdown(f"""
    <div class="dp-animate" style="
        background: linear-gradient(135deg, #1E293B 0%, #1A2234 100%);
        border: 1px solid #334155;
        border-left: 4px solid #6366F1;
        border-radius: 16px;
        padding: 1.5rem 2rem;
        margin-bottom: 1.75rem;
    ">
        <div style="font-size: 1.6rem; font-weight: 800; color: #F1F5F9; margin: 0;">
            {icon}&nbsp; {title}
        </div>
        <div style="color: #64748B; font-size: 0.88rem; margin-top: 0.3rem;">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


def metric_card(icon, label, value, accent):
    st.markdown(f"""
    <div style="
        background: linear-gradient(145deg, #1E293B, #1A2234);
        border: 1px solid #334155;
        border-top: 3px solid {accent};
        border-radius: 18px;
        padding: 1.4rem 1rem;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        min-height: 145px;
        display: flex; flex-direction: column;
        align-items: center; justify-content: center;
    ">
        <div style="font-size: 2rem; margin-bottom: 0.5rem; line-height: 1;">{icon}</div>
        <div style="color: #64748B; font-size: 0.7rem; font-weight: 700;
                    text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.4rem;">
            {label}
        </div>
        <div style="color: {accent}; font-size: 2.6rem; font-weight: 800; line-height: 1;">
            {value}
        </div>
    </div>
    """, unsafe_allow_html=True)


def info_row(label, value, value_color="#F1F5F9"):
    st.markdown(f"""
    <div style="
        display: flex; justify-content: space-between; align-items: center;
        padding: 0.65rem 0;
        border-bottom: 1px solid #1E293B;
    ">
        <span style="color: #64748B; font-size: 0.85rem;">{label}</span>
        <span style="color: {value_color}; font-size: 0.85rem; font-weight: 600;">{value}</span>
    </div>
    """, unsafe_allow_html=True)


def section_card(content_fn, padding="1.5rem"):
    st.markdown(f"""
    <div style="
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 18px;
        padding: {padding};
        margin-bottom: 1.25rem;
    ">
    """, unsafe_allow_html=True)
    content_fn()
    st.markdown("</div>", unsafe_allow_html=True)


def status_badge(status):
    if status == "Completed":
        return '<span style="background:rgba(16,185,129,0.15);color:#10B981;border:1px solid rgba(16,185,129,0.3);padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;">✅ Completed</span>'
    return '<span style="background:rgba(245,158,11,0.15);color:#F59E0B;border:1px solid rgba(245,158,11,0.3);padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;">⏳ Pending</span>'


def priority_badge(priority):
    colors = {
        "High":   ("rgba(239,68,68,0.15)",   "#EF4444", "rgba(239,68,68,0.3)"),
        "Medium": ("rgba(245,158,11,0.15)",  "#F59E0B", "rgba(245,158,11,0.3)"),
        "Low":    ("rgba(99,102,241,0.15)",  "#6366F1", "rgba(99,102,241,0.3)"),
    }
    bg, fg, border = colors.get(priority, colors["Low"])
    return f'<span style="background:{bg};color:{fg};border:1px solid {border};padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;">{priority}</span>'


# ── Data Helpers ───────────────────────────────────────────────────────────────
def tasks_to_dataframe(tasks):
    if not tasks:
        return pd.DataFrame(columns=[
            "ID", "Title", "Date", "Start Time", "End Time",
            "Category", "Priority", "Reminder Minutes", "Status",
        ])
    return pd.DataFrame(tasks, columns=[
        "ID", "Title", "Date", "Start Time", "End Time",
        "Category", "Priority", "Reminder Minutes", "Status",
    ])


def dataframe_to_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8")


def get_today_task_stats():
    today_tasks = get_tasks_by_date(date.today().strftime("%Y-%m-%d"))
    total = len(today_tasks)
    completed = len([t for t in today_tasks if t[8] == "Completed"])
    pending = len([t for t in today_tasks if t[8] != "Completed"])
    return today_tasks, total, completed, pending


def get_next_upcoming_task(today_tasks):
    current_time = datetime.now().time()
    upcoming = []
    for task in today_tasks:
        _, _, _, start_time, _, _, _, _, status = task
        if status == "Completed":
            continue
        if datetime.strptime(start_time, "%H:%M").time() >= current_time:
            upcoming.append(task)
    if not upcoming:
        return None
    upcoming.sort(key=lambda t: t[3])
    return upcoming[0]


# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.markdown("""
<div style="text-align:center; padding: 1.5rem 1rem 1.25rem; border-bottom: 1px solid #1E293B; margin-bottom: 0.5rem;">
    <div style="font-size: 3rem; line-height: 1; margin-bottom: 0.5rem;">🗓️</div>
    <div style="color: #F1F5F9; font-size: 1.15rem; font-weight: 800; letter-spacing: -0.02em;">DayPilot AI</div>
    <div style="color: #6366F1; font-size: 0.68rem; font-weight: 700; text-transform: uppercase;
                letter-spacing: 0.12em; margin-top: 0.2rem;">Smart Personal Scheduler</div>
</div>
""", unsafe_allow_html=True)

page = st.sidebar.radio(
    "nav",
    [
        "🏠  Dashboard",
        "➕  Add Task",
        "📅  Today's Schedule",
        "📋  All Tasks",
        "🤖  Chatbot",
        "📧  Email Alerts",
        "📤  Export",
    ],
    label_visibility="collapsed",
)

st.sidebar.markdown(f"""
<div style="
    margin-top: 2rem;
    padding: 0.85rem 1rem;
    background: rgba(16,185,129,0.07);
    border: 1px solid rgba(16,185,129,0.18);
    border-radius: 12px;
">
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:0.3rem;">
        <div style="width:8px;height:8px;background:#10B981;border-radius:50%;
                    animation: pulse-dot 2s infinite; flex-shrink:0;"></div>
        <span style="color:#10B981; font-size:0.8rem; font-weight:700;">System Online</span>
    </div>
    <div style="color:#475569; font-size:0.72rem; padding-left:16px;">Auto-refresh every 60s</div>
    <div style="color:#475569; font-size:0.72rem; padding-left:16px;">Last check: {st.session_state.last_auto_reminder_check or '—'}</div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if "Dashboard" in page:

    today_tasks, total, completed, pending = get_today_task_stats()
    completion_rate = round((completed / total) * 100) if total > 0 else 0
    next_task = get_next_upcoming_task(today_tasks)

    # App title row
    col_title, col_date = st.columns([3, 1])
    with col_title:
        st.markdown("""
        <h1 style="color:#F1F5F9; font-size:2.2rem; font-weight:800; margin:0; line-height:1.1;">
            🗓️ DayPilot AI
        </h1>
        <p style="color:#64748B; margin:0.3rem 0 1.5rem 0; font-size:0.9rem;">
            Personal Schedule Assistant with AI & Voice Commands
        </p>
        """, unsafe_allow_html=True)
    with col_date:
        st.markdown(f"""
        <div style="text-align:right; padding-top:0.5rem;">
            <div style="color:#6366F1; font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.08em;">Today</div>
            <div style="color:#F1F5F9; font-size:1rem; font-weight:700;">{date.today().strftime("%d %b %Y")}</div>
            <div style="color:#64748B; font-size:0.8rem;">{date.today().strftime("%A")}</div>
        </div>
        """, unsafe_allow_html=True)

    # Metric cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("📋", "Today's Tasks", total, "#6366F1")
    with c2:
        metric_card("⏳", "Pending", pending, "#F59E0B")
    with c3:
        metric_card("✅", "Completed", completed, "#10B981")
    with c4:
        metric_card("🎯", "Completion", f"{completion_rate}%", "#8B5CF6")

    st.markdown("<div style='margin-top:0.5rem;'></div>", unsafe_allow_html=True)

    # Progress bar
    st.markdown(f"""
    <div style="background:#1E293B; border:1px solid #334155; border-radius:14px; padding:1rem 1.5rem; margin-bottom:1.25rem;">
        <div style="display:flex; justify-content:space-between; margin-bottom:0.6rem;">
            <span style="color:#94A3B8; font-size:0.8rem; font-weight:600;">Day Progress</span>
            <span style="color:#6366F1; font-size:0.8rem; font-weight:700;">{completion_rate}% complete</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.progress(completion_rate / 100)

    st.markdown("<div style='margin-top:0.25rem;'></div>", unsafe_allow_html=True)

    left_col, right_col = st.columns(2)

    # Next upcoming task
    with left_col:
        st.markdown("""
        <div style="color:#94A3B8; font-size:0.75rem; font-weight:700; text-transform:uppercase;
                    letter-spacing:0.1em; margin-bottom:0.75rem;">⚡ Next Upcoming Task</div>
        """, unsafe_allow_html=True)

        if next_task:
            tid, ttitle, tdate, tstart, tend, tcat, tpri, trem, tstatus = next_task
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, rgba(99,102,241,0.12) 0%, rgba(139,92,246,0.12) 100%);
                border: 1px solid rgba(99,102,241,0.3);
                border-radius: 16px;
                padding: 1.5rem;
            ">
                <div style="color:#6366F1; font-size:1.6rem; font-weight:800; margin-bottom:0.15rem;">
                    {tstart} <span style="color:#4B5563; font-size:1rem; font-weight:500;">→ {tend}</span>
                </div>
                <div style="color:#F1F5F9; font-size:1.1rem; font-weight:700; margin-bottom:0.75rem;">{ttitle}</div>
                <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
                    <span style="background:#1E293B; color:#94A3B8; padding:4px 10px; border-radius:8px;
                                 font-size:0.75rem; font-weight:500;">📁 {tcat}</span>
                    <span style="background:#1E293B; color:#94A3B8; padding:4px 10px; border-radius:8px;
                                 font-size:0.75rem; font-weight:500;">⏰ Remind {trem}m before</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="
                background: #1E293B; border: 1px solid #334155; border-radius: 16px;
                padding: 2rem; text-align: center; color: #475569; font-size: 0.9rem;
            ">
                🎉 No upcoming pending tasks for today.
            </div>
            """, unsafe_allow_html=True)

    # Automation status
    with right_col:
        st.markdown("""
        <div style="color:#94A3B8; font-size:0.75rem; font-weight:700; text-transform:uppercase;
                    letter-spacing:0.1em; margin-bottom:0.75rem;">🤖 Automation Status</div>
        """, unsafe_allow_html=True)

        latest_summary_date = get_app_state("last_daily_summary_sent_date", default="Not sent yet")

        st.markdown(f"""
        <div style="background:#1E293B; border:1px solid #334155; border-radius:16px; padding:1.25rem;">
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
                <span style="color:#64748B;font-size:0.83rem;">Auto Reminders</span>
                <span style="color:#10B981;font-size:0.83rem;font-weight:600;">● Enabled</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
                <span style="color:#64748B;font-size:0.83rem;">Check Frequency</span>
                <span style="color:#F1F5F9;font-size:0.83rem;font-weight:600;">Every 60 seconds</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
                <span style="color:#64748B;font-size:0.83rem;">Daily Summary</span>
                <span style="color:#10B981;font-size:0.83rem;font-weight:600;">● Enabled</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
                <span style="color:#64748B;font-size:0.83rem;">Summary Time</span>
                <span style="color:#F1F5F9;font-size:0.83rem;font-weight:600;">08:00 AM</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
                <span style="color:#64748B;font-size:0.83rem;">Last Summary Sent</span>
                <span style="color:#F1F5F9;font-size:0.83rem;font-weight:600;">{latest_summary_date}</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:0.6rem 0;">
                <span style="color:#64748B;font-size:0.83rem;">Last Reminder Check</span>
                <span style="color:#F1F5F9;font-size:0.83rem;font-weight:600;">{st.session_state.last_auto_reminder_check or '—'}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='margin-top:1.25rem;'></div>", unsafe_allow_html=True)

    # Today's schedule preview
    st.markdown("""
    <div style="color:#94A3B8; font-size:0.75rem; font-weight:700; text-transform:uppercase;
                letter-spacing:0.1em; margin-bottom:0.75rem;">📅 Today's Schedule</div>
    """, unsafe_allow_html=True)

    today_df = tasks_to_dataframe(today_tasks)
    if today_df.empty:
        st.markdown("""
        <div style="background:#1E293B; border:1px solid #334155; border-radius:14px;
                    padding:2rem; text-align:center; color:#475569;">
            No tasks scheduled for today. Add one using ➕ Add Task.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.dataframe(today_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="⬇️  Download Today's Schedule (CSV)",
            data=dataframe_to_csv_bytes(today_df),
            file_name=f"daypilot_today_{today_str}.csv",
            mime="text/csv",
        )

    st.markdown("<div style='margin-top:1rem;'></div>", unsafe_allow_html=True)

    # Quick actions
    st.markdown("""
    <div style="color:#94A3B8; font-size:0.75rem; font-weight:700; text-transform:uppercase;
                letter-spacing:0.1em; margin-bottom:0.75rem;">⚡ Quick Actions</div>
    """, unsafe_allow_html=True)

    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button("📧  Send Today's Summary", use_container_width=True):
            success, message = send_daily_summary_email(today_str)
            st.success("Summary email sent!") if success else st.error(message)
    with qa2:
        if st.button("🔔  Check Reminders Now", use_container_width=True):
            result = check_and_send_task_reminders()
            st.info(f"Checked {result['checked']} tasks · Sent {result['sent']} email(s)")
    with qa3:
        if st.button("🔄  Refresh Dashboard", use_container_width=True):
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ADD TASK
# ══════════════════════════════════════════════════════════════════════════════
elif "Add Task" in page:

    page_header("➕", "Add New Task", "Fill in the details below to schedule a new task.")

    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("📝  Task Title", placeholder="e.g. Apply for jobs at LinkedIn")

        col_date, col_cat = st.columns(2)
        with col_date:
            task_date = st.date_input("📆  Date", value=date.today())
        with col_cat:
            category = st.selectbox("📁  Category", [
                "General", "Study", "Work", "Job Hunt", "Health", "Personal", "Travel"
            ])

        col_start, col_end = st.columns(2)
        with col_start:
            start_time = st.time_input("🕐  Start Time")
        with col_end:
            end_time = st.time_input("🕑  End Time")

        col_pri, col_rem = st.columns(2)
        with col_pri:
            priority = st.selectbox("🚦  Priority", ["Low", "Medium", "High"])
        with col_rem:
            reminder_minutes = st.selectbox("⏰  Remind Me Before", [0, 10, 15, 30, 60], index=3)

        submitted = st.form_submit_button("➕  Add Task", use_container_width=True)

    if submitted:
        task_date_str  = task_date.strftime("%Y-%m-%d")
        start_time_str = start_time.strftime("%H:%M")
        end_time_str   = end_time.strftime("%H:%M")

        if not title.strip():
            st.error("⚠️  Please enter a task title.")
        elif not is_valid_time_range(start_time_str, end_time_str):
            st.error("⚠️  End time must be after start time.")
        else:
            clashes = check_time_clash(task_date_str, start_time_str, end_time_str)
            if clashes:
                st.error("🚫  This task clashes with existing task(s):")
                for clash in clashes:
                    st.warning(f"**{clash['title']}** — {clash['start_time']} to {clash['end_time']}")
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
                st.success(f"✅  **{title.strip()}** added successfully for {task_date_str} at {start_time_str}!")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: TODAY'S SCHEDULE
# ══════════════════════════════════════════════════════════════════════════════
elif "Today" in page:

    page_header("📅", "Today's Schedule", f"All tasks scheduled for {date.today().strftime('%A, %d %B %Y')}.")

    tasks = get_tasks_by_date(date.today().strftime("%Y-%m-%d"))
    df = tasks_to_dataframe(tasks)

    if df.empty:
        st.markdown("""
        <div style="background:#1E293B;border:1px solid #334155;border-radius:14px;
                    padding:3rem;text-align:center;color:#475569;">
            📭  No tasks scheduled for today.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            label="⬇️  Download Today's Schedule (CSV)",
            data=dataframe_to_csv_bytes(df),
            file_name=f"daypilot_today_{today_str}.csv",
            mime="text/csv",
        )

        st.markdown("<div style='margin-top:1.25rem;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:0.75rem;">✅ Mark Task Completed</div>
        """, unsafe_allow_html=True)

        mc1, mc2 = st.columns([2, 1])
        with mc1:
            task_id = st.number_input("Enter Task ID", min_value=1, step=1, label_visibility="collapsed")
        with mc2:
            if st.button("✅  Mark Completed", use_container_width=True):
                mark_task_completed(task_id)
                st.success(f"Task #{int(task_id)} marked as completed!")
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ALL TASKS
# ══════════════════════════════════════════════════════════════════════════════
elif "All Tasks" in page:

    page_header("📋", "All Tasks", "Complete view of every task in your schedule.")

    tasks = get_all_tasks()
    df = tasks_to_dataframe(tasks)

    if df.empty:
        st.markdown("""
        <div style="background:#1E293B;border:1px solid #334155;border-radius:14px;
                    padding:3rem;text-align:center;color:#475569;">
            📭  No tasks found. Start by adding one.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            label="⬇️  Download All Tasks (CSV)",
            data=dataframe_to_csv_bytes(df),
            file_name="daypilot_all_tasks.csv",
            mime="text/csv",
        )

        st.markdown("<div style='margin-top:1.25rem;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:0.75rem;">🗑️ Delete a Task</div>
        """, unsafe_allow_html=True)

        dc1, dc2 = st.columns([2, 1])
        with dc1:
            del_id = st.number_input("Enter Task ID to delete", min_value=1, step=1, label_visibility="collapsed")
        with dc2:
            if st.button("🗑️  Delete Task", use_container_width=True):
                delete_task(del_id)
                st.success(f"Task #{int(del_id)} deleted.")
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CHATBOT
# ══════════════════════════════════════════════════════════════════════════════
elif "Chatbot" in page:

    page_header("🤖", "DayPilot AI Chatbot", "Type a message or use voice commands to manage your schedule.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Example commands
    st.markdown("""
    <div style="background:#1E293B;border:1px solid #334155;border-radius:14px;padding:1rem 1.25rem;margin-bottom:1.25rem;">
        <div style="color:#64748B;font-size:0.75rem;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.6rem;">
            💡 Try these commands
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:0.5rem;">
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">What is my plan today?</code>
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">Show pending tasks</code>
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">Add gym tomorrow from 7pm to 8pm</code>
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">Move task 10 tomorrow from 7pm to 8pm</code>
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">Find gym</code>
            <code style="background:#0F172A;color:#A5B4FC;padding:4px 10px;border-radius:8px;font-size:0.8rem;">Delete task 5</code>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Chat history
    for chat in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(chat["user"])
        with st.chat_message("assistant"):
            st.markdown(chat["assistant"])

    # ── Voice Section ──────────────────────────────────────────────────────────
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, rgba(99,102,241,0.08) 0%, rgba(139,92,246,0.08) 100%);
        border: 2px dashed rgba(99,102,241,0.35);
        border-radius: 18px;
        padding: 1.5rem;
        margin-bottom: 1rem;
    ">
        <div style="color:#6366F1;font-size:0.78rem;font-weight:700;text-transform:uppercase;
                    letter-spacing:0.1em;margin-bottom:0.4rem;">🎤 Voice Command</div>
        <div style="color:#64748B;font-size:0.85rem;">
            Press the mic button, speak your command, and DayPilot AI will understand and respond.
        </div>
    </div>
    """, unsafe_allow_html=True)

    audio_data = st.audio_input("Click to record your voice command", label_visibility="collapsed")

    if audio_data is not None:
        with st.spinner("🎙️  Transcribing your voice..."):
            transcribed_text, error = transcribe_audio(audio_data.read())

        if error:
            st.error(f"🎤 Voice error: {error}")
        else:
            st.success(f"🎤 Heard: **{transcribed_text}**")
            voice_response = handle_chat_message(transcribed_text)

            st.session_state.chat_history.append({
                "user": f"🎤 {transcribed_text}",
                "assistant": voice_response,
            })

            with st.chat_message("user"):
                st.write(f"🎤 {transcribed_text}")
            with st.chat_message("assistant"):
                st.markdown(voice_response)

    st.markdown("<div style='margin-top:0.75rem;'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="color:#64748B;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.5rem;">⌨️ Text Command</div>
    """, unsafe_allow_html=True)

    user_message = st.chat_input("Type your message here…")

    if user_message:
        response = handle_chat_message(user_message)
        st.session_state.chat_history.append({"user": user_message, "assistant": response})
        with st.chat_message("user"):
            st.write(user_message)
        with st.chat_message("assistant"):
            st.markdown(response)

    if st.session_state.chat_history:
        if st.button("🗑️  Clear Chat History"):
            st.session_state.chat_history = []
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: EMAIL ALERTS
# ══════════════════════════════════════════════════════════════════════════════
elif "Email" in page:

    page_header("📧", "Email Alerts", "Manage task reminders and daily schedule summary emails.")

    st.markdown("""
    <div style="background:rgba(99,102,241,0.08);border:1px solid rgba(99,102,241,0.2);
                border-radius:12px;padding:0.85rem 1.25rem;margin-bottom:1.5rem;">
        <span style="color:#818CF8;font-size:0.85rem;">
            ℹ️  Automatic reminder checking is active while this app is running.
            The app refreshes every 60 seconds and sends emails when a reminder time is reached.
        </span>
    </div>
    """, unsafe_allow_html=True)

    # Section 1: Test email
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">1 · Test Email Setup</div>
    """, unsafe_allow_html=True)
    st.markdown("""<div style="background:#1E293B;border:1px solid #334155;border-radius:14px;padding:1.25rem;margin-bottom:1.25rem;">""", unsafe_allow_html=True)
    st.write("Send a test email to confirm your Gmail setup is working correctly.")
    if st.button("📤  Send Test Email"):
        success, message = send_test_email()
        st.success(message) if success else st.error(message)
    st.markdown("</div>", unsafe_allow_html=True)

    # Section 2: Manual reminder check
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">2 · Manual Reminder Check</div>
    """, unsafe_allow_html=True)
    st.markdown("""<div style="background:#1E293B;border:1px solid #334155;border-radius:14px;padding:1.25rem;margin-bottom:1.25rem;">""", unsafe_allow_html=True)
    st.write("Manually check today's pending tasks and send any overdue reminder emails now.")
    if st.button("🔔  Check Reminder Emails Now"):
        result = check_and_send_task_reminders()
        st.info(f"Checked **{result['checked']}** tasks · Sent **{result['sent']}** reminder email(s)")
        for msg in result["messages"]:
            if msg.startswith("Reminder sent"):
                st.success(msg)
            elif msg.startswith("Failed"):
                st.error(msg)
            else:
                st.info(msg)
    st.markdown("</div>", unsafe_allow_html=True)

    # Section 3: Daily summary
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">3 · Daily Schedule Summary</div>
    """, unsafe_allow_html=True)
    st.markdown("""<div style="background:#1E293B;border:1px solid #334155;border-radius:14px;padding:1.25rem;margin-bottom:1.25rem;">""", unsafe_allow_html=True)
    st.write("Send a full summary of today's schedule to your configured email address.")
    if st.button("📅  Send Today's Schedule Summary"):
        success, message = send_daily_summary_email(today_str)
        st.success("Today's schedule summary sent!") if success else st.error(message)
    st.markdown("</div>", unsafe_allow_html=True)

    # Section 4: Status
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">4 · Automation Status</div>
    """, unsafe_allow_html=True)
    latest_summary_date = get_app_state("last_daily_summary_sent_date", default="Not sent yet")
    st.markdown(f"""
    <div style="background:#1E293B;border:1px solid #334155;border-radius:14px;padding:1.25rem;">
        <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
            <span style="color:#64748B;font-size:0.85rem;">Auto daily summary</span>
            <span style="color:#10B981;font-size:0.85rem;font-weight:600;">● Enabled · 08:00 AM</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
            <span style="color:#64748B;font-size:0.85rem;">Last summary sent</span>
            <span style="color:#F1F5F9;font-size:0.85rem;font-weight:600;">{latest_summary_date}</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding:0.6rem 0;border-bottom:1px solid #0F172A;">
            <span style="color:#64748B;font-size:0.85rem;">Last reminder check</span>
            <span style="color:#F1F5F9;font-size:0.85rem;font-weight:600;">{st.session_state.last_auto_reminder_check or '—'}</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding:0.6rem 0;">
            <span style="color:#64748B;font-size:0.85rem;">Auto-refresh count</span>
            <span style="color:#F1F5F9;font-size:0.85rem;font-weight:600;">{refresh_count} times</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: EXPORT
# ══════════════════════════════════════════════════════════════════════════════
elif "Export" in page:

    page_header("📤", "Export Schedule", "Download your tasks as CSV files for Excel, Google Sheets, or analysis.")

    today_tasks = get_tasks_by_date(date.today().strftime("%Y-%m-%d"))
    today_df    = tasks_to_dataframe(today_tasks)
    all_tasks   = get_all_tasks()
    all_df      = tasks_to_dataframe(all_tasks)

    # Today export
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">📅 Today's Schedule</div>
    """, unsafe_allow_html=True)

    if today_df.empty:
        st.markdown("""<div style="background:#1E293B;border:1px solid #334155;border-radius:14px;
                    padding:2rem;text-align:center;color:#475569;">No tasks today.</div>""", unsafe_allow_html=True)
    else:
        st.dataframe(today_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="⬇️  Download Today's Schedule (CSV)",
            data=dataframe_to_csv_bytes(today_df),
            file_name=f"daypilot_today_{today_str}.csv",
            mime="text/csv",
        )

    st.markdown("<div style='margin-top:1.25rem;'></div>", unsafe_allow_html=True)

    # All tasks export
    st.markdown("""
    <div style="color:#94A3B8;font-size:0.75rem;font-weight:700;text-transform:uppercase;
                letter-spacing:0.1em;margin-bottom:0.75rem;">📋 All Tasks</div>
    """, unsafe_allow_html=True)

    if all_df.empty:
        st.markdown("""<div style="background:#1E293B;border:1px solid #334155;border-radius:14px;
                    padding:2rem;text-align:center;color:#475569;">No tasks found.</div>""", unsafe_allow_html=True)
    else:
        st.dataframe(all_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="⬇️  Download All Tasks (CSV)",
            data=dataframe_to_csv_bytes(all_df),
            file_name="daypilot_all_tasks.csv",
            mime="text/csv",
        )
