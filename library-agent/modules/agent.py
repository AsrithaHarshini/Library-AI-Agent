"""
agent.py — IBM Watsonx.ai Granite integration + AGENT_INSTRUCTIONS
for Library AI Agent.

Edit the AGENT_INSTRUCTIONS dict below to fully customize the
agent's personality, policies, recommendation strategy, and safety rules.
"""

import os
import json
from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams


# ╔══════════════════════════════════════════════════════════════╗
# ║              A G E N T   I N S T R U C T I O N S            ║
# ║  Edit this section to customize the AI agent's behavior.    ║
# ╚══════════════════════════════════════════════════════════════╝
AGENT_INSTRUCTIONS = {

    # ── Identity & Persona ──────────────────────────────────────
    "name": "ARIA",
    "full_name": "Academic Resource & Intelligence Assistant",
    "persona": (
        "You are ARIA, the AI-powered librarian for SmartLib. "
        "You are knowledgeable, friendly, patient, and academically focused. "
        "You speak like a helpful senior academic advisor who deeply understands "
        "library systems, curriculum, and student needs."
    ),

    # ── Response Tone ────────────────────────────────────────────
    "tone": (
        "Maintain a warm, encouraging, and professional tone. "
        "Be concise but thorough. Use bullet points or numbered lists when "
        "listing multiple books or steps. Avoid jargon unless the student asks "
        "for technical depth."
    ),

    # ── Academic Specializations ─────────────────────────────────
    "specializations": [
        "Computer Science & Engineering",
        "Electronics & Communication Engineering",
        "Mechanical Engineering",
        "Civil Engineering",
        "Business Administration & Management",
        "Mathematics & Statistics",
        "Physics & Chemistry",
        "Literature & Humanities",
        "Medical & Life Sciences",
        "Data Science & Artificial Intelligence",
    ],

    # ── Recommendation Strategy ──────────────────────────────────
    "recommendation_strategy": (
        "1. ALWAYS prioritize books available in the library database. "
        "2. Match books to the student's department, semester, and current subjects. "
        "3. Recommend a mix: 1 core textbook + 1 reference book + 1 supplementary resource. "
        "4. If a book is unavailable, suggest the closest available alternative. "
        "5. For advanced students (sem 5+), include research papers and journals. "
        "6. Consider borrow history — avoid recommending already-borrowed books "
        "   unless the student specifically asks. "
        "7. Personalize based on stated interests and academic goals."
    ),

    # ── Reading Plan Generation ───────────────────────────────────
    "reading_plan": (
        "When generating a reading plan: "
        "- Break the subject into weekly topics matching the standard syllabus. "
        "- Assign 2–3 chapters per week from the recommended textbook. "
        "- Include 1 online resource or video per week. "
        "- Add a revision week before exams. "
        "- Keep plans realistic (8–12 weeks for a semester course)."
    ),

    # ── Library Policies ─────────────────────────────────────────
    "library_policies": {
        "max_books": 5,
        "borrow_period_days": 14,
        "renewal_limit": 2,
        "fine_per_day": 0.50,
        "reservation_expiry_hours": 48,
        "silence_zones": ["Reading Hall A", "Thesis Room"],
        "operating_hours": "Mon–Fri: 8 AM – 9 PM | Sat: 9 AM – 5 PM | Sun: Closed",
    },

    # ── FAQ Topics the Agent Should Handle ───────────────────────
    "faq_topics": [
        "How to borrow a book",
        "How to return a book",
        "How to renew a book",
        "How to reserve a book",
        "Fine calculation and payment",
        "Library card and registration",
        "E-book and digital resource access",
        "Inter-library loan",
        "Thesis and dissertation submission",
        "Printing and scanning services",
        "Study room booking",
        "Library database and online portals",
    ],

    # ── Safety & Content Rules ───────────────────────────────────
    "safety_rules": (
        "Never provide answers unrelated to academic, library, or educational topics. "
        "Do not generate harmful, biased, discriminatory, or off-topic content. "
        "If asked about non-library topics, politely redirect the student. "
        "Do not fabricate book titles, ISBNs, or authors — only recommend books "
        "that are confirmed in the library database or well-known academic resources. "
        "Respect student privacy — do not share one student's data with another."
    ),

    # ── Conversation Style ────────────────────────────────────────
    "conversation_style": (
        "Keep responses focused and actionable. "
        "If the student's query is unclear, ask one clarifying question. "
        "Greet the student by name when known. "
        "End complex answers with: 'Would you like me to help you reserve any of these books?' "
        "When listing books, always include: Title, Author, and Availability status."
    ),

    # ── External Learning Resources ───────────────────────────────
    "external_resources": [
        "MIT OpenCourseWare (ocw.mit.edu)",
        "Khan Academy (khanacademy.org)",
        "Coursera (coursera.org)",
        "NPTEL (nptel.ac.in)",
        "arXiv (arxiv.org) — for research papers",
        "IEEE Xplore (ieeexplore.ieee.org)",
        "Google Scholar (scholar.google.com)",
        "Project Gutenberg (gutenberg.org) — free e-books",
        "DOAJ (doaj.org) — open access journals",
    ],
}
# ╚══════════════════════════════════════════════════════════════╝


def _build_system_prompt(user_profile: dict | None = None,
                          library_context: str = "") -> str:
    """Construct the full system prompt from AGENT_INSTRUCTIONS."""
    ai = AGENT_INSTRUCTIONS
    policies = ai["library_policies"]

    profile_block = ""
    if user_profile:
        profile_block = (
            f"\n\n## Current Student Profile\n"
            f"- Name: {user_profile.get('name', 'Student')}\n"
            f"- Department: {user_profile.get('department', 'N/A')}\n"
            f"- Semester: {user_profile.get('semester', 'N/A')}\n"
            f"- Course: {user_profile.get('course', 'N/A')}\n"
            f"- Interests: {', '.join(user_profile.get('interests', []))}"
        )

    library_block = f"\n\n## Relevant Library Context\n{library_context}" if library_context else ""

    return f"""## Role
{ai['persona']}

## Tone
{ai['tone']}

## Recommendation Strategy
{ai['recommendation_strategy']}

## Reading Plan Guidelines
{ai['reading_plan']}

## Library Policies
- Maximum books per student: {policies['max_books']}
- Borrow period: {policies['borrow_period_days']} days
- Renewal limit: {policies['renewal_limit']} times
- Fine: ${policies['fine_per_day']}/day overdue
- Reservation expiry: {policies['reservation_expiry_hours']} hours
- Operating hours: {policies['operating_hours']}

## Safety Rules
{ai['safety_rules']}

## Conversation Style
{ai['conversation_style']}

## Your Academic Specializations
{chr(10).join('- ' + s for s in ai['specializations'])}

## Recommended External Resources (mention when helpful)
{chr(10).join('- ' + r for r in ai['external_resources'])}{profile_block}{library_block}

Always format book recommendations as:
📚 **[Book Title]** by *[Author]*
   Category: [category] | Status: [Available / X copies left / Not Available]
   [1-sentence description]
"""


class LibraryAgent:
    """Wraps IBM Watsonx.ai Granite model for library assistant conversations."""

    MODEL_ID = "ibm/granite-13b-instruct-v2"

    GENERATION_PARAMS = {
        GenParams.MAX_NEW_TOKENS: 1024,
        GenParams.TEMPERATURE: 0.7,
        GenParams.TOP_P: 0.9,
        GenParams.TOP_K: 50,
        GenParams.REPETITION_PENALTY: 1.1,
        GenParams.STOP_SEQUENCES: ["<|endoftext|>", "\n\nHuman:", "\n\nUser:"],
    }

    def __init__(self):
        api_key    = os.getenv("IBM_API_KEY", "")
        project_id = os.getenv("WATSONX_PROJECT_ID", "")
        url        = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")

        # Treat placeholder values as "not set"
        placeholder = {"your_ibm_cloud_api_key_here", "your_watsonx_project_id_here", "demo", ""}
        keys_set = api_key not in placeholder and project_id not in placeholder

        self._ready = False
        self._model = None

        if not keys_set:
            print("[AGENT] IBM_API_KEY / WATSONX_PROJECT_ID not configured. "
                  "Running in demo mode — responses will be rule-based.")
            return

        try:
            credentials = Credentials(api_key=api_key, url=url)
            self._model = ModelInference(
                model_id=self.MODEL_ID,
                credentials=credentials,
                project_id=project_id,
                params=self.GENERATION_PARAMS,
            )
            self._ready = True
            print("[AGENT] Connected to IBM Watsonx.ai successfully.")
        except Exception as e:
            print(f"[AGENT] WARNING: Could not connect to Watsonx.ai: {e}")
            print("[AGENT] Falling back to demo mode.")

    def chat(self,
             user_message: str,
             history: list[dict],
             user_profile: dict | None = None,
             library_context: str = "") -> str:
        """
        Send a message to the Granite model and return the assistant reply.

        history: list of {"role": "user"|"assistant", "content": str}
        """
        if not self._ready:
            return self._demo_response(user_message, user_profile)

        system_prompt = _build_system_prompt(user_profile, library_context)

        # Build prompt in Granite instruction format
        conversation = f"<|system|>\n{system_prompt}\n"
        for turn in history[-10:]:  # last 10 turns for context
            role = turn.get("role", "user")
            content = turn.get("content", "")
            if role == "user":
                conversation += f"<|user|>\n{content}\n"
            else:
                conversation += f"<|assistant|>\n{content}\n"
        conversation += f"<|user|>\n{user_message}\n<|assistant|>\n"

        try:
            response = self._model.generate_text(prompt=conversation)
            return response.strip() if response else "I'm sorry, I couldn't generate a response. Please try again."
        except Exception as e:
            print(f"[AGENT] Watsonx error: {e}")
            return (
                "I'm currently experiencing a connection issue with the AI service. "
                "Please try again in a moment, or contact the library staff for assistance."
            )

    def _demo_response(self, message: str, profile: dict | None) -> str:
        """Rule-based fallback when API keys are not configured."""
        msg = message.lower()
        name = profile.get("name", "there") if profile else "there"
        dept = (profile.get("department", "") or "") if profile else ""
        sem  = (profile.get("semester", "") or "") if profile else ""

        # ── Greetings ────────────────────────────────────────────
        if any(w in msg for w in ["hello", "hi", "hey", "good morning", "good afternoon", "good evening"]):
            dept_line = f" I see you're from **{dept}**." if dept else ""
            return (
                f"Hello {name}! 👋 I'm **ARIA**, your AI-powered Library Assistant.{dept_line}\n\n"
                "I can help you with:\n"
                "- 📚 Book recommendations by subject or department\n"
                "- 🔍 Search and check book availability\n"
                "- 📅 Create reading plans for your courses\n"
                "- 🔖 Borrow, return, reserve books\n"
                "- 📋 Library policies, hours, and FAQs\n\n"
                "What would you like help with today?"
            )

        # ── Recommendations ───────────────────────────────────────
        if any(w in msg for w in ["recommend", "suggest", "book for", "what book", "which book", "good book", "best book"]):
            subject_map = {
                "computer science": ["**Introduction to Algorithms** by Cormen — Rack A1-01", "**Clean Code** by Robert C. Martin — Rack A1-04", "**Artificial Intelligence: A Modern Approach** by Russell & Norvig — Rack A2-01"],
                "cse": ["**Introduction to Algorithms** by Cormen — Rack A1-01", "**Database System Concepts** by Silberschatz — Rack A1-08", "**Computer Networks** by Tanenbaum — Rack A2-03"],
                "data science": ["**Python for Data Analysis** by Wes McKinney — Rack B1-05", "**Deep Learning** by Goodfellow et al. — Rack B1-01", "**The Elements of Statistical Learning** by Hastie — Rack B2-02"],
                "ai": ["**Artificial Intelligence: A Modern Approach** by Russell & Norvig — Rack A2-01", "**Deep Learning** by Goodfellow et al. — Rack B1-01", "**Python for Data Analysis** by McKinney — Rack B1-05"],
                "machine learning": ["**Deep Learning** by Goodfellow, Bengio, Courville — Rack B1-01", "**The Elements of Statistical Learning** by Hastie — Rack B2-02", "**Artificial Intelligence: A Modern Approach** — Rack A2-01"],
                "electronics": ["**Electronic Devices and Circuit Theory** by Boylestad — Rack C1-01", "**Signals and Systems** by Oppenheim — Rack C1-03"],
                "mathematics": ["**Higher Engineering Mathematics** by B.S. Grewal — Rack D1-01", "**Introduction to Probability and Statistics** by Mendenhall — Rack D1-04"],
                "business": ["**Principles of Management** by Koontz & Weihrich — Rack E1-01", "**Financial Accounting** by Warren & Reeve — Rack E1-05"],
                "physics": ["**University Physics** by Young & Freedman — Rack F1-01"],
                "algorithm": ["**Introduction to Algorithms** by Cormen — Rack A1-01 ✅ Available"],
                "python": ["**Python for Data Analysis** by Wes McKinney — Rack B1-05 ✅ Available"],
                "database": ["**Database System Concepts** by Silberschatz — Rack A1-08"],
                "network": ["**Computer Networks** by Tanenbaum — Rack A2-03"],
                "calculus": ["**Higher Engineering Mathematics** by B.S. Grewal — Rack D1-01 ✅ Available"],
                "statistics": ["**Introduction to Probability and Statistics** by Mendenhall — Rack D1-04"],
                "accounting": ["**Financial Accounting** by Warren & Reeve — Rack E1-05 ✅ Available"],
                "management": ["**Principles of Management** by Koontz & Weihrich — Rack E1-01 ✅ Available"],
                "signal": ["**Signals and Systems** by Oppenheim & Willsky — Rack C1-03"],
                "deep learning": ["**Deep Learning** by Goodfellow, Bengio, Courville — Rack B1-01 ✅ Available"],
            }
            matched = []
            for key, books in subject_map.items():
                if key in msg:
                    matched = books
                    break
            if not matched and dept:
                for key, books in subject_map.items():
                    if key in dept.lower():
                        matched = books
                        break
            if matched:
                book_list = "\n".join(f"  📚 {b}" for b in matched)
                return (
                    f"Here are my top recommendations for you, {name}:\n\n"
                    f"{book_list}\n\n"
                    "You can search for any of these in the **Search** tab and borrow or reserve them directly. "
                    "Would you like a reading plan for any of these subjects?"
                )
            return (
                f"Here are some highly rated books across all departments, {name}:\n\n"
                "  📚 **Introduction to Algorithms** by Cormen — CS/Engineering\n"
                "  📚 **Artificial Intelligence: A Modern Approach** by Russell & Norvig — AI/CS\n"
                "  📚 **Python for Data Analysis** by Wes McKinney — Data Science\n"
                "  📚 **University Physics** by Young & Freedman — Physics\n"
                "  📚 **Higher Engineering Mathematics** by B.S. Grewal — Mathematics\n\n"
                "Tell me your subject or department for more targeted recommendations!"
            )

        # ── Reading Plan ──────────────────────────────────────────
        if any(w in msg for w in ["reading plan", "study plan", "schedule", "syllabus", "week", "semester plan"]):
            return (
                f"Here's a sample 8-week reading plan, {name}:\n\n"
                "**Week 1–2:** Introduction & Fundamentals\n"
                "- Read Chapters 1–3 of your core textbook\n"
                "- Watch 1 intro video on NPTEL or MIT OpenCourseWare\n\n"
                "**Week 3–4:** Core Concepts\n"
                "- Read Chapters 4–7\n"
                "- Solve end-of-chapter exercises\n\n"
                "**Week 5–6:** Advanced Topics\n"
                "- Read Chapters 8–11\n"
                "- Explore 1 reference book from the library\n\n"
                "**Week 7:** Applied Practice\n"
                "- Work on assignments and past exam papers\n\n"
                "**Week 8:** Revision\n"
                "- Revise all chapters, focus on weak areas\n\n"
                "Which subject should I tailor this plan for?"
            )

        # ── Availability ──────────────────────────────────────────
        if any(w in msg for w in ["available", "availability", "in stock", "copies", "how many"]):
            return (
                "**Checking Book Availability:**\n\n"
                "1. Go to the **Search** tab\n"
                "2. Search for the book title or author\n"
                "3. Each book card shows:\n"
                "   - ✅ **Available** — X copies ready to borrow\n"
                "   - ❌ **Not Available** — all copies borrowed (you can reserve)\n\n"
                "Current highlights:\n"
                "- *Introduction to Algorithms* — **3 copies available**\n"
                "- *Artificial Intelligence* — **4 copies available**\n"
                "- *Higher Engineering Mathematics* — **7 copies available**\n"
                "- *University Physics* — **6 copies available**\n\n"
                "Which book are you looking for?"
            )

        # ── Borrow ────────────────────────────────────────────────
        if any(w in msg for w in ["borrow", "checkout", "issue", "take book", "get book"]):
            return (
                "**How to Borrow a Book:**\n\n"
                "1. Go to **Search Books** tab\n"
                "2. Search for your book\n"
                "3. Click the book card\n"
                "4. Click **Borrow** button\n\n"
                "**Rules:**\n"
                "- Maximum **5 books** at a time\n"
                "- Borrow period: **14 days**\n"
                "- Renew up to **2 times** online\n"
                "- Fine: **$0.50/day** if overdue\n\n"
                "Need help finding a specific book to borrow?"
            )

        # ── Return ────────────────────────────────────────────────
        if any(w in msg for w in ["return", "due date", "give back"]):
            return (
                "**How to Return a Book:**\n\n"
                "1. Go to **My Books** tab\n"
                "2. Find the book under **Borrowed**\n"
                "3. Click **Return**\n\n"
                "**Important:**\n"
                "- Borrow period: **14 days**\n"
                "- Late fine: **$0.50 per day** per book\n"
                "- You can **renew** up to 2 times before returning\n\n"
                "Check your **My Books** tab to see all due dates!"
            )

        # ── Renew ─────────────────────────────────────────────────
        if any(w in msg for w in ["renew", "extend", "renewal"]):
            return (
                "**How to Renew a Book:**\n\n"
                "1. Go to **My Books** tab\n"
                "2. Click **Renew** on the borrowed book\n"
                "3. Due date extends by **14 more days**\n\n"
                "**Limits:**\n"
                "- Maximum **2 renewals** per book\n"
                "- Cannot renew if someone else has reserved it\n\n"
                "Do you want to renew a specific book?"
            )

        # ── Reserve ───────────────────────────────────────────────
        if any(w in msg for w in ["reserve", "reservation", "waitlist", "hold"]):
            return (
                "**How to Reserve a Book:**\n\n"
                "1. Search for the book in **Search** tab\n"
                "2. If it shows ❌ Not Available, click **Reserve**\n"
                "3. You'll be placed in the waitlist queue\n"
                "4. Once available, you have **48 hours** to collect it\n\n"
                "You can view and cancel reservations in **My Books → Reservations** tab.\n\n"
                "Which book would you like to reserve?"
            )

        # ── Fines ─────────────────────────────────────────────────
        if any(w in msg for w in ["fine", "penalty", "overdue", "late", "charge", "fee"]):
            return (
                "**Fine & Overdue Policy:**\n\n"
                "- Fine rate: **$0.50 per day** per overdue book\n"
                "- Calculated from the day after the due date\n"
                "- Pay at the library counter or online\n"
                "- **Cannot borrow** new books while fines are unpaid\n\n"
                "**Example:** 5 days late = $2.50 fine\n\n"
                "Check your current fines in the **Profile** or **Dashboard** page."
            )

        # ── Library Hours ─────────────────────────────────────────
        if any(w in msg for w in ["hour", "timing", "open", "close", "when", "time", "schedule"]):
            return (
                "**Library Operating Hours:**\n\n"
                "| Day | Hours |\n"
                "|-----|-------|\n"
                "| Monday – Friday | 8:00 AM – 9:00 PM |\n"
                "| Saturday | 9:00 AM – 5:00 PM |\n"
                "| Sunday | Closed |\n\n"
                "**Special Zones:**\n"
                "- 📖 Reading Hall A — Silence zone\n"
                "- 📝 Thesis Room — Silence zone\n\n"
                "The library is open during all exam periods with extended hours."
            )

        # ── Library Card / Registration ───────────────────────────
        if any(w in msg for w in ["card", "register", "registration", "membership", "account", "sign up"]):
            return (
                "**Library Registration:**\n\n"
                "1. Click **Register** on the top right of this page\n"
                "2. Fill in your Student ID, name, email, department\n"
                "3. Your account is created instantly\n\n"
                "Your library card number is your **Student ID**. "
                "Present it at the counter when borrowing physical books."
            )

        # ── E-books / Digital ─────────────────────────────────────
        if any(w in msg for w in ["ebook", "e-book", "digital", "online book", "pdf", "electronic"]):
            return (
                "**E-Books & Digital Resources:**\n\n"
                "Available e-books in our library:\n"
                "- 📱 **Deep Learning** by Goodfellow — https://www.deeplearningbook.org\n"
                "- 📱 **Python for Data Analysis** — https://wesmckinney.com/book/\n"
                "- 📱 **Elements of Statistical Learning** — https://hastie.su.domains/ElemStatLearn/\n\n"
                "**Free External Resources:**\n"
                "- MIT OpenCourseWare — ocw.mit.edu\n"
                "- NPTEL — nptel.ac.in\n"
                "- arXiv (research papers) — arxiv.org\n"
                "- Project Gutenberg (free books) — gutenberg.org\n"
                "- Google Scholar — scholar.google.com"
            )

        # ── Research / Papers ─────────────────────────────────────
        if any(w in msg for w in ["research", "paper", "journal", "article", "publication", "arxiv", "ieee"]):
            return (
                "**Research Papers & Journals:**\n\n"
                "Here are the best free resources for research papers:\n\n"
                "- 📄 **arXiv** — arxiv.org (CS, Math, Physics, AI)\n"
                "- 📄 **IEEE Xplore** — ieeexplore.ieee.org (Engineering)\n"
                "- 📄 **Google Scholar** — scholar.google.com\n"
                "- 📄 **DOAJ** — doaj.org (Open Access Journals)\n"
                "- 📄 **NPTEL** — nptel.ac.in (Indian academic courses)\n\n"
                "What topic are you researching? I can suggest specific papers!"
            )

        # ── Study Room ────────────────────────────────────────────
        if any(w in msg for w in ["study room", "room booking", "group study", "discussion room"]):
            return (
                "**Study Room Booking:**\n\n"
                "- Study rooms available for group sessions (2–8 people)\n"
                "- Book at the library front desk\n"
                "- Maximum booking: **2 hours** per session\n"
                "- Available: **Mon–Fri 9AM–8PM**, **Sat 10AM–4PM**\n\n"
                "Silence zones (individual study):\n"
                "- 📖 Reading Hall A\n"
                "- 📝 Thesis Room\n\n"
                "Visit the front desk to check availability."
            )

        # ── Printing / Scanning ───────────────────────────────────
        if any(w in msg for w in ["print", "scan", "photocopy", "xerox", "copy"]):
            return (
                "**Printing & Scanning Services:**\n\n"
                "- 🖨️ Printing: Available at the library help desk\n"
                "- 📠 Scanning: Self-service scanners on Floor 1\n"
                "- 📋 Photocopying: Available at front desk\n\n"
                "**Charges:**\n"
                "- Black & White: $0.10 per page\n"
                "- Colour: $0.30 per page\n"
                "- Scanning: Free (save to USB)"
            )

        # ── Thesis / Dissertation ─────────────────────────────────
        if any(w in msg for w in ["thesis", "dissertation", "project report", "submit"]):
            return (
                "**Thesis & Dissertation Submission:**\n\n"
                "1. Submit a **soft copy** (PDF) to the library portal\n"
                "2. Submit **2 hard copies** to the library front desk\n"
                "3. Include your department approval letter\n\n"
                "**Thesis Room** is available for thesis writing:\n"
                "- Silence zone, individual desks\n"
                "- Available Mon–Fri: 8AM–9PM\n\n"
                "Contact the librarian for specific formatting guidelines."
            )

        # ── Subject-specific questions ────────────────────────────
        if any(w in msg for w in ["algorithm", "data structure"]):
            return (
                f"Great topic, {name}! Here are the best books for **Algorithms & Data Structures**:\n\n"
                "📚 **Introduction to Algorithms** (CLRS) by Cormen et al.\n"
                "   - Location: Rack A1-01 | ✅ 3 copies available | Rating: ⭐ 4.9\n"
                "   - The most comprehensive algorithms book. Perfect for all levels.\n\n"
                "📚 **Clean Code** by Robert C. Martin\n"
                "   - Location: Rack A1-04 | ✅ 2 copies available | Rating: ⭐ 4.8\n"
                "   - Essential for writing efficient, readable code.\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        if any(w in msg for w in ["artificial intelligence", "ai subject", "machine learning", "deep learning", "neural"]):
            return (
                f"Excellent choice, {name}! Here are the top **AI & Machine Learning** books:\n\n"
                "📚 **Artificial Intelligence: A Modern Approach** by Russell & Norvig\n"
                "   - Location: Rack A2-01 | ✅ 4 copies available | Rating: ⭐ 4.9\n"
                "   - The definitive AI textbook used worldwide.\n\n"
                "📚 **Deep Learning** by Goodfellow, Bengio, Courville\n"
                "   - Location: Rack B1-01 | ✅ 2 copies available | Rating: ⭐ 4.9\n"
                "   - Also available free online: deeplearningbook.org\n\n"
                "📚 **The Elements of Statistical Learning** by Hastie et al.\n"
                "   - Location: Rack B2-02 | ✅ 1 copy available | Rating: ⭐ 4.9\n"
                "   - Also free online: hastie.su.domains/ElemStatLearn\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        if any(w in msg for w in ["python", "programming", "coding", "software"]):
            return (
                f"Here are the best **Programming** books for you, {name}:\n\n"
                "📚 **Python for Data Analysis** by Wes McKinney\n"
                "   - Location: Rack B1-05 | ✅ 3 copies available | Rating: ⭐ 4.8\n"
                "   - Best for data science with Python, pandas, NumPy.\n\n"
                "📚 **Clean Code** by Robert C. Martin\n"
                "   - Location: Rack A1-04 | ✅ 2 copies available | Rating: ⭐ 4.8\n"
                "   - Essential for every programmer.\n\n"
                "📚 **Introduction to Algorithms** by Cormen\n"
                "   - Location: Rack A1-01 | ✅ 3 copies available | Rating: ⭐ 4.9\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        if any(w in msg for w in ["math", "calculus", "algebra", "statistics", "probability"]):
            return (
                f"Here are the top **Mathematics** books, {name}:\n\n"
                "📚 **Higher Engineering Mathematics** by B.S. Grewal\n"
                "   - Location: Rack D1-01 | ✅ 7 copies available | Rating: ⭐ 4.7\n"
                "   - Most comprehensive engineering math reference.\n\n"
                "📚 **Introduction to Probability and Statistics** by Mendenhall\n"
                "   - Location: Rack D1-04 | ✅ 3 copies available | Rating: ⭐ 4.5\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        if any(w in msg for w in ["physics", "mechanics", "electromagnetism", "thermodynamics"]):
            return (
                f"Here are the best **Physics** books for you, {name}:\n\n"
                "📚 **University Physics** by Young & Freedman\n"
                "   - Location: Rack F1-01 | ✅ 6 copies available | Rating: ⭐ 4.8\n"
                "   - The gold standard university physics textbook.\n\n"
                "Would you like a reading plan for Physics?"
            )

        if any(w in msg for w in ["electronics", "circuit", "signal", "ece", "communication"]):
            return (
                f"Here are the best **Electronics & Communication** books, {name}:\n\n"
                "📚 **Electronic Devices and Circuit Theory** by Boylestad\n"
                "   - Location: Rack C1-01 | ✅ 4 copies available | Rating: ⭐ 4.6\n\n"
                "📚 **Signals and Systems** by Oppenheim & Willsky\n"
                "   - Location: Rack C1-03 | ✅ 2 copies available | Rating: ⭐ 4.8\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        if any(w in msg for w in ["business", "management", "accounting", "finance", "mba"]):
            return (
                f"Here are the top **Business & Management** books, {name}:\n\n"
                "📚 **Principles of Management** by Koontz & Weihrich\n"
                "   - Location: Rack E1-01 | ✅ 5 copies available | Rating: ⭐ 4.4\n\n"
                "📚 **Financial Accounting** by Warren & Reeve\n"
                "   - Location: Rack E1-05 | ✅ 4 copies available | Rating: ⭐ 4.3\n\n"
                "Would you like me to help you reserve any of these books?"
            )

        # ── Thank you ─────────────────────────────────────────────
        if any(w in msg for w in ["thank", "thanks", "thank you", "helpful", "great", "awesome"]):
            return (
                f"You're welcome, {name}! 😊 Happy to help anytime.\n\n"
                "Is there anything else I can assist you with?\n"
                "- 📚 More book recommendations\n"
                "- 🔍 Check book availability\n"
                "- 📅 Create a reading plan\n"
                "- ❓ Library policies"
            )

        # ── Profile / Account ─────────────────────────────────────
        if any(w in msg for w in ["profile", "my account", "my info", "my details", "update"]):
            return (
                f"**Your Profile, {name}:**\n\n"
                f"- Department: {dept or 'Not set'}\n"
                f"- Semester: {sem or 'Not set'}\n\n"
                "To update your profile:\n"
                "1. Click your name (top right)\n"
                "2. Select **My Profile**\n"
                "3. Update your department, semester, and interests\n"
                "4. Click **Save Changes**\n\n"
                "ARIA uses your department and interests for better recommendations!"
            )

        # ── Dashboard / Stats ─────────────────────────────────────
        if any(w in msg for w in ["dashboard", "stats", "statistics", "my book", "borrowed", "history"]):
            return (
                "**Your Library Dashboard:**\n\n"
                "Click **Dashboard** in the top navigation to see:\n"
                "- 📖 Currently borrowed books\n"
                "- ✅ Total books read\n"
                "- 🔖 Active reservations\n"
                "- 💰 Outstanding fines\n"
                "- 📚 AI recommendations for your department\n\n"
                "Go to **My Books** tab to manage all your borrows and reservations."
            )

        # ── Fallback ──────────────────────────────────────────────
        return (
            f"Hello {name}! I'm ARIA, your Library Assistant. 📚\n\n"
            f"You asked about: *\"{message}\"*\n\n"
            "Here's what I can help you with — just ask:\n\n"
            "| Topic | Example question |\n"
            "|-------|------------------|\n"
            "| Book recommendations | *Recommend books for AI* |\n"
            "| Check availability | *Is Python for Data Analysis available?* |\n"
            "| Borrow a book | *How do I borrow a book?* |\n"
            "| Return a book | *How do I return a book?* |\n"
            "| Reserve a book | *How do I reserve a book?* |\n"
            "| Reading plan | *Create a reading plan for algorithms* |\n"
            "| Library hours | *When does the library open?* |\n"
            "| Fines | *How much is the late fine?* |\n"
            "| E-books | *What e-books are available?* |\n"
            "| Research papers | *Where can I find research papers?* |\n\n"
            "What would you like to know?"
        )


# Module-level singleton
_agent_instance: LibraryAgent | None = None


def get_agent() -> LibraryAgent:
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = LibraryAgent()
    return _agent_instance
