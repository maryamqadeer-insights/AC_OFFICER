"""Roz subah GitHub Actions is script ko chalata hai."""
import os, re, json, smtplib, datetime as dt
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import feedparser
from groq import Groq
from supabase import create_client

from doc_builder import make_pdf, make_docx

# Models tried in order; first one that works is used. Override with GROQ_MODEL secret if needed.
MODELS = [m for m in [os.environ.get("GROQ_MODEL", "").strip(),
                      "openai/gpt-oss-120b", "openai/gpt-oss-20b"] if m]
FEEDS = [
    "https://www.dawn.com/feeds/home",
    "https://www.dawn.com/feeds/pakistan",
    "https://www.dawn.com/feeds/world",
    "https://www.dawn.com/feeds/business",
]

SUPABASE_URL = os.environ["SUPABASE_URL"].strip().strip('"').rstrip("/")
sb = create_client(SUPABASE_URL, os.environ["SUPABASE_KEY"].strip().strip('"'))
today = dt.datetime.now(ZoneInfo("Asia/Karachi")).date()
today_s = today.isoformat()


def fetch_news():
    seen, items = set(), []
    for url in FEEDS:
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0 (CSS-Study-Bot)")
            for e in feed.entries[:15]:
                title = e.get("title", "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                summ = re.sub(r"<[^>]+>", " ", e.get("summary", ""))
                summ = re.sub(r"\s+", " ", summ).strip()
                items.append(f"- {title}. {summ}")
        except Exception as ex:
            print("Feed error:", url, ex)
    print("News items:", len(items))
    return "\n".join(items)[:12000]


PROMPT = """You are an expert CSS (Pakistan) exam mentor. From the news text below create study material.
Return ONLY a valid JSON object with exactly these keys:
{
 "news_summaries": [{"headline": "", "summary": "2-3 sentences", "exam_angle": "policy/economic/social angle"}],   (6 to 8 items)
 "current_affairs": [{"topic": "", "essay_angle": ""}],   (4 to 5 items)
 "precis": [{"passage": "about 120 words", "precis": "about 40 words"}],   (2 items)
 "vocabulary": [{"word": "", "meaning": "", "synonyms": ["", ""], "antonyms": ["", ""], "example": ""}],   (10 items)
 "extra_notes": ["short exam tip or term", "..."],   (5 items)
 "quiz": [{"question": "", "options": ["", "", "", ""], "answer_index": 0, "explanation": ""}]   (10 items, answer_index is 0-3)
}
Write original text in your own words. No markdown."""


def generate(news_text):
    client = Groq(api_key=os.environ["GROQ_API_KEY"].strip())
    last = None
    for model in MODELS:
        try:
            print("Trying model:", model)
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": PROMPT},
                          {"role": "user", "content": news_text[:9000]}],
                temperature=0.3,
                max_tokens=7000,
                response_format={"type": "json_object"},
            )
            return json.loads(resp.choices[0].message.content)
        except Exception as ex:
            print("Model failed:", model, str(ex)[:300])
            last = ex
    raise last


def get_or_create_edition():
    res = sb.table("daily_editions").select("*").eq("edition_date", today_s).execute().data
    if res:
        print("Edition already exists - reusing.")
        return res[0]
    news = fetch_news()
    if len(news) < 200:
        raise RuntimeError("Not enough news fetched; check FEEDS.")
    data = generate(news)
    row = {
        "edition_date": today_s,
        "news_summaries": data.get("news_summaries", []),
        "current_affairs": data.get("current_affairs", []),
        "precis_section": data.get("precis", []),
        "vocabulary_section": data.get("vocabulary", []),
        "extra_css_notes": data.get("extra_notes", []),
    }
    sb.table("daily_editions").upsert(row, on_conflict="edition_date").execute()
    quiz = data.get("quiz", [])
    if quiz:
        sb.table("daily_quizzes").upsert(
            {"edition_date": today_s, "questions_json": quiz}, on_conflict="edition_date").execute()
    return row


def send_all(edition):
    students = (sb.table("students").select("*").eq("is_active", True)
                .gte("end_date", today_s).execute().data)
    students = [s for s in students if s.get("last_sent_date") != today_s]
    print("Students to email:", len(students))
    if not students:
        return
    pdf_b, docx_b = make_pdf(edition), make_docx(edition)
    user, pw = os.environ["GMAIL_USER"].strip(), os.environ["GMAIL_APP_PASSWORD"].strip().replace(" ", "")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(user, pw)
        for s in students:
            try:
                msg = EmailMessage()
                msg["Subject"] = f"AC OFFICER - Daily CSS Study Notes - {today_s}"
                msg["From"] = user
                msg["To"] = s["email"]
                msg.set_content(f"Assalam o Alaikum {s['name']},\n\nAaj ke AC OFFICER CSS study notes (PDF + Word) attached hain.\n"
                                f"Quiz aur archive ke liye app kholein.\n\nBest of luck!")
                msg.add_attachment(pdf_b, maintype="application", subtype="pdf",
                                   filename=f"AC_OFFICER_Notes_{today_s}.pdf")
                msg.add_attachment(docx_b, maintype="application",
                                   subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
                                   filename=f"AC_OFFICER_Notes_{today_s}.docx")
                smtp.send_message(msg)
                sb.table("students").update({"last_sent_date": today_s}).eq("id", s["id"]).execute()
                print("Sent:", s["email"])
            except Exception as ex:
                print("Failed:", s["email"], ex)


if __name__ == "__main__":
    try:
        print("Supabase host:", SUPABASE_URL.split("//")[-1])
        ed = get_or_create_edition()
        send_all(ed)
        print("Done.")
    except Exception as ex:
        print(f"::error title=Agent failed::{type(ex).__name__}: {str(ex)[:500]}")
        raise
