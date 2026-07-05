# 📚 SmartLib AI — Library Intelligence Agent

> An AI-powered Library Management System built with **Python Flask** + **IBM Watsonx.ai (Granite)** + **Bootstrap 5**. Featuring a ChatGPT-style conversational assistant, real-time book availability, personalized recommendations, reservations, and a full student dashboard.

---

## ✨ Features

| Category | Features |
|---|---|
| 🤖 **AI Agent (ARIA)** | IBM Watsonx.ai Granite model, natural language queries, personalized recommendations, reading plans, book summaries |
| 📚 **Library** | 15+ sample books, real-time availability, borrow/return/renew, reservation & waitlist system |
| 🔍 **Smart Search** | Search by title, author, ISBN, subject, tags; filter by department, category, availability |
| 👤 **Student Profile** | Department, semester, course, interests — all fed to the AI for personalization |
| 📊 **Dashboard** | Borrow stats, overdue alerts, fine tracking, reading analytics |
| 💬 **Chat UI** | ChatGPT-style interface, markdown rendering, typing indicators, conversation history |
| 🌙 **Dark Mode** | Full dark/light theme toggle, persisted in localStorage |
| 📱 **Mobile-First** | Fully responsive Bootstrap layout, bottom navigation for mobile |
| 🔐 **Auth** | JWT-based login/register, bcrypt password hashing |
| 🗄️ **Database** | SQLite (dev) / MySQL (prod) via SQLAlchemy ORM |

---

## 🗂️ Project Structure

```
library-agent/
├── app.py                    # Flask app + all REST API routes
├── requirements.txt          # Python dependencies
├── .env                      # Environment config (DO NOT commit)
├── .env.example              # Template for .env
├── modules/
│   ├── __init__.py
│   ├── agent.py              # ← AGENT_INSTRUCTIONS + Watsonx.ai integration
│   ├── auth.py               # Password hashing, JWT generation
│   ├── database.py           # SQLAlchemy models (User, Book, BorrowRecord, etc.)
│   └── seed_data.py          # Sample library data seeder
├── templates/
│   └── index.html            # Single-page HTML frontend
└── static/
    ├── css/
    │   └── style.css         # All custom CSS (dark mode, animations, responsive)
    └── js/
        └── app.js            # All frontend JavaScript (SPA logic)
```

---

## ⚡ Quick Start

### 1. Clone / Download

```bash
cd library-agent
```

### 2. Create & Activate Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux
```

Edit `.env` and fill in your credentials:

```env
IBM_API_KEY=your_ibm_cloud_api_key_here
WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com

FLASK_SECRET_KEY=a-long-random-secret-key
JWT_SECRET_KEY=another-long-random-key
```

### 5. Run the Application

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

**Demo accounts** (auto-seeded):
| Role | Email | Password |
|------|-------|----------|
| Student | alice@university.edu | password123 |
| Student | bob@university.edu | password123 |
| Librarian | librarian@university.edu | librarian123 |

---

## 🔑 Getting IBM Watsonx.ai Credentials

1. Sign up at [IBM Cloud](https://cloud.ibm.com) (free tier available)
2. Create a **Watson Machine Learning** service instance
3. Go to **Manage → API Keys** → Create API Key
4. Go to your **Watsonx.ai project** → Settings → copy the **Project ID**
5. Add both to your `.env` file

> **Without API keys:** The app runs in **demo mode** with rule-based responses. All library features (search, borrow, reserve, dashboard) work normally.

---

## 🤖 Customizing the AI Agent

The entire agent behavior is controlled by the **`AGENT_INSTRUCTIONS`** dictionary in [`modules/agent.py`](modules/agent.py):

```python
AGENT_INSTRUCTIONS = {
    "name": "ARIA",                          # Agent name
    "persona": "...",                        # Full personality description
    "tone": "...",                           # Response tone/style
    "specializations": [...],               # Academic domains
    "recommendation_strategy": "...",       # How to pick books
    "reading_plan": "...",                   # Reading plan format
    "library_policies": { ... },            # Borrow limits, fines, hours
    "faq_topics": [...],                     # Topics the agent handles
    "safety_rules": "...",                   # Content guardrails
    "conversation_style": "...",            # How to respond
    "external_resources": [...],            # URLs to recommend
}
```

**What you can customize:**
- Change the agent's name and personality (`name`, `persona`)
- Adjust recommendation logic (`recommendation_strategy`)
- Update library rules (`library_policies.max_books`, `fine_per_day`, etc.)
- Add academic specializations (`specializations`)
- Modify safety rules (`safety_rules`)
- Tune the Granite model parameters (`GENERATION_PARAMS` in `LibraryAgent`)

---

## 🌐 REST API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new student |
| POST | `/api/auth/login` | Login → returns JWT |
| GET | `/api/auth/me` | Get current user profile |
| PUT | `/api/auth/update-profile` | Update profile |

### Books
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/books?q=&department=&category=&available=` | Search books |
| GET | `/api/books/:id` | Get single book |
| GET | `/api/books/popular` | Most borrowed books |
| GET | `/api/books/recommend` | AI-personalized list (auth required) |

### Borrowing
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/borrow` | Borrow a book |
| POST | `/api/borrow/return/:id` | Return a book |
| POST | `/api/borrow/renew/:id` | Renew a book |
| GET | `/api/borrow/my-books` | Get my borrow history |

### Reservations
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/reserve` | Reserve a book |
| DELETE | `/api/reserve/cancel/:id` | Cancel reservation |
| GET | `/api/reserve/my-reservations` | Get my reservations |

### Dashboard & Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/stats` | User stats summary |
| POST | `/api/chat/start` | Start a new chat session |
| POST | `/api/chat/message` | Send message → AI response |
| GET | `/api/chat/history?session_token=` | Get chat history |
| DELETE | `/api/chat/clear?session_token=` | Clear chat history |

---

## 🚀 Deployment

### Option A — Render (Recommended, Free Tier)

1. Push the `library-agent/` folder to a GitHub repository
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Configure:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Python version:** 3.11
5. Add environment variables in Render dashboard (all keys from `.env`)
6. Click **Deploy**

### Option B — Railway

```bash
npm install -g @railway/cli
railway login
railway init
railway up
```
Add environment variables via the Railway dashboard.

### Option C — Heroku

```bash
# Create Procfile
echo "web: gunicorn app:app" > Procfile

heroku create smartlib-ai
heroku config:set IBM_API_KEY=your_key
heroku config:set WATSONX_PROJECT_ID=your_project_id
heroku config:set FLASK_SECRET_KEY=your_secret
heroku config:set JWT_SECRET_KEY=your_jwt_secret
git push heroku main
```

### Option D — IBM Cloud Code Engine

```bash
ibmcloud login
ibmcloud ce project create --name smartlib
ibmcloud ce application create \
  --name smartlib-ai \
  --image us.icr.io/your-namespace/smartlib-ai \
  --port 5000 \
  --env IBM_API_KEY=your_key \
  --env WATSONX_PROJECT_ID=your_project_id
```

### Option E — Docker

```dockerfile
# Dockerfile (create in library-agent/)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:5000", "--workers", "2"]
```

```bash
docker build -t smartlib-ai .
docker run -p 5000:5000 --env-file .env smartlib-ai
```

### Using MySQL in Production

Change `DATABASE_URL` in `.env`:
```env
DATABASE_URL=mysql+pymysql://username:password@host:3306/library_db
```

---

## 🔒 Security Notes

- Never commit `.env` to version control (it's in `.gitignore`)
- Use strong random values for `FLASK_SECRET_KEY` and `JWT_SECRET_KEY`
- In production, set `FLASK_ENV=production` and `FLASK_DEBUG=False`
- CORS is configured to allow all origins (`*`) — restrict to your domain in production
- Passwords are hashed with bcrypt (never stored in plain text)

---

## 📦 Dependencies

```
flask==3.0.3                  # Web framework
flask-sqlalchemy==3.1.1       # ORM
flask-jwt-extended==4.6.0     # JWT authentication
flask-cors==4.0.0             # CORS headers
python-dotenv==1.0.1          # .env file loading
ibm-watsonx-ai==1.1.2         # IBM Watsonx.ai SDK
requests==2.31.0              # HTTP client
bcrypt==4.1.3                 # Password hashing
PyMySQL==1.1.1                # MySQL driver (optional)
gunicorn==22.0.0              # Production WSGI server
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'Add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
Built with ❤️ using <strong>IBM Watsonx.ai</strong> · <strong>Flask</strong> · <strong>Bootstrap 5</strong>
</div>
