# DoubtBoard 🎓
### AI-Powered Classroom Doubt Management & Self-Study Platform

DoubtBoard is an AI-powered educational platform designed to make classroom learning more interactive, collaborative, and effective. It allows students to anonymously submit doubts during lectures, interact with questions submitted by classmates, and receive AI-generated explanations. Teachers can manage classroom sessions, review doubts, approve AI explanations, conduct quizzes, and track student understanding. The platform also provides a dedicated self-study mode where students can ask questions or upload PDFs to receive AI-assisted learning support.

## ✨ Key Features

### 👨‍🏫 Teacher Mode
- Create and manage classroom sessions.
- Generate QR codes for students to join sessions.
- Automatically rotating QR codes with controlled joining time.
- View and manage student doubts.
- Review and approve AI-generated explanations.
- Identify the most important doubts through student voting.
- Conduct interactive quizzes.
- View quiz results and classroom understanding.
- Mark doubts as solved or carry them forward.
- Generate PDF notes for students.

### 👨‍🎓 Student Mode
- Join classroom sessions through QR codes.
- Submit doubts anonymously.
- Submit up to three doubts per student.
- Vote for doubts using the "Me Too" feature.
- View popular and grouped doubts.
- Access teacher-approved explanations.
- Participate in classroom quizzes.
- Check whether a topic is understood.

### 🤖 AI-Powered Self-Study Mode
- Ask questions and receive AI-generated explanations.
- Upload PDF documents for learning assistance.
- Get structured theoretical explanations.
- Receive step-by-step solutions.
- Generate relevant diagrams and visual learning content.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming |
| Flask | Backend framework |
| HTML, CSS, JavaScript | Frontend |
| Sentence Transformers | Semantic similarity and doubt grouping |
| Groq API | AI-generated explanations |
| Chart.js | Data visualization |
| JSON | Lightweight data storage |

## 📁 Project Structure

```text
DoubtBoard/
│
├── app.py
├── ai.py
├── data.json
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── static/
│   └── style.css
│
└── templates/
    ├── base.html
    ├── home.html
    ├── teacher.html
    ├── student.html
    ├── notes.html
    ├── study.html
    └── _js.html
```

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/Aditya-Dandagvhal/DoubtBoard.git
cd DoubtBoard
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Add your credentials:

```env
GROQ_API_KEY=your_groq_api_key
SECRET_KEY=your_secret_key
```

Get your Groq API key from:
https://console.groq.com/keys

Never upload your actual `.env` file or API keys to GitHub.

### 6. Run the application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## 🎯 Project Objective

The main objective of DoubtBoard is to reduce hesitation in classroom participation, encourage collaborative learning, and help teachers understand students' learning difficulties. By combining AI-powered assistance with classroom interaction, DoubtBoard aims to create a more engaging and student-friendly learning environment.

## 🔮 Future Enhancements

- Enhanced student learning analytics.
- Personalized revision recommendations.
- Improved classroom performance reports.
- Additional interactive learning tools.

## 👨‍💻 Developer

**Aditya Dandagvhal**

GitHub: https://github.com/Aditya-Dandagvhal

---

⭐ If you find this project interesting, consider giving the repository a star!
