from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'quiz-secret-key-change-in-production-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'quiz.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ==================== MODELS ====================

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='student')  # admin or student
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    attempts = db.relationship('Attempt', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Quiz(db.Model):
    __tablename__ = 'quizzes'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, default=30)
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    questions = db.relationship('Question', backref='quiz', lazy=True, cascade='all, delete-orphan')
    attempts = db.relationship('Attempt', backref='quiz', lazy=True)


class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    option_d = db.Column(db.String(255), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)  # A, B, C, or D
    marks = db.Column(db.Integer, default=1)


class Attempt(db.Model):
    __tablename__ = 'attempts'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    score = db.Column(db.Integer, default=0)
    total_marks = db.Column(db.Integer, default=0)
    percentage = db.Column(db.Float, default=0.0)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    is_completed = db.Column(db.Boolean, default=False)

    answers = db.relationship('Answer', backref='attempt', lazy=True, cascade='all, delete-orphan')


class Answer(db.Model):
    __tablename__ = 'answers'
    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey('attempts.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    selected_option = db.Column(db.String(1))
    is_correct = db.Column(db.Boolean, default=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==================== ROUTES ====================

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('student_dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not username or not email or not password:
            flash('All fields are required!', 'danger')
            return redirect(url_for('register'))

        if password != confirm:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))

        user = User(username=username, email=email, role='student')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))
        
        flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ==================== ADMIN ROUTES ====================

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))
    
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).all()
    total_students = User.query.filter_by(role='student').count()
    total_attempts = Attempt.query.filter_by(is_completed=True).count()
    
    return render_template('admin/dashboard.html', 
                           quizzes=quizzes, 
                           total_students=total_students,
                           total_attempts=total_attempts)


@app.route('/admin/quiz/create', methods=['GET', 'POST'])
@login_required
def create_quiz():
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        duration = int(request.form.get('duration', 30))

        if not title:
            flash('Quiz title is required!', 'danger')
            return redirect(url_for('create_quiz'))

        quiz = Quiz(title=title, description=description, 
                    duration_minutes=duration, created_by=current_user.id)
        db.session.add(quiz)
        db.session.commit()

        flash('Quiz created! Now add questions.', 'success')
        return redirect(url_for('add_questions', quiz_id=quiz.id))

    return render_template('admin/create_quiz.html')


@app.route('/admin/quiz/<int:quiz_id>/questions', methods=['GET', 'POST'])
@login_required
def add_questions(quiz_id):
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    quiz = Quiz.query.get_or_404(quiz_id)

    if request.method == 'POST':
        question_text = request.form.get('question_text', '').strip()
        option_a = request.form.get('option_a', '').strip()
        option_b = request.form.get('option_b', '').strip()
        option_c = request.form.get('option_c', '').strip()
        option_d = request.form.get('option_d', '').strip()
        correct = request.form.get('correct_option', '').upper()
        marks = int(request.form.get('marks', 1))

        if not all([question_text, option_a, option_b, option_c, option_d, correct]):
            flash('All fields are required!', 'danger')
            return redirect(url_for('add_questions', quiz_id=quiz_id))

        if correct not in ['A', 'B', 'C', 'D']:
            flash('Correct option must be A, B, C or D!', 'danger')
            return redirect(url_for('add_questions', quiz_id=quiz_id))

        question = Question(
            quiz_id=quiz_id,
            question_text=question_text,
            option_a=option_a,
            option_b=option_b,
            option_c=option_c,
            option_d=option_d,
            correct_option=correct,
            marks=marks
        )
        db.session.add(question)
        db.session.commit()

        flash('Question added successfully!', 'success')
        return redirect(url_for('add_questions', quiz_id=quiz_id))

    questions = Question.query.filter_by(quiz_id=quiz_id).all()
    return render_template('admin/add_questions.html', quiz=quiz, questions=questions)


@app.route('/admin/quiz/<int:quiz_id>/toggle')
@login_required
def toggle_quiz(quiz_id):
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    quiz = Quiz.query.get_or_404(quiz_id)
    quiz.is_active = not quiz.is_active
    db.session.commit()
    status = 'activated' if quiz.is_active else 'deactivated'
    flash(f'Quiz {status} successfully!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/quiz/<int:quiz_id>/delete')
@login_required
def delete_quiz(quiz_id):
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    quiz = Quiz.query.get_or_404(quiz_id)
    db.session.delete(quiz)
    db.session.commit()
    flash('Quiz deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/results')
@login_required
def admin_results():
    if current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    attempts = Attempt.query.filter_by(is_completed=True).order_by(Attempt.completed_at.desc()).all()
    return render_template('admin/results.html', attempts=attempts)


# ==================== STUDENT ROUTES ====================

@app.route('/student')
@login_required
def student_dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))

    quizzes = Quiz.query.filter_by(is_active=True).order_by(Quiz.created_at.desc()).all()
    my_attempts = Attempt.query.filter_by(user_id=current_user.id, is_completed=True).all()
    
    return render_template('student/dashboard.html', quizzes=quizzes, my_attempts=my_attempts)


@app.route('/quiz/<int:quiz_id>/start')
@login_required
def start_quiz(quiz_id):
    if current_user.role == 'admin':
        flash('Admins cannot take quizzes!', 'warning')
        return redirect(url_for('admin_dashboard'))

    quiz = Quiz.query.get_or_404(quiz_id)
    if not quiz.is_active:
        flash('This quiz is not active!', 'danger')
        return redirect(url_for('student_dashboard'))

    questions = Question.query.filter_by(quiz_id=quiz_id).all()
    if not questions:
        flash('This quiz has no questions yet!', 'warning')
        return redirect(url_for('student_dashboard'))

    # Check if already attempted
    existing = Attempt.query.filter_by(user_id=current_user.id, quiz_id=quiz_id, is_completed=True).first()
    if existing:
        flash('You have already completed this quiz!', 'info')
        return redirect(url_for('view_result', attempt_id=existing.id))

    # Create new attempt
    attempt = Attempt(user_id=current_user.id, quiz_id=quiz_id)
    db.session.add(attempt)
    db.session.commit()

    return render_template('student/take_quiz.html', quiz=quiz, questions=questions, attempt=attempt)


@app.route('/quiz/submit/<int:attempt_id>', methods=['POST'])
@login_required
def submit_quiz(attempt_id):
    attempt = Attempt.query.get_or_404(attempt_id)
    
    if attempt.user_id != current_user.id:
        flash('Access denied!', 'danger')
        return redirect(url_for('student_dashboard'))

    if attempt.is_completed:
        flash('Quiz already submitted!', 'info')
        return redirect(url_for('view_result', attempt_id=attempt_id))

    questions = Question.query.filter_by(quiz_id=attempt.quiz_id).all()
    score = 0
    total_marks = 0

    for q in questions:
        total_marks += q.marks
        selected = request.form.get(f'question_{q.id}', '')
        is_correct = (selected.upper() == q.correct_option.upper()) if selected else False
        
        if is_correct:
            score += q.marks

        answer = Answer(
            attempt_id=attempt.id,
            question_id=q.id,
            selected_option=selected.upper() if selected else None,
            is_correct=is_correct
        )
        db.session.add(answer)

    attempt.score = score
    attempt.total_marks = total_marks
    attempt.percentage = round((score / total_marks) * 100, 2) if total_marks > 0 else 0
    attempt.completed_at = datetime.utcnow()
    attempt.is_completed = True
    db.session.commit()

    flash(f'Quiz submitted! Your score: {score}/{total_marks}', 'success')
    return redirect(url_for('view_result', attempt_id=attempt.id))


@app.route('/result/<int:attempt_id>')
@login_required
def view_result(attempt_id):
    attempt = Attempt.query.get_or_404(attempt_id)
    
    if attempt.user_id != current_user.id and current_user.role != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('index'))

    answers = Answer.query.filter_by(attempt_id=attempt_id).all()
    questions = {q.id: q for q in Question.query.filter_by(quiz_id=attempt.quiz_id).all()}
    
    return render_template('student/result.html', attempt=attempt, answers=answers, questions=questions)


# ==================== INIT DB ====================

def init_db():
    with app.app_context():
        # database will be created in project root
        db.create_all()

        # Create default admin if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='admin@quiz.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)

            # Sample student
            student = User(username='student', email='student@quiz.com', role='student')
            student.set_password('student123')
            db.session.add(student)

            # Sample Quiz
            quiz = Quiz(
                title='Python Basics Quiz',
                description='Test your knowledge of Python fundamentals',
                duration_minutes=15,
                created_by=1,
                is_active=True
            )
            db.session.add(quiz)
            db.session.flush()

            questions_data = [
                {
                    'text': 'What is the output of print(2 ** 3)?',
                    'a': '6', 'b': '8', 'c': '9', 'd': '5',
                    'correct': 'B'
                },
                {
                    'text': 'Which keyword is used to define a function in Python?',
                    'a': 'func', 'b': 'define', 'c': 'def', 'd': 'function',
                    'correct': 'C'
                },
                {
                    'text': 'What data type is the result of: type([])?',
                    'a': 'list', 'b': 'tuple', 'c': 'dict', 'd': 'set',
                    'correct': 'A'
                },
                {
                    'text': 'Which of the following is immutable?',
                    'a': 'list', 'b': 'dict', 'c': 'set', 'd': 'tuple',
                    'correct': 'D'
                },
                {
                    'text': 'What does len("Hello") return?',
                    'a': '4', 'b': '5', 'c': '6', 'd': 'Error',
                    'correct': 'B'
                },
            ]

            for q in questions_data:
                question = Question(
                    quiz_id=quiz.id,
                    question_text=q['text'],
                    option_a=q['a'],
                    option_b=q['b'],
                    option_c=q['c'],
                    option_d=q['d'],
                    correct_option=q['correct'],
                    marks=1
                )
                db.session.add(question)

            # Second Quiz - SQL
            quiz2 = Quiz(
                title='SQL Fundamentals',
                description='Basic SQL queries and concepts',
                duration_minutes=20,
                created_by=1,
                is_active=True
            )
            db.session.add(quiz2)
            db.session.flush()

            sql_questions = [
                {
                    'text': 'Which SQL statement is used to extract data from a database?',
                    'a': 'GET', 'b': 'EXTRACT', 'c': 'SELECT', 'd': 'OPEN',
                    'correct': 'C'
                },
                {
                    'text': 'Which clause is used to filter records?',
                    'a': 'WHERE', 'b': 'ORDER BY', 'c': 'GROUP BY', 'd': 'HAVING',
                    'correct': 'A'
                },
                {
                    'text': 'What does the JOIN clause do?',
                    'a': 'Deletes tables', 'b': 'Combines rows from two or more tables', 
                    'c': 'Creates a new table', 'd': 'Updates records',
                    'correct': 'B'
                },
                {
                    'text': 'Which keyword is used to sort the result-set?',
                    'a': 'SORT', 'b': 'ORDER', 'c': 'ORDER BY', 'd': 'SORT BY',
                    'correct': 'C'
                },
                {
                    'text': 'What is the correct way to select all columns from a table named "users"?',
                    'a': 'SELECT * FROM users', 'b': 'SELECT all FROM users', 
                    'c': 'GET * FROM users', 'd': 'SELECT users',
                    'correct': 'A'
                },
            ]

            for q in sql_questions:
                question = Question(
                    quiz_id=quiz2.id,
                    question_text=q['text'],
                    option_a=q['a'],
                    option_b=q['b'],
                    option_c=q['c'],
                    option_d=q['d'],
                    correct_option=q['correct'],
                    marks=1
                )
                db.session.add(question)

            db.session.commit()
            print("✅ Database initialized with sample data!")
            print("   Admin  → username: admin  | password: admin123")
            print("   Student → username: student | password: student123")


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
