import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

# 1. НАСТРОЙКА ПРИЛОЖЕНИЯ
app = Flask(__name__)
app.config['SECRET_KEY'] = 'my-super-secret-key' # Ключ для защиты сессий
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite' # Путь к файлу базы данных
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 2. ИНИЦИАЛИЗАЦИЯ БАЗЫ И АВТОРИЗАЦИИ
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.login_view = 'login' # Куда перенаправлять неавторизованных пользователей
login_manager.init_app(app)

# 3. МОДЕЛИ ДАННЫХ (ТАБЛИЦЫ)
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    # Связь: один пользователь может иметь много заметок
    notes = db.relationship('Note', backref='author', lazy=True)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(500), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 4. МАРШРУТЫ (ROUTES)

# Главная страница (список заметок)
@app.route('/')
@login_required
def index():
    # Получаем все заметки текущего пользователя
    user_notes = Note.query.filter_by(user_id=current_user.id).all()
    return render_template('index.html', notes=user_notes)

# Регистрация
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Проверяем, нет ли уже такого пользователя
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Пользователь с таким именем уже существует!')
            return redirect(url_for('register'))
        
        # Создаем нового пользователя с хешированным паролем
        new_user = User(
            username=username, 
            password=generate_password_hash(password) # Без метода sha256, чтобы не было ошибок
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Регистрация прошла успешно! Теперь войдите.')
        return redirect(url_for('login'))
        
    return render_template('register.html')

# Вход в систему
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        # Проверяем пароль
        if not user or not check_password_hash(user.password, password):
            flash('Неверный логин или пароль!')
            return redirect(url_for('login'))
        
        login_user(user)
        return redirect(url_for('index'))
        
    return render_template('login.html')

# Выход
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Создание заметки
@app.route('/add_note', methods=['POST'])
@login_required
def add_note():
    content = request.form.get('content')
    if content:
        new_note = Note(content=content, author=current_user)
        db.session.add(new_note)
        db.session.commit()
    return redirect(url_for('index'))

#Удаление заметки
@app.route('/delete_note/<int:note_id>')
@login_required
def delete_note(note_id):
    # Находим заметку в базе данных по ID
    note = Note.query.get_or_404(note_id)
    
    # Проверка безопасности: может ли текущий пользователь удалить эту заметку?
    if note.user_id != current_user.id:
        flash('У вас нет прав для удаления этой заметки!')
        return redirect(url_for('index'))
    
    db.session.delete(note)
    db.session.commit()
    return redirect(url_for('index'))

# 5. ЗАПУСК
if __name__ == '__main__':
    # Автоматическое создание базы данных перед запуском
    with app.app_context():
        db.create_all()
    app.run(debug=True)