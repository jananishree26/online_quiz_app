# 📝 Online Quiz Management System

A complete full-stack **Online Quiz Application** built with **Python Flask**, **SQLite**, and **Bootstrap 5**.

Perfect for resume / portfolio / GitHub projects showcasing **SQL**, backend logic, and frontend skills.

---

## ✨ Features

### Admin
- Secure login
- Create / Edit / Delete Quizzes
- Add Multiple Choice Questions (4 options)
- Activate / Deactivate quizzes
- View all student results & scores

### Student
- Register & Login
- View available quizzes
- Take timed quizzes
- Instant scoring & detailed result review
- Track past performance

### Technical Highlights
- Role-based access control (Admin / Student)
- Password hashing (Werkzeug)
- Session management (Flask-Login)
- Relational SQL database with foreign keys
- Clean responsive UI (Bootstrap 5)
- Sample data included (Python + SQL quizzes)

---

## 🛠️ Tech Stack

| Layer       | Technology              |
|-------------|-------------------------|
| Backend     | Python 3 + Flask        |
| Database    | SQLite (SQL)            |
| ORM         | Flask-SQLAlchemy        |
| Auth        | Flask-Login + Werkzeug  |
| Frontend    | HTML5, Bootstrap 5, JS  |
| Templating  | Jinja2                  |

---

## 📊 Database Schema (SQL)

```sql
-- Users
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(20) DEFAULT 'student',
    created_at DATETIME
);

-- Quizzes
CREATE TABLE quizzes (
    id INTEGER PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    duration_minutes INTEGER DEFAULT 30,
    is_active BOOLEAN DEFAULT 1,
    created_by INTEGER REFERENCES users(id),
    created_at DATETIME
);

-- Questions
CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    quiz_id INTEGER REFERENCES quizzes(id),
    question_text TEXT NOT NULL,
    option_a VARCHAR(255) NOT NULL,
    option_b VARCHAR(255) NOT NULL,
    option_c VARCHAR(255) NOT NULL,
    option_d VARCHAR(255) NOT NULL,
    correct_option VARCHAR(1) NOT NULL,
    marks INTEGER DEFAULT 1
);

-- Attempts
CREATE TABLE attempts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    quiz_id INTEGER REFERENCES quizzes(id),
    score INTEGER DEFAULT 0,
    total_marks INTEGER DEFAULT 0,
    percentage FLOAT DEFAULT 0,
    started_at DATETIME,
    completed_at DATETIME,
    is_completed BOOLEAN DEFAULT 0
);

-- Answers
CREATE TABLE answers (
    id INTEGER PRIMARY KEY,
    attempt_id INTEGER REFERENCES attempts(id),
    question_id INTEGER REFERENCES questions(id),
    selected_option VARCHAR(1),
    is_correct BOOLEAN DEFAULT 0
);
```

---

## 🚀 How to Run

### 1. Clone / Extract the project
```bash
cd online-quiz-system
```

### 2. Create virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

### 5. Open in browser
```
http://127.0.0.1:5000
```

---

## 🔑 Demo Credentials

| Role    | Username  | Password    |
|---------|-----------|-------------|
| Admin   | `admin`   | `admin123`  |
| Student | `student` | `student123`|

---

## 📁 Project Structure

```
online-quiz-system/
├── app.py                  # Main Flask application + Models + Routes
├── requirements.txt
├── README.md
├── database/
│   └── quiz.db             # SQLite database (auto-created)
├── static/
│   └── css/
│       └── style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── admin/
    │   ├── dashboard.html
    │   ├── create_quiz.html
    │   ├── add_questions.html
    │   └── results.html
    └── student/
        ├── dashboard.html
        ├── take_quiz.html
        └── result.html
```

---

## 📌 Resume Points You Can Add

- Developed a full-stack Online Quiz Management System using **Python Flask** and **SQLite**
- Designed normalized **SQL schema** with relationships between Users, Quizzes, Questions, Attempts & Answers
- Implemented **role-based authentication** (Admin / Student) with secure password hashing
- Built responsive UI using Bootstrap 5 for quiz creation, taking tests, and result analysis
- Features include real-time scoring, detailed answer review, and admin result dashboard

---

## 📄 License

This project is open source and free to use for educational / portfolio purposes.
