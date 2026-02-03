from flask import Flask, render_template, request, redirect, session, flash, url_for
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
from datetime import datetime, timedelta
from flask_mail import Mail, Message

# --------------------
# App Initialization
# --------------------
app = Flask(__name__)
app.secret_key = "myverysecretkey"  # change in production

# --------------------
# Mail Configuration
# --------------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'anasuyaaaa313@gmail.com'
app.config['MAIL_PASSWORD'] = 'zuso fvji kduz kqhm'
app.config['MAIL_DEFAULT_SENDER'] = 'anasuyaaaa313@gmail.com'

mail = Mail(app)

# --------------------
# Database Connection
# --------------------
def get_db_connection():
    conn = sqlite3.connect("notes.db")
    conn.row_factory = sqlite3.Row
    return conn

# --------------------
# Home
# --------------------
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect('/viewall')
    return redirect('/login')

# --------------------
# Register
# --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fname = request.form['fname']
        lname = request.form['lname']
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        if not fname or not lname or not username or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT user_id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            flash("Username already taken.", "danger")
            conn.close()
            return redirect('/register')

        cur.execute(
            "INSERT INTO users (fname, lname, username, email, password) VALUES (?, ?, ?, ?, ?)",
            (fname, lname, username, email, hashed_pw)
        )
        conn.commit()
        conn.close()

        flash("Registration successful! Please login.", "success")
        return redirect('/login')

    return render_template('register.html')

# --------------------
# Login
# --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash("Please enter username and password.", "danger")
            return redirect('/login')

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            flash(f"Welcome, {user['username']}!", "success")
            return redirect('/viewall')

        flash("Invalid username or password.", "danger")
        return redirect('/login')

    return render_template('login.html')

# --------------------
# Logout
# --------------------
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect('/login')

# --------------------
# Add Note
# --------------------
@app.route('/addnote', methods=['GET', 'POST'])
def addnote():
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect('/addnote')

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO notes (title, content, user_id) VALUES (?, ?, ?)",
            (title, content, session['user_id'])
        )
        conn.commit()
        conn.close()

        flash("Note added successfully.", "success")
        return redirect('/viewall')

    return render_template('addnote.html')

# --------------------
# View All Notes + Search
# --------------------
@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    search = request.args.get('q', '').strip()
    conn = get_db_connection()

    if search:
        notes = conn.execute("""
            SELECT note_id, title, content, created_at
            FROM notes
            WHERE user_id = ?
            AND (title LIKE ? OR content LIKE ?)
            ORDER BY created_at DESC
        """, (session['user_id'], f"%{search}%", f"%{search}%")).fetchall()
    else:
        notes = conn.execute("""
            SELECT note_id, title, content, created_at
            FROM notes
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (session['user_id'],)).fetchall()

    conn.close()
    return render_template('viewnotes.html', notes=notes, search=search)

# --------------------
# View Single Note
# --------------------
@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    note = conn.execute("""
        SELECT note_id, title, content, created_at
        FROM notes
        WHERE note_id = ? AND user_id = ?
    """, (note_id, session['user_id'])).fetchone()
    conn.close()

    if not note:
        flash("You don't have access to this note.", "danger")
        return redirect('/viewall')

    return render_template('singlenote.html', note=note)

# --------------------
# Update Note
# --------------------
@app.route('/updatenote/<int:note_id>', methods=['GET', 'POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    note = conn.execute(
        "SELECT note_id, title, content FROM notes WHERE note_id = ? AND user_id = ?",
        (note_id, session['user_id'])
    ).fetchone()

    if not note:
        conn.close()
        flash("You are not authorized to edit this note.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect(url_for('updatenote', note_id=note_id))

        conn.execute(
            "UPDATE notes SET title = ?, content = ? WHERE note_id = ? AND user_id = ?",
            (title, content, note_id, session['user_id'])
        )
        conn.commit()
        conn.close()

        flash("Note updated successfully.", "success")
        return redirect('/viewall')

    conn.close()
    return render_template('updatenote.html', note=note)

# --------------------
# Delete Note
# --------------------
@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    conn.execute(
        "DELETE FROM notes WHERE note_id = ? AND user_id = ?",
        (note_id, session['user_id'])
    )
    conn.commit()
    conn.close()

    flash("Note deleted.", "info")
    return redirect('/viewall')

# --------------------
# Static Pages
# --------------------
@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

# --------------------
# Forgot Password
# --------------------
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email'].strip()

        conn = get_db_connection()
        user = conn.execute(
            "SELECT user_id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if not user:
            conn.close()
            flash("Email not registered.", "danger")
            return redirect('/forgot-password')

        token = secrets.token_urlsafe(32)
        expiry = datetime.now() + timedelta(minutes=15)

        conn.execute(
            "UPDATE users SET reset_token = ?, token_expiry = ? WHERE email = ?",
            (token, expiry, email)
        )
        conn.commit()
        conn.close()

        reset_link = url_for('reset_password', token=token, _external=True)

        msg = Message(
            subject="Reset Your Password",
            recipients=[email],
            body=f"Click the link to reset your password:\n\n{reset_link}\n\nLink expires in 15 minutes."
        )
        mail.send(msg)

        flash("Password reset link sent to your email.", "success")
        return redirect('/login')

    return render_template('forgot_password.html')

# --------------------
# Reset Password
# --------------------
@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    conn = get_db_connection()
    user = conn.execute(
        "SELECT user_id FROM users WHERE reset_token = ? AND token_expiry > ?",
        (token, datetime.now())
    ).fetchone()

    if not user:
        conn.close()
        flash("Invalid or expired link.", "danger")
        return redirect('/login')

    if request.method == 'POST':
        password = request.form['password']
        confirm = request.form['confirm']

        if not password or not confirm:
            flash("All fields required.", "danger")
            return redirect(request.url)

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(request.url)

        hashed = generate_password_hash(password)

        conn.execute(
            "UPDATE users SET password = ?, reset_token = NULL, token_expiry = NULL WHERE user_id = ?",
            (hashed, user['user_id'])
        )
        conn.commit()
        conn.close()

        flash("Password updated successfully.", "success")
        return redirect('/login')

    conn.close()
    return render_template('reset_password.html')

# --------------------
# Run App
# --------------------
if __name__ == '__main__':
    app.run(debug=True)

