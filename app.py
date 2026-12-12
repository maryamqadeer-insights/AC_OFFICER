import re
import datetime as dt
from zoneinfo import ZoneInfo

import streamlit as st
from supabase import create_client

from doc_builder import build_sections, make_pdf, make_docx

st.set_page_config(page_title="CSS AI Study Platform", page_icon="📰", layout="wide")


@st.cache_resource
def db():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


today = dt.datetime.now(ZoneInfo("Asia/Karachi")).date()
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

st.title("📰 CSS Daily Newspaper & AI Study Platform")

if "student" not in st.session_state:
    st.session_state.student = None


def get_student(email):
    r = db().table("students").select("*").eq("email", email).execute().data
    return r[0] if r else None


# ---------- Login / Register ----------
if st.session_state.student is None:
    tab_reg, tab_login = st.tabs(["Register", "Login"])

    with tab_reg:
        with st.form("reg"):
            name = st.text_input("Name")
            email = st.text_input("Gmail")
            plan = st.selectbox("Plan", [7, 15, 30],
                                format_func=lambda d: "7 days (Free Trial)" if d == 7 else f"{d} days")
            go = st.form_submit_button("Register")
        if go:
            email = email.strip().lower()
            if not name.strip() or not EMAIL_RE.match(email):
                st.error("Sahi name aur email likhein.")
            else:
                row = {"name": name.strip(), "email": email, "plan_days": plan,
                       "start_date": today.isoformat(),
                       "end_date": (today + dt.timedelta(days=plan - 1)).isoformat(),
                       "is_active": True, "last_sent_date": None}
                try:
                    db().table("students").upsert(row, on_conflict="email").execute()
                    st.session_state.student = get_student(email)
                except Exception as ex:
                    st.error("Database error (send me this message):")
                    st.code(str(getattr(ex, "args", ex)))
                    st.stop()
                st.rerun()

    with tab_login:
        with st.form("login"):
            le = st.text_input("Registered Gmail")
            lg = st.form_submit_button("Login")
        if lg:
            s = get_student(le.strip().lower())
            if s:
                st.session_state.student = s
                st.rerun()
            else:
                st.error("Ye email registered nahi hai.")
    st.stop()

# ---------- Logged in ----------
s = st.session_state.student
end = dt.date.fromisoformat(str(s["end_date"]))
active = s.get("is_active", True) and end >= today

top1, top2 = st.columns([4, 1])
top1.write(f"Welcome, **{s['name']}** | Plan end date: **{end}**")
if top2.button("Logout"):
    st.session_state.student = None
    st.rerun()

if not active:
    st.warning("Aapka plan khatam ho chuka hai. Dobara Register karke naya plan lein.")
    if st.button("Naya plan lein"):
        st.session_state.student = None
        st.rerun()
    st.stop()

dates = [r["edition_date"] for r in
         db().table("daily_editions").select("edition_date").order("edition_date", desc=True)
         .limit(60).execute().data]
if not dates:
    st.info("Abhi koi edition tayyar nahi. Pehli edition agent ke chalne ke baad aa jayegi.")
    st.stop()

chosen = st.selectbox("Edition date (Archive)", dates)
ed = db().table("daily_editions").select("*").eq("edition_date", chosen).execute().data[0]

tabs = st.tabs(["News", "Current Affairs", "Précis", "Vocabulary", "Notes", "Quiz", "Download"])
sections = build_sections(ed)
for i in range(5):
    with tabs[i]:
        heading, items = sections[i]
        st.subheader(heading)
        if not items:
            st.write("Is section mein kuch nahi.")
        for it in items:
            st.markdown(f"- {it}")

with tabs[5]:
    q = db().table("daily_quizzes").select("questions_json").eq("edition_date", chosen).execute().data
    if not q:
        st.info("Is date ka quiz maujood nahi.")
    else:
        questions = q[0]["questions_json"]
        with st.form(f"quiz_{chosen}"):
            answers = []
            for i, item in enumerate(questions):
                opts = item.get("options", [])
                answers.append(st.radio(f"{i + 1}. {item.get('question', '')}", opts,
                                        index=None, key=f"q_{chosen}_{i}"))
            sub = st.form_submit_button("Submit Quiz")
        if sub:
            score = 0
            for i, item in enumerate(questions):
                opts = item.get("options", [])
                try:
                    correct = opts[int(item.get("answer_index", 0))]
                except Exception:
                    correct = ""
                ok = answers[i] == correct
                score += 1 if ok else 0
                st.write(("✅ " if ok else "❌ ") + f"Q{i + 1}: sahi jawab = **{correct}** — {item.get('explanation', '')}")
            st.success(f"Score: {score} / {len(questions)}")
            db().table("quiz_attempts").insert({
                "student_email": s["email"], "edition_date": chosen,
                "score": score, "total_questions": len(questions)}).execute()

with tabs[6]:
    st.download_button("⬇️ PDF download", make_pdf(ed), f"CSS_Notes_{chosen}.pdf", "application/pdf")
    st.download_button("⬇️ Word download", make_docx(ed), f"CSS_Notes_{chosen}.docx",
                       "application/vnd.openxmlformats-officedocument.wordprocessingml.document")

