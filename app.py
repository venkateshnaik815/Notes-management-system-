from flask import Flask, render_template, request, redirect, session, flash, url_for
import mysql.connector 
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = "myverysecretkey"

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",
        database="mynotes"
    )

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect('/viewall')
    return redirect('/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash("Please enter username and password.", "danger")
            return redirect('/login')

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT * FROM user WHERE username = %s", (username,))
        user = cur.fetchone()

        cur.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f"Welcome {user['username']}!", "success")
            return redirect('/viewall')
        else:
            flash("Invalid username or password.", "danger")
            return redirect('/login')

    return render_template('login.html')


@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        if not username or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT id FROM user WHERE username = %s", (username,))
        exists = cur.fetchone()

        if exists:
            cur.close()
            conn.close()
            flash("Username already exists.", "danger")
            return redirect('/register')

        cur.execute("INSERT INTO user (username, email, password) VALUES (%s, %s, %s)",
                    (username, email, hashed_pw))
        conn.commit()
        cur.close()
        conn.close()

        flash("Registration successful! Now login.", "success")
        return redirect('/login')

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("Logout successful.", "info")
    return redirect('/login')


@app.route('/resetpassword', methods=['GET', 'POST'])
def resetpassword():

    if request.method == 'POST':
        email = request.form['email']

    
        sender = "venkateshnaik.gov@gmail.com"           
        password = "qirx oqds jldn qakz"           
        reset_link= ""

        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = email
        msg['Subject'] = "Reset Your NotesApp Password"

        msg.attach(MIMEText(
            f"<h3>Password Reset</h3><p>Click below link:</p><a href='{reset_link}'>{reset_link}</a>",
            "html"
        ))

        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, email, msg.as_string())
            server.quit()

            flash("Reset link sent to your email!", "success")

        except Exception as e:
            flash(str(e), "danger")

    return render_template("reset_password.html")


@app.route('/addnote', methods=['GET','POST'])
def addnote():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:
            flash("Title and content required.", "danger")
            return redirect('/addnote')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("INSERT INTO notes (title, content, user_id) VALUES (%s, %s, %s)",
                    (title, content, session['user_id']))
        conn.commit()
        cur.close()
        conn.close()

        flash("Note added!", "success")
        return redirect('/viewall')

    return render_template('addnote.html')


@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT id, title, content, created_at FROM notes WHERE user_id = %s ORDER BY created_at DESC",
                (session['user_id'],))
    notes = cur.fetchall()

    cur.close()
    conn.close()
    return render_template('viewnotes.html', notes=notes)


@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM notes WHERE id = %s AND user_id = %s",
                (note_id, session['user_id']))
    note = cur.fetchone()

    cur.close()
    conn.close()

    if not note:
        flash("Access denied.", "danger")
        return redirect('/viewall')

    return render_template('singlenote.html', note=note)


@app.route('/updatenote/<int:note_id>', methods=['GET','POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM notes WHERE id = %s AND user_id = %s",
                (note_id, session['user_id']))
    note = cur.fetchone()

    if not note:
        cur.close()
        conn.close()
        flash("Access denied.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        cur.execute("UPDATE notes SET title = %s, content = %s WHERE id = %s AND user_id = %s",
                    (title, content, note_id, session['user_id']))
        conn.commit()
        cur.close()
        conn.close()

        flash("Note updated!", "success")
        return redirect('/viewall')

    cur.close()
    conn.close()

    return render_template('updatenote.html', note=note)


@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM notes WHERE id = %s AND user_id = %s",
                (note_id, session['user_id']))
    conn.commit()
    cur.close()
    conn.close()

    flash("Note deleted!", "info")
    return redirect('/viewall')


if __name__ == '__main__':
    app.run(debug=True) 