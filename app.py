import os
import uuid
from functools import wraps
from urllib.parse import urlsplit

import mysql.connector
from flask import (
    Blueprint,
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"

blog_bp = Blueprint("blog", __name__)
auth_bp = Blueprint("auth", __name__)
todo_bp = Blueprint("todo", __name__)
image_bp = Blueprint("image", __name__)

# database connection
blog_db_config = {
    "host": os.getenv("BLOG_DB_HOST", os.getenv("DB_HOST", "127.0.0.1")),
    "user": os.getenv("BLOG_DB_USER", os.getenv("DB_USER", "flaskuser")),
    "password": os.getenv("BLOG_DB_PASSWORD", os.getenv("DB_PASSWORD", "password123")),
    "database": os.getenv("BLOG_DB_NAME", "blogDB"),
}


def get_blog_db_connection():
    return mysql.connector.connect(**blog_db_config)


@blog_bp.route('/')
def blog_index():
    return render_template('blogsindex.html')

# Display blogs
@blog_bp.route('/blogs')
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
        app.logger.exception("Blog database query failed")
        return "Database unavailable", 503

    return render_template('blogs.html', blogs = data)

@blog_bp.route('/add_blog', methods=['POST'])
def add_blog():
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    if not title or not content:
        flash("A post title and message are required.")
        return redirect("/blog/")

    try:
        connection = get_blog_db_connection()
    except mysql.connector.Error:
        app.logger.exception("Blog database unavailable")
        flash("The blog is temporarily unavailable.")
        return redirect("/blog/")
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO users(username, email) VALUES(%s, %s) "
                "ON DUPLICATE KEY UPDATE userid = LAST_INSERT_ID(userid)",
                (session["username"], session["email"]),
            )
            user_id = cursor.lastrowid
            cursor.execute("INSERT INTO blog(user_id, title, content) VALUES(%s, %s, %s)", (user_id, title, content))
            connection.commit()
        except mysql.connector.Error:
            connection.rollback()
            app.logger.exception("Blog post creation failed")
            flash("Your post could not be published. Please try again.")
            return redirect("/blog/")
        finally:
            cursor.close()
    finally:
        connection.close()


    return redirect(url_for('blog.blogs'))

auth_db_config = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "user": os.getenv("DB_USER", "flaskuser"),
    "password": os.getenv("DB_PASSWORD", "password123"),
    "database": os.getenv("DB_NAME", "flask_auth"),
}


def get_login_db_connection():
    return mysql.connector.connect(**auth_db_config)


@auth_bp.route('/')
def home():
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods = ['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not email or not password:
            flash("Email and password are required.")
            return render_template("login.html", next=request.args.get("next", ""))

        try:
            conn = get_login_db_connection()
        except mysql.connector.Error:
            app.logger.exception("Authentication database unavailable")
            flash("Database unavailable. Please try again later.")
            return render_template("login.html", next=request.args.get("next", ""))

        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            if user and check_password_hash(user["password"], password):
                user_id = user.get("userid", user.get("id"))
                if not isinstance(user_id, int) or user_id < 1:
                    app.logger.error("Auth user table needs an integer userid or id column")
                    flash("Account data is unavailable. Please contact the administrator.")
                    return render_template("login.html", next=request.args.get("next", "")), 503

                session.clear()
                session["username"] = user["username"]
                session["email"] = user["email"]
                session["userid"] = user_id
                next_url = request.form.get("next") or request.args.get("next", "")
                parsed_next_url = urlsplit(next_url)
                if (
                    next_url.startswith("/")
                    and not next_url.startswith("//")
                    and not parsed_next_url.netloc
                    and not parsed_next_url.scheme
                    and "\\" not in next_url
                ):
                    return redirect(next_url)
                return redirect(url_for("auth.dashboard"))

            flash("Invalid email or password.")
        except mysql.connector.Error:
            app.logger.exception("Authentication query failed")
            flash("Database unavailable. Please try again later.")
            return render_template("login.html", next=request.args.get("next", "")), 503
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

    return render_template("login.html", next=request.args.get("next", ""))


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("userid"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template("dashboard.html", username=session["username"])

@auth_bp.route('/signup', methods = ['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not username or not email or len(password) < 6:
            flash("Username, email, and a 6-character password are required.")
            return render_template("signup.html", next=request.args.get("next", ""))

        hashed_password = generate_password_hash(password)

        try:
            conn = get_login_db_connection()
        except mysql.connector.Error:
            app.logger.exception("Authentication database unavailable")
            flash("Database unavailable. Please try again later.")
            return render_template("signup.html", next=request.args.get("next", ""))

        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, hashed_password))
            conn.commit()
            flash("Account created successfully!")
            return redirect(url_for('auth.login', next=request.form.get("next", "")))
        except mysql.connector.Error:
            app.logger.exception("Account creation failed")
            flash("Error creating account.")
            conn.rollback()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
    return render_template('signup.html', next=request.args.get("next", ""))

@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('auth.login'))


todo_db_config = {
    "host": os.getenv("TODO_DB_HOST", os.getenv("DB_HOST", "127.0.0.1")),
    "user": os.getenv("TODO_DB_USER", os.getenv("DB_USER", "flaskuser")),
    "password": os.getenv("TODO_DB_PASSWORD", os.getenv("DB_PASSWORD", "password123")),
    "database": os.getenv("TODO_DB_NAME", "todo_db"),
}

def get_todo_db_connection():
    return mysql.connector.connect(**todo_db_config)

@todo_bp.route('/')
def todo_index():
    return render_template('todoindex.html')

# -------------------------
# Get All Tasks
# -------------------------
@todo_bp.route("/get_tasks", methods=["GET"])
def get_tasks():
    connection = None
    cursor = None
    try:
        connection = get_todo_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, task FROM tasks WHERE user_id = %s ORDER BY id",
            (session["userid"],),
        )
        return jsonify(cursor.fetchall())
    except mysql.connector.Error:
        app.logger.exception("Task database query failed")
        return jsonify({"error": "Tasks are temporarily unavailable"}), 503
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

# -------------------------
# Add New Task
# -------------------------
@todo_bp.route("/add_task", methods=["POST"])
def add_task():
    data = request.get_json(silent=True)
    task = data.get("task") if isinstance(data, dict) else None
    if not isinstance(task, str) or not task.strip() or len(task.strip()) > 255:
        return jsonify({"error": "Task must be between 1 and 255 characters"}), 400

    connection = None
    cursor = None
    try:
        connection = get_todo_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO tasks (task, user_id) VALUES (%s, %s)",
            (task.strip(), session["userid"]),
        )
        connection.commit()
        return jsonify({"status": "success"}), 201
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Task creation failed")
        return jsonify({"error": "Unable to save the task"}), 503
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

@todo_bp.route("/delete_task", methods=["POST"])
def delete_task():
    data = request.get_json(silent=True)
    task_id = data.get("id") if isinstance(data, dict) else None
    if not isinstance(task_id, int) or isinstance(task_id, bool) or task_id < 1:
        return jsonify({"error": "A valid task id is required"}), 400

    connection = None
    cursor = None
    try:
        connection = get_todo_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM tasks WHERE id = %s AND user_id = %s",
            (task_id, session["userid"]),
        )
        if cursor.rowcount == 0:
            return jsonify({"error": "Task not found"}), 404
        connection.commit()
        return jsonify({"status": "deleted"})
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Task deletion failed")
        return jsonify({"error": "Unable to delete the task"}), 503
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

@todo_bp.route("/update_task", methods=["PUT"])
def update_task():
    data = request.get_json(silent=True)
    task_id = data.get("id") if isinstance(data, dict) else None
    task = data.get("task") if isinstance(data, dict) else None
    if not isinstance(task_id, int) or isinstance(task_id, bool) or task_id < 1:
        return jsonify({"error": "A valid task id is required"}), 400
    if not isinstance(task, str) or not task.strip() or len(task.strip()) > 255:
        return jsonify({"error": "Task must be between 1 and 255 characters"}), 400

    connection = None
    cursor = None
    try:
        connection = get_todo_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id FROM tasks WHERE id = %s AND user_id = %s",
            (task_id, session["userid"]),
        )
        if cursor.fetchone() is None:
            return jsonify({"error": "Task not found"}), 404
        cursor.execute(
            "UPDATE tasks SET task = %s WHERE id = %s AND user_id = %s",
            (task.strip(), task_id, session["userid"]),
        )
        connection.commit()
        return jsonify({"status": "success"})
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Task update failed")
        return jsonify({"error": "Unable to update the task"}), 503
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


app.config["UPLOAD_FOLDER"] = os.getenv(
    "UPLOAD_FOLDER",
    os.path.join(app.instance_path, "uploads"),
)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
allowed_extensions = {"png", "jpg", "jpeg", "gif"}
image_db_config = {
    'host': os.getenv('IMAGE_DB_HOST', os.getenv('DB_HOST', '127.0.0.1')),
    'user': os.getenv('IMAGE_DB_USER', os.getenv('DB_USER', 'flaskuser')),
    'password': os.getenv('IMAGE_DB_PASSWORD', os.getenv('DB_PASSWORD', 'password123')),
    'database': os.getenv('IMAGE_DB_NAME', 'image_app')
}

def get_image_db_connection():
    return mysql.connector.connect(**image_db_config)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in allowed_extensions

def valid_image_signature(file):
    signature = file.stream.read(12)
    file.stream.seek(0)

    png = signature.startswith(b'\x89PNG\r\n\x1a\n')
    jpg = signature.startswith(b'\xff\xd8\xff')
    gif = signature.startswith((b'GIF87a', b'GIF89a'))
    return png or jpg or gif

@image_bp.route('/')
def image_index():
    conn = None
    cursor = None
    try:
        conn = get_image_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            'SELECT id, filename, uploaded_at FROM images WHERE user_id = %s ORDER BY uploaded_at DESC',
            (session["userid"],),
        )
        images = cursor.fetchall()
    except mysql.connector.Error:
        app.logger.exception("Image library query failed")
        return "Image library is temporarily unavailable", 503
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
    return render_template('imgupaloderindex.html', images = images)

@image_bp.route('/upload', methods=['POST'])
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
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    try:
        conn = get_image_db_connection()
    except mysql.connector.Error:
        app.logger.exception('Image database unavailable')
        return jsonify({'error': 'Database unavailable'}), 503

    cursor = None
    try:
        cursor = conn.cursor()
        file.save(filepath)
        cursor.execute(
            'INSERT INTO images(filename, user_id) VALUES(%s, %s)',
            (filename, session["userid"]),
        )
        conn.commit()
        return jsonify({'message' : 'Image uploaded successfully'})
    except (OSError, mysql.connector.Error):
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                app.logger.exception('Failed to remove incomplete image upload')
        conn.rollback()
        app.logger.exception('Image upload failed')
        return jsonify({'error': 'Image upload failed'}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

@image_bp.route('/delete/<int:id>', methods=['DELETE'])
def delete_image(id):
    try:
        conn = get_image_db_connection()
    except mysql.connector.Error:
        app.logger.exception('Image database unavailable')
        return jsonify({'error': 'Database unavailable'}), 503

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            'SELECT filename FROM images WHERE id = %s AND user_id = %s',
            (id, session["userid"]),
        )
        image = cursor.fetchone()

        if image is None:
            return jsonify({'error': 'Image not found'}), 404

        cursor.execute(
            'DELETE FROM images WHERE id = %s AND user_id = %s',
            (id, session["userid"]),
        )
        conn.commit()

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], image['filename'])
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                app.logger.exception('Image record deleted but file cleanup failed')
                return jsonify({'error': 'Image was removed from the library, but its file could not be deleted'}), 500
    except (OSError, mysql.connector.Error):
        conn.rollback()
        app.logger.exception('Image deletion failed')
        return jsonify({'error': 'Image deletion failed'}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

    return jsonify({'message': 'Image deleted successfully'})


@image_bp.route('/file/<int:image_id>')
def uploaded_image(image_id):
    conn = None
    cursor = None
    try:
        conn = get_image_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT filename FROM images WHERE id = %s AND user_id = %s',
            (image_id, session["userid"]),
        )
        image = cursor.fetchone()
    except mysql.connector.Error:
        app.logger.exception("Image lookup failed")
        return jsonify({"error": "Image is temporarily unavailable"}), 503
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if image is None:
        return jsonify({"error": "Image not found"}), 404
    return send_from_directory(app.config["UPLOAD_FOLDER"], image[0])

@app.errorhandler(413)
def request_too_large(error):
    return jsonify({'error': 'Image exceeds the 16 MB upload limit'}), 413

@app.before_request
def require_authenticated_user():
    if request.blueprint not in {"blog", "todo", "image"}:
        return None
    if session.get("username") and session.get("userid"):
        return None

    api_endpoints = {
        "todo.get_tasks",
        "todo.add_task",
        "todo.delete_task",
        "todo.update_task",
        "image.upload_image",
        "image.delete_image",
    }
    if request.endpoint in api_endpoints:
        return jsonify({"error": "Authentication required"}), 401

    requested_path = request.full_path.removesuffix("?")
    return redirect(url_for("auth.login", next=requested_path))


@app.route('/')
def home():
    return redirect(url_for("auth.login"))


app.register_blueprint(auth_bp, url_prefix="/auth")
app.register_blueprint(todo_bp, url_prefix="/todo")
app.register_blueprint(blog_bp, url_prefix="/blog")
app.register_blueprint(image_bp, url_prefix="/image")

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
