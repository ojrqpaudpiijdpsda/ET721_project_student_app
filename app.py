# ============================================================
# blogapp.py
# ============================================================

from flask import Flask, render_template, redirect, url_for, request
from flask_sqlalchemy import SQLAlchemy

import mysql.connector

blog_app = Flask(__name__)

# database connection
def get_blog_db_connection():
    return mysql.connector.connect(
        host = "127.0.0.1",
        user = 'flaskuser',
        password = 'password123',
        database = "blogDB"
    )


@blog_app.route('/')
def blog_index():
    return render_template('blogsindex.html')

# Display blogs
@blog_app.route('/blogs')
def blogs():
    try:
        connection = get_blog_db_connection()
        try:
            cursor = connection.cursor()
            try:
                cursor.execute("SELECT blog.id, users.username, blog.title, blog.content, blog.created_at FROM blog JOIN users ON blog.user_id = users.userid")

                # get all the data and store them in 'data'
                data = cursor.fetchall()
            finally:
                cursor.close()
        finally:
            connection.close()
    except mysql.connector.Error:
        return "Database unavailable", 503

    return render_template('blogs.html', blogs = data)

@blog_app.route('/add_blog', methods =['GET', 'POST'])
def add_blog():
    username = request.form['username']
    email = request.form['email']
    title = request.form['title']
    content = request.form['content']

    connection = get_blog_db_connection()
    try:
        cursor = connection.cursor()
        try:
            # insert into table users
            cursor.execute("INSERT INTO users(username, email) VALUES(%s, %s)", (username,email))
            
            connection.commit()

            # store the id of the last row that was inserted into the database
            user_id = cursor.lastrowid

            # insert data into table blog
            cursor.execute("INSERT INTO blog(user_id, title, content) VALUES(%s, %s, %s)", (user_id, title, content))
            connection.commit()
        finally:
            cursor.close()
    finally:
        connection.close()


    return redirect(url_for('blogs'))

# ============================================================
# loginapp.py
# ============================================================

import os
from functools import wraps

import mysql.connector
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

login_app = Flask(__name__)

login_app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")

db_config = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "user": os.getenv("DB_USER", "flaskuser"),
    "password": os.getenv("DB_PASSWORD", "password123"),
    "database": os.getenv("DB_NAME", "flask_auth"),
}


def get_login_db_connection():
    return mysql.connector.connect(**db_config)


@login_app.route('/')
def home():
    return redirect(url_for('login'))


@login_app.route('/login', methods = ['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not email or not password:
            flash("Email and password are required.")
            return render_template("login.html")

        try:
            conn = get_login_db_connection()
        except mysql.connector.Error:
            flash("Database unavailable. Please try again later.")
            return render_template("login.html")

        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            if user and check_password_hash(user["password"], password):
                session["username"] = user["username"]
                return redirect(url_for("dashboard"))

            flash("Invalid email or password.")
        finally:
            cursor.close()
            conn.close()

    return render_template("login.html")


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


@login_app.route('/dashboard')
@login_required
def dashboard():
    return render_template("dashboard.html", username=session["username"])

@login_app.route('/signup', methods = ['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not username or not email or len(password) < 6:
            flash("Username, email, and a 6-character password are required.")
            return render_template("signup.html")

        hashed_password = generate_password_hash(password)

        try:
            conn = get_login_db_connection()
        except mysql.connector.Error:
            flash("Database unavailable. Please try again later.")
            return render_template("signup.html")

        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, hashed_password))
            conn.commit()
            flash("Account created successfully!")
            return redirect(url_for('login'))
        except mysql.connector.Error:
            flash("Error creating account.")
            conn.rollback()
        finally:
            cursor.close()
            conn.close()
    return render_template('signup.html')

@login_app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ============================================================
# todoapp.py
# ============================================================

from flask import Flask, render_template,request, jsonify
import mysql.connector



todo_app = Flask(__name__)

todo_app.config['MYSQL_HOST'] = 'localhost'
todo_app.config['MYSQL_USER'] = 'flaskuser'
todo_app.config['MYSQL_PASSWORD'] = 'password123'
todo_app.config['MYSQL_DB'] = 'todo_db'

def get_todo_db_connection():
    return mysql.connector.connect(
        host = todo_app.config['MYSQL_HOST'],
        user = todo_app.config['MYSQL_USER'],
        password = todo_app.config['MYSQL_PASSWORD'],
        database = todo_app.config['MYSQL_DB'],
    )

@todo_app.route('/')
def todo_index():
    return render_template('todoindex.html')

# -------------------------
# Get All Tasks
# -------------------------
@todo_app.route("/get_tasks", methods=["GET"])
def get_tasks():
    try:
        connection = get_todo_db_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM tasks")
                tasks = cursor.fetchall()
            return jsonify(tasks)
        finally:
            connection.close()
    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 503

# -------------------------
# Add New Task
# -------------------------
@todo_app.route("/add_task", methods=["POST"])
def add_task():
    data = request.get_json()
    task = data.get("task")
    if task:
        try:
            connection = get_todo_db_connection()
            try:
                cursor = connection.cursor()
                cursor.execute( "INSERT INTO tasks (task) VALUES (%s)", (task,))
                connection.commit()
                cursor.close()
                return jsonify({"status": "success"})
            finally:
                connection.close()
        except mysql.connector.Error as e:
            return jsonify({"error": str(e)}), 503
    return jsonify({"status": "error"})

@todo_app.route("/delete_task", methods=["POST"])
def delete_task():
    data = request.get_json()
    task_id = data.get("id")
    try:
        connection = get_todo_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM tasks WHERE id = %s",
                (task_id,)
            )
            connection.commit()
            cursor.close()
            return jsonify({"status": "deleted"})
        finally:
            connection.close()
    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 503

@todo_app.route("/update_task", methods=["PUT"])
def update_task():
    data = request.get_json()
    task_id = data.get("id")
    task = data.get("task")
    if task:
        connection = get_todo_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE tasks SET task = %s WHERE id = %s",
                (task, task_id)
            )
            connection.commit()
            cursor.close()
            return jsonify({"status": "success"})
        finally:
            connection.close()
    return jsonify({"status": "error"})


# ============================================================
# imageuploaderapp.py
# ============================================================

import os
import uuid
from flask import Flask, render_template, request, jsonify
import mysql.connector
from werkzeug.utils import secure_filename

image_app = Flask(__name__)
image_app.config['UPLOAD_FOLDER'] = os.path.join(image_app.root_path, 'static', 'uploads')
image_app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
os.makedirs(image_app.config['UPLOAD_FOLDER'], exist_ok=True)
allowed_extensions = {'png','jpg','jpeg','gif'}
db_config = {
    'host': os.getenv('IMAGE_DB_HOST', os.getenv('DB_HOST', '127.0.0.1')),
    'user': os.getenv('IMAGE_DB_USER', os.getenv('DB_USER', 'flaskuser')),
    'password': os.getenv('IMAGE_DB_PASSWORD', os.getenv('DB_PASSWORD', 'password123')),
    'database': os.getenv('IMAGE_DB_NAME', 'image_app')
}

def get_image_db_connection():
    return mysql.connector.connect(**db_config)

def ensure_image_table():
    server_config = db_config.copy()
    database_name = server_config.pop('database')

    try:
        connection = mysql.connector.connect(**server_config)
    except mysql.connector.Error:
        connection = mysql.connector.connect(**{**server_config, 'database': database_name})

    try:
        cursor = connection.cursor()
        try:
            cursor.execute("CREATE DATABASE IF NOT EXISTS `%s`" % database_name.replace('`', ''))
            connection.commit()
            cursor.execute("USE `%s`" % database_name.replace('`', ''))
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS images (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    filename VARCHAR(255) NOT NULL,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            connection.commit()
        finally:
            cursor.close()
    finally:
        connection.close()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in allowed_extensions

def valid_image_signature(file):
    signature = file.stream.read(12)
    file.stream.seek(0)

    png = signature.startswith(b'\x89PNG\r\n\x1a\n')
    jpg = signature.startswith(b'\xff\xd8\xff')
    gif = signature.startswith((b'GIF87a', b'GIF89a'))
    return png or jpg or gif

@image_app.route('/')
def image_index():
    try:
        ensure_image_table()
        conn = get_image_db_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute('select * from images order by uploaded_at desc')
                images = cursor.fetchall()
            finally:
                cursor.close()
        finally:
            conn.close()
    except mysql.connector.Error:
        return "Database unavailable", 503

    return render_template('imgupaloderindex.html', images = images)

@image_app.route('/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No file found'}), 400

    file = request.files['image']

    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type!'}), 400

    if not valid_image_signature(file):
        return jsonify({'error': 'The uploaded file is not a valid PNG, JPG, or GIF image'}), 400

    extension = file.filename.rsplit('.', 1)[1].lower()
    original_name = secure_filename(file.filename)
    stem = os.path.splitext(original_name)[0] or 'image'
    filename = f'{stem}-{uuid.uuid4().hex}.{extension}'
    filepath = os.path.join(image_app.config['UPLOAD_FOLDER'], filename)

    try:
        ensure_image_table()
        conn = get_image_db_connection()
    except mysql.connector.Error as e:
        image_app.logger.exception('Image database unavailable')
        return jsonify({'error': 'Database unavailable'}), 503

    cursor = None
    try:
        cursor = conn.cursor()
        file.save(filepath)
        cursor.execute('INSERT INTO images(filename) values(%s)', (filename,))
        conn.commit()
        return jsonify({'message' : 'Image uploaded successfully'})
    except Exception:
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.rollback()
        image_app.logger.exception('Image upload failed')
        return jsonify({'error': 'Image upload failed'}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

@image_app.route('/delete/<int:id>', methods=['DELETE'])
def delete_image(id):
    try:
        ensure_image_table()
        conn = get_image_db_connection()
    except mysql.connector.Error:
        image_app.logger.exception('Image database unavailable')
        return jsonify({'error': 'Database unavailable'}), 503

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT filename FROM images WHERE id = %s', (id,))
        image = cursor.fetchone()

        if image is None:
            return jsonify({'error': 'Image not found'}), 404

        cursor.execute('DELETE FROM images WHERE id = %s', (id,))
        conn.commit()

        filepath = os.path.join(image_app.config['UPLOAD_FOLDER'], image['filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception:
        conn.rollback()
        image_app.logger.exception('Image deletion failed')
        return jsonify({'error': 'Image deletion failed'}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

    return jsonify({'message': 'Image deleted successfully'})

@image_app.errorhandler(413)
def request_too_large(error):
    return jsonify({'error': 'Image exceeds the 16 MB upload limit'}), 413

from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.serving import run_simple

fallback_app = Flask(__name__)
app = DispatcherMiddleware(fallback_app, {
    '/blog': blog_app,
    '/auth': login_app,
    '/todo': todo_app,
    '/image': image_app,
})

@fallback_app.route('/')
def home():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Student Learning Hub</title>
        <link rel="stylesheet" href="/static/todo_style.css">
    </head>
    <body>
        <main class="main_container">
            <h1 class="title">Student Learning Hub</h1>
            <ul>
                <li><a href='/auth/login'>Login</a></li>
                <li><a href='/todo/'>Todo</a></li>
                <li><a href='/blog/'>Blog</a></li>
                <li><a href='/image/'>Image uploader</a></li>
            </ul>
        </main>
    </body>
    </html>
    """

if __name__ =='__main__':
    run_simple(
        '127.0.0.1',
        5000,
        app,
        use_reloader=os.getenv('FLASK_DEBUG', '0') == '1'
    )
