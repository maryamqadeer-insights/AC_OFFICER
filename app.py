import re
import html
import base64
import hmac
import hashlib
import secrets as pysecrets
import datetime as dt
from zoneinfo import ZoneInfo

import streamlit as st
from supabase import create_client
from groq import Groq

from doc_builder import make_pdf, make_docx

# ================= EDIT THESE (or set them in Streamlit Secrets) =================
JAZZCASH_NUMBER = "+923017438250"       # your JazzCash number
ACCOUNT_TITLE = "Maryam Qadeer"        # account holder name
PLANS = {15: 1500, 30: 3000}           # paid plans: days -> price in PKR
TRIAL_DAYS = 30                        # free trial for every new student
# ==================================================================================

APP_NAME = "AC OFFICER"
ACRONYM = [("A", "AI Powered"), ("C", "CSS"), ("O", "Opportunity"), ("F", "Focus"), ("F", "Future"),
           ("I", "Intelligence"), ("C", "Confidence"), ("E", "Excellence"), ("R", "Result")]
MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
SYSTEM = ("You are AC OFFICER, a friendly study assistant for CSS (Central Superior Services) Pakistan "
          "candidates. Help with current affairs, essay and precis writing, vocabulary, grammar, Pakistan affairs, "
          "and exam strategy. Be accurate and concise. If unsure, say so.")

st.set_page_config(page_title=APP_NAME, page_icon="🎓", layout="centered")

st.markdown("""
<style>
.block-container{padding-top:1rem;max-width:960px}
@keyframes grad{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,59,92,.7)}70%{box-shadow:0 0 0 9px rgba(255,59,92,0)}100%{box-shadow:0 0 0 0 rgba(255,59,92,0)}}
@keyframes ticker{0%{transform:translateX(100%)}100%{transform:translateX(-100%)}}
.hero{background:linear-gradient(120deg,#6a11cb,#2575fc,#00c9a7,#ff7a18);background-size:300% 300%;animation:grad 10s ease infinite;border-radius:18px;padding:20px 12px;text-align:center;margin-bottom:12px;box-shadow:0 8px 24px rgba(37,117,252,.3)}
.hero h1{margin:0;font-size:2.2rem;letter-spacing:3px;color:#fff !important}
.hero .sub{color:#fff;opacity:.95;margin:4px 0 10px;font-weight:600}
.logo{display:inline-block;font-size:2.4rem;animation:floaty 3s ease-in-out infinite}
.acr{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}
.acr span{background:rgba(255,255,255,.2);color:#fff;border-radius:9px;padding:4px 9px;font-size:.78rem;animation:fadeUp .6s both}
.acr span:nth-child(2){animation-delay:.1s}.acr span:nth-child(3){animation-delay:.2s}.acr span:nth-child(4){animation-delay:.3s}.acr span:nth-child(5){animation-delay:.4s}.acr span:nth-child(6){animation-delay:.5s}.acr span:nth-child(7){animation-delay:.6s}.acr span:nth-child(8){animation-delay:.7s}.acr span:nth-child(9){animation-delay:.8s}
.acr b{color:#ffe14d}
.ticker{overflow:hidden;background:#1b1f3b;border-radius:10px;padding:8px 10px;margin-bottom:12px;color:#fff;display:flex;align-items:center;gap:10px}
.ticker .live{background:#ff3b5c;border-radius:6px;padding:2px 8px;font-size:.75rem;font-weight:700;animation:pulse 1.6s infinite;flex-shrink:0}
.ticker .win{overflow:hidden;white-space:nowrap;flex:1}
.ticker .run{display:inline-block;animation:ticker 50s linear infinite}
.card{background:#fff;border:1px solid #e8ecf5;border-left:6px solid #2575fc;border-radius:14px;padding:12px 14px;margin-bottom:12px;color:#1b1f3b;box-shadow:0 3px 12px rgba(27,31,59,.08);animation:fadeUp .5s both;transition:transform .2s}
.card:hover{transform:translateY(-3px)}
.card h4{margin:0 0 6px;color:#1b1f3b;font-size:1.02rem}
.c1{border-left-color:#2575fc}.c2{border-left-color:#ff3b82}.c3{border-left-color:#00b894}.c4{border-left-color:#ff7a18}.c5{border-left-color:#6a11cb}
.tag{display:inline-block;background:#fff1c9;color:#7a5200;border-radius:8px;padding:2px 9px;font-size:.8rem;margin-top:8px}
.vwrap{overflow-x:auto;border-radius:12px;box-shadow:0 3px 12px rgba(27,31,59,.1)}
.vt{border-collapse:collapse;width:100%;min-width:620px;color:#1b1f3b;background:#fff}
.vt th{background:linear-gradient(90deg,#6a11cb,#2575fc);color:#fff;padding:9px;text-align:left;font-size:.85rem}
.vt td{padding:8px 9px;border-bottom:1px solid #eef1f8;vertical-align:top;font-size:.88rem}
.vt tr:nth-child(even) td{background:#f5f8ff}
.pay{background:linear-gradient(135deg,#00b894,#00cec9);color:#fff;border-radius:14px;padding:14px;margin:8px 0;animation:fadeUp .5s both}
.pay b{color:#fff}
.footer{text-align:center;color:#6b7280;margin-top:28px;padding:12px;border-top:1px solid #e5e7eb;font-size:.9rem}
.stTabs [data-baseweb="tab-list"]{gap:4px;overflow-x:auto}
.stTabs [data-baseweb="tab"]{background:#eef2ff;border-radius:10px 10px 0 0;padding:6px 12px;color:#1b1f3b}
.stTabs [data-baseweb="tab"] p{color:inherit !important}
.stTabs [aria-selected="true"]{background:linear-gradient(90deg,#6a11cb,#2575fc) !important;color:#fff !important}
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button{background:linear-gradient(90deg,#ff3b82,#ff7a18);color:#fff;border:0;border-radius:10px;font-weight:600}
.stButton>button:hover,.stFormSubmitButton>button:hover,.stDownloadButton>button:hover{filter:brightness(1.1);color:#fff}
</style>
""", unsafe_allow_html=True)


def sec(name, default=""):
    try:
        return st.secrets[name]
    except Exception:
        return default


JC_NUMBER = str(sec("JAZZCASH_NUMBER", JAZZCASH_NUMBER))
JC_TITLE = str(sec("ACCOUNT_TITLE", ACCOUNT_TITLE))
ADMIN_EMAIL = str(sec("ADMIN_EMAIL", "")).strip().lower()


def e(x):
    return html.escape(str(x if x is not None else "")).replace("$", "&#36;")


def hero():
    chips = "".join(f"<span><b>{a}</b> {n}</span>" for a, n in ACRONYM)
    st.markdown(f'<div class="hero"><div class="logo">🎓</div><h1>{APP_NAME}</h1>'
                f'<div class="sub">AI-powered daily Dawn notes for CSS Pakistan</div>'
                f'<div class="acr">{chips}</div></div>', unsafe_allow_html=True)


def footer():
    st.markdown(f'<div class="footer">Made with ❤️ by <b>Maryam Qadeer</b> • {APP_NAME}</div>',
                unsafe_allow_html=True)


def stop_page():
    footer()
    st.stop()


def card(title, body, tag=None, cls="c1", delay=0.0):
    t = f'<div class="tag">{e(tag)}</div>' if tag else ""
    h = f"<h4>{e(title)}</h4>" if title else ""
    b = e(body).replace("\n", "<br>")
    st.markdown(f'<div class="card {cls}" style="animation-delay:{delay}s">{h}<div>{b}</div>{t}</div>',
                unsafe_allow_html=True)


def items(x):
    return x if isinstance(x, list) else []


def joined(x):
    return ", ".join(map(str, x)) if isinstance(x, list) else str(x or "")


def vocab_table(vocab):
    rows = ""
    for v in vocab:
        if isinstance(v, dict):
            rows += (f"<tr><td><b>{e(v.get('word'))}</b></td><td>{e(v.get('meaning'))}</td>"
                     f"<td>{e(joined(v.get('synonyms')))}</td><td>{e(joined(v.get('antonyms')))}</td>"
                     f"<td><i>{e(v.get('example'))}</i></td></tr>")
    st.markdown('<div class="vwrap"><table class="vt"><thead><tr><th>Word</th><th>Meaning</th>'
                '<th>Synonyms</th><th>Antonyms</th><th>Example</th></tr></thead><tbody>'
                + rows + '</tbody></table></div>', unsafe_allow_html=True)


def ticker(ed):
    heads = [n.get("headline", "") for n in items(ed.get("news_summaries")) if isinstance(n, dict)]
    if heads:
        text = "  ◆  ".join(e(h) for h in heads if h)
        st.markdown(f'<div class="ticker"><span class="live">● LIVE</span><div class="win">'
                    f'<span class="run">{text}</span></div></div>', unsafe_allow_html=True)


# ---------------- database / auth helpers ----------------
@st.cache_resource
def db():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


today = dt.datetime.now(ZoneInfo("Asia/Karachi")).date()
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_student(email):
    r = db().table("students").select("*").eq("email", email).execute().data
    return r[0] if r else None


def hash_pw(pw, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), 120000).hex()


def show_db_error(ex):
    st.error("Database error (please send this message to the developer):")
    st.code(str(getattr(ex, "args", ex)))


for k, v in (("email", None), ("chat", [])):
    if k not in st.session_state:
        st.session_state[k] = v

hero()

# ---------------- Register / Login ----------------
if not st.session_state.email:
    st.markdown(f"🎁 **Every new student gets a {TRIAL_DAYS}-day FREE trial.** Register once, then login anytime "
                "with your email and password.")
    tab_reg, tab_login = st.tabs(["📝 Register", "🔑 Login"])

    with tab_reg:
        with st.form("reg"):
            name = st.text_input("Full name")
            email = st.text_input("Gmail")
            pw = st.text_input("Password (min 6 characters)", type="password")
            pw2 = st.text_input("Confirm password", type="password")
            go = st.form_submit_button("Register & start free trial", width="stretch")
        if go:
            email = email.strip().lower()
            if not name.strip() or not EMAIL_RE.match(email):
                st.error("Please enter a valid name and email.")
            elif len(pw) < 6 or pw != pw2:
                st.error("Password must be at least 6 characters and both passwords must match.")
            else:
                try:
                    existing = get_student(email)
                    salt = pysecrets.token_hex(16)
                    if existing and existing.get("password_hash"):
                        st.error("This email is already registered. Please use the Login tab.")
                        stop_page()
                    if existing:
                        db().table("students").update({"name": name.strip(), "password_salt": salt,
                                                       "password_hash": hash_pw(pw, salt)}).eq("id", existing["id"]).execute()
                    else:
                        db().table("students").insert({
                            "name": name.strip(), "email": email, "plan_days": TRIAL_DAYS,
                            "start_date": today.isoformat(),
                            "end_date": (today + dt.timedelta(days=TRIAL_DAYS - 1)).isoformat(),
                            "is_active": True, "plan_type": "trial",
                            "password_salt": salt, "password_hash": hash_pw(pw, salt)}).execute()
                    st.session_state.email = email
                except Exception as ex:
                    show_db_error(ex)
                    stop_page()
                st.rerun()

    with tab_login:
        with st.form("login"):
            le = st.text_input("Gmail")
            lp = st.text_input("Password", type="password")
            lg = st.form_submit_button("Login", width="stretch")
        if lg:
            try:
                s0 = get_student(le.strip().lower())
            except Exception as ex:
                show_db_error(ex)
                stop_page()
            if not s0 or not s0.get("password_hash"):
                st.error("Account not found (or no password set). Please register first.")
            elif hmac.compare_digest(hash_pw(lp, s0["password_salt"]), s0["password_hash"]):
                st.session_state.email = s0["email"]
                st.rerun()
            else:
                st.error("Wrong email or password.")
    stop_page()

# ---------------- Logged in ----------------
try:
    s = get_student(st.session_state.email)
except Exception as ex:
    show_db_error(ex)
    stop_page()
if not s:
    st.session_state.email = None
    st.rerun()

end = dt.date.fromisoformat(str(s["end_date"]))
days_left = (end - today).days + 1
is_admin = bool(ADMIN_EMAIL) and s["email"] == ADMIN_EMAIL
active = is_admin or (s.get("is_active", True) and days_left > 0)
plan_type = "💎 Paid plan" if s.get("plan_type") == "paid" else "🎁 Free trial"

with st.sidebar:
    st.markdown(f"### 👤 {s['name']}")
    st.caption(s["email"])
    st.metric("Days left", max(days_left, 0))
    st.caption(f"{plan_type} • ends {end}")
    if st.button("Logout", width="stretch"):
        st.session_state.email = None
        st.session_state.chat = []
        st.rerun()


def payment_section():
    st.subheader("💳 Plans & Payment")
    st.markdown(f"**Current status:** {plan_type} • ends **{end}** ({max(days_left, 0)} days left)")
    st.markdown(f'<div class="pay"><b>Pay via JazzCash</b><br>Account number: <b>{e(JC_NUMBER)}</b><br>'
                f'Account title: <b>{e(JC_TITLE)}</b><br>After paying, upload your receipt below. '
                'Your plan is activated after verification.</div>', unsafe_allow_html=True)
    for i, (d, p) in enumerate(PLANS.items()):
        card(f"{d} days plan", f"Rs {p}", None, ["c2", "c4", "c5"][i % 3], i * 0.1)
    with st.form("pay"):
        plan = st.selectbox("Choose plan", list(PLANS.keys()), format_func=lambda d: f"{d} days — Rs {PLANS[d]}")
        txn = st.text_input("JazzCash Transaction ID")
        up = st.file_uploader("Upload payment receipt (PNG/JPG, max 2 MB)", type=["png", "jpg", "jpeg"])
        go = st.form_submit_button("Submit for approval", width="stretch")
    if go:
        if not txn.strip() or up is None:
            st.error("Please enter the transaction ID and upload the receipt.")
        elif up.size > 2 * 1024 * 1024:
            st.error("Receipt is larger than 2 MB. Please upload a smaller screenshot.")
        else:
            try:
                db().table("payments").insert({
                    "student_email": s["email"], "plan_days": plan, "amount": PLANS[plan],
                    "txn_id": txn.strip(), "receipt_name": up.name, "receipt_type": up.type,
                    "receipt_b64": base64.b64encode(up.getvalue()).decode(), "status": "pending"}).execute()
                st.success("Payment submitted. It will be approved shortly.")
            except Exception as ex:
                show_db_error(ex)
    try:
        hist = (db().table("payments").select("plan_days,amount,txn_id,status,created_at")
                .eq("student_email", s["email"]).order("created_at", desc=True).limit(10).execute().data)
    except Exception:
        hist = []
    if hist:
        st.markdown("**Your payments**")
        icons = {"approved": "✅", "pending": "⏳", "rejected": "❌"}
        for p in hist:
            st.write(f"{icons.get(p['status'], '•')} {p['plan_days']} days — Rs {p['amount']} — "
                     f"TID {p['txn_id']} — {p['status']}")


def admin_section():
    st.subheader("🛡️ Admin: pending payments")
    rows = db().table("payments").select("*").eq("status", "pending").order("created_at").execute().data
    if not rows:
        st.info("No pending payments.")
    for p in rows:
        card(f"{p['student_email']}", f"{p['plan_days']} days • Rs {p['amount']} • TID {p['txn_id']}", "pending", "c4")
        try:
            st.image(base64.b64decode(p["receipt_b64"]), width=320)
        except Exception:
            st.write("Receipt image could not be shown.")
        c1, c2 = st.columns(2)
        if c1.button("✅ Approve", key=f"ap_{p['id']}", width="stretch"):
            stu = get_student(p["student_email"])
            if stu:
                cur_end = dt.date.fromisoformat(str(stu["end_date"]))
                new_end = (cur_end + dt.timedelta(days=p["plan_days"])) if cur_end >= today \
                    else (today + dt.timedelta(days=p["plan_days"] - 1))
                db().table("students").update({"end_date": new_end.isoformat(), "is_active": True,
                                               "plan_type": "paid"}).eq("id", stu["id"]).execute()
            db().table("payments").update({"status": "approved", "reviewed_at": dt.datetime.now(dt.timezone.utc).isoformat()}
                                          ).eq("id", p["id"]).execute()
            st.rerun()
        if c2.button("❌ Reject", key=f"rj_{p['id']}", width="stretch"):
            db().table("payments").update({"status": "rejected", "reviewed_at": dt.datetime.now(dt.timezone.utc).isoformat()}
                                          ).eq("id", p["id"]).execute()
            st.rerun()


if not active:
    st.warning("Your plan has ended. Choose a plan below and upload your JazzCash receipt to continue.")
    payment_section()
    stop_page()

st.success(f"Welcome, {s['name']}! {plan_type} • {max(days_left, 0)} days left (ends {end}).")

dates = [r["edition_date"] for r in
         db().table("daily_editions").select("edition_date").order("edition_date", desc=True)
         .limit(60).execute().data]
ed, chosen = None, None
if dates:
    chosen = st.selectbox("📅 Edition date (Archive)", dates)
    ed = db().table("daily_editions").select("*").eq("edition_date", chosen).execute().data[0]
    ticker(ed)

labels = ["📰 News", "🌍 Affairs", "✍️ Précis", "📚 Vocab", "📝 Notes", "🧠 Quiz", "🤖 Chatbot", "💳 Plans", "⬇️ Download"]
if is_admin:
    labels.append("🛡️ Admin")
tabs = st.tabs(labels)
NO_ED = "No edition is ready yet. The first one appears after the daily agent runs."
COLS = ["c1", "c2", "c3", "c4", "c5"]

with tabs[0]:
    st.subheader("📰 News & Editorial Summaries")
    if not ed:
        st.info(NO_ED)
    for i, n in enumerate(items(ed.get("news_summaries")) if ed else []):
        if isinstance(n, dict):
            card(n.get("headline", ""), n.get("summary", ""), "Exam angle: " + str(n.get("exam_angle", "")),
                 COLS[i % 5], i * 0.07)
        else:
            card("", n, None, COLS[i % 5], i * 0.07)

with tabs[1]:
    st.subheader("🌍 Current Affairs & Essay Angles")
    if not ed:
        st.info(NO_ED)
    for i, c in enumerate(items(ed.get("current_affairs")) if ed else []):
        if isinstance(c, dict):
            card(c.get("topic", ""), c.get("essay_angle", ""), "Essay angle", COLS[(i + 1) % 5], i * 0.07)
        else:
            card("", c, None, COLS[(i + 1) % 5], i * 0.07)

with tabs[2]:
    st.subheader("✍️ Précis Writing")
    if not ed:
        st.info(NO_ED)
    for i, p in enumerate(items(ed.get("precis_section")) if ed else []):
        if isinstance(p, dict):
            card(f"Passage {i + 1}", p.get("passage", ""), None, "c5")
            card(f"Précis {i + 1}", p.get("precis", ""), "Model answer", "c3")
        else:
            card("", p, None, "c5")

with tabs[3]:
    st.subheader("📚 Vocabulary, Synonyms & Antonyms")
    if not ed:
        st.info(NO_ED)
    else:
        vocab_table(items(ed.get("vocabulary_section")))

with tabs[4]:
    st.subheader("📝 Other CSS Notes")
    if not ed:
        st.info(NO_ED)
    for i, x in enumerate(items(ed.get("extra_css_notes")) if ed else []):
        card("", x, None, COLS[(i + 2) % 5], i * 0.07)

with tabs[5]:
    st.subheader("🧠 Daily Quiz")
    q = db().table("daily_quizzes").select("questions_json").eq("edition_date", chosen).execute().data if ed else []
    if not q:
        st.info("No quiz is available for this date.")
    else:
        questions = q[0]["questions_json"]
        with st.form(f"quiz_{chosen}"):
            answers = []
            for i, item in enumerate(questions):
                answers.append(st.radio(f"{i + 1}. {item.get('question', '')}", item.get("options", []),
                                        index=None, key=f"q_{chosen}_{i}"))
            sub = st.form_submit_button("Submit Quiz", width="stretch")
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
                st.write(("✅ " if ok else "❌ ") + f"Q{i + 1}: correct = **{correct}** — {item.get('explanation', '')}")
            st.success(f"Score: {score} / {len(questions)}")
            st.progress(score / max(len(questions), 1))
            db().table("quiz_attempts").insert({"student_email": s["email"], "edition_date": chosen,
                                                "score": score, "total_questions": len(questions)}).execute()
    hist = (db().table("quiz_attempts").select("edition_date,score,total_questions")
            .eq("student_email", s["email"]).order("attempted_at", desc=True).limit(10).execute().data)
    if hist:
        st.markdown("**Your recent scores**")
        st.dataframe(hist, width="stretch", hide_index=True)

with tabs[6]:
    st.subheader("🤖 Ask AC OFFICER")
    gkey = str(sec("GROQ_API_KEY", "")).strip()
    if not gkey:
        st.info("The chatbot needs GROQ_API_KEY in the Streamlit secrets.")
    else:
        prompt = st.chat_input("Ask about CSS, précis, vocabulary, essays...")
        if prompt:
            st.session_state.chat.append({"role": "user", "content": prompt})
            ctx = ""
            if ed:
                heads = [n.get("headline", "") for n in items(ed.get("news_summaries")) if isinstance(n, dict)][:8]
                ctx = "\nToday's headlines: " + " | ".join(heads)
            msgs = [{"role": "system", "content": SYSTEM + ctx}] + st.session_state.chat[-8:]
            reply = "Sorry, the assistant is busy right now. Please try again in a minute."
            with st.spinner("Thinking..."):
                for m in MODELS:
                    try:
                        r = Groq(api_key=gkey).chat.completions.create(
                            model=m, messages=msgs, temperature=0.4, max_tokens=1500)
                        reply = r.choices[0].message.content or reply
                        break
                    except Exception:
                        continue
            st.session_state.chat.append({"role": "assistant", "content": reply})
        for m in st.session_state.chat:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

with tabs[7]:
    payment_section()

with tabs[8]:
    st.subheader("⬇️ Download")
    if not ed:
        st.info(NO_ED)
    else:
        st.download_button("⬇️ PDF", make_pdf(ed), f"AC_OFFICER_Notes_{chosen}.pdf", "application/pdf",
                           width="stretch")
        st.download_button("⬇️ Word (.docx)", make_docx(ed), f"AC_OFFICER_Notes_{chosen}.docx",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           width="stretch")

if is_admin:
    with tabs[9]:
        admin_section()

footer()
