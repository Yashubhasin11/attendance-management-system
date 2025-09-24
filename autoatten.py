import sqlite3
import uuid
import io
import datetime
from flask import (
    Flask, g, render_template, request, redirect, url_for,
    send_file, jsonify, abort
)
import qrcode

DB_PATH = "attendance.db"
APP_HOST = "0.0.0.0"
APP_PORT = 5000

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change_this_to_a_random_secret_in_prod'

# --- Database helpers ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    cur = db.cursor()
    # sessions: each QR session (unique token, class, expiry)
    cur.execute('''
    CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY,
        class_name TEXT,
        created_at TIMESTAMP,
        expires_at TIMESTAMP
    )''')
    # attendance: records of present students
    cur.execute('''
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        token TEXT,
        student_id TEXT,
        name TEXT,
        marked_at TIMESTAMP,
        UNIQUE(token, student_id)
    )''')
    db.commit()

@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, '_database', None)
    if db:
        db.close()

# --- Utility ---
def create_session_token():
    return uuid.uuid4().hex

def session_valid(token):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT expires_at FROM sessions WHERE token = ?", (token,))
    row = cur.fetchone()
    if not row:
        return False
    expires = row['expires_at']
    return datetime.datetime.utcnow() <= expires

# --- Routes ---

@app.route('/')
def index():
    # Simple landing
    return render_template('index.html')

# Teacher view: create a new session and see QR
@app.route('/teacher', methods=['GET', 'POST'])
def teacher():
    if request.method == 'POST':
        class_name = request.form.get('class_name', 'Unnamed Class').strip()
        duration_minutes = int(request.form.get('duration', '10'))
        token = create_session_token()
        created = datetime.datetime.utcnow()
        expires = created + datetime.timedelta(minutes=duration_minutes)
        db = get_db()
        db.execute(
            "INSERT INTO sessions (token, class_name, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, class_name, created, expires)
        )
        db.commit()
        return redirect(url_for('show_session', token=token))
    return render_template('teacher.html')

@app.route('/session/<token>')
def show_session(token):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM sessions WHERE token = ?", (token,))
    row = cur.fetchone()
    if not row:
        abort(404, "Session not found")
    return render_template('session.html', session=row)

# Serve QR image (PNG). QR encodes the URL to scan page for this token.
@app.route('/qr/<token>.png')
def serve_qr(token):
    # Build the URL students will visit when they scan the QR
    # NOTE: if deployed behind a domain, set base_url accordingly or build dynamically.
    base_url = request.url_root.rstrip('/')  # e.g., http://localhost:5000
    scan_url = f"{base_url}/scan/{token}"
    img = qrcode.make(scan_url)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

# Student scan page: shows simple form or auto-submits if student info known client-side
@app.route('/scan/<token>', methods=['GET'])
def scan(token):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM sessions WHERE token = ?", (token,))
    session = cur.fetchone()
    if not session:
        return "Invalid session token", 404
    # If session expired, inform user
    expired = datetime.datetime.utcnow() > session['expires_at']
    return render_template('scan.html', token=token, expired=expired, session=session)

# API endpoint that marks attendance (called from form or mobile app)
@app.route('/api/mark', methods=['POST'])
def api_mark():
    """
    Accepts JSON or form-data:
      - token (required)
      - student_id (required)
      - name (optional)
    Returns JSON with success or error.
    """
    data = request.get_json(silent=True) or request.form
    token = data.get('token')
    student_id = data.get('student_id')
    name = data.get('name', '')
    if not token or not student_id:
        return jsonify({'ok': False, 'error': 'token and student_id required'}), 400

    # Validate session
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT expires_at FROM sessions WHERE token = ?", (token,))
    row = cur.fetchone()
    if not row:
        return jsonify({'ok': False, 'error': 'invalid session token'}), 404
    if datetime.datetime.utcnow() > row['expires_at']:
        return jsonify({'ok': False, 'error': 'session expired'}), 400

    try:
        cur.execute(
            "INSERT INTO attendance (token, student_id, name, marked_at) VALUES (?, ?, ?, ?)",
            (token, student_id, name, datetime.datetime.utcnow())
        )
        db.commit()
    except sqlite3.IntegrityError:
        # duplicate (student already marked)
        return jsonify({'ok': False, 'error': 'already marked'}), 409

    return jsonify({'ok': True, 'message': 'attendance marked'})

# Simple page to view attendance for a session
@app.route('/attendance/<token>')
def view_attendance(token):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM sessions WHERE token = ?", (token,))
    session = cur.fetchone()
    if not session:
        abort(404)
    cur.execute("SELECT student_id, name, marked_at FROM attendance WHERE token = ? ORDER BY marked_at", (token,))
    rows = cur.fetchall()
    return render_template('attendance.html', session=session, rows=rows)

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(host=APP_HOST, port=APP_PORT, debug=True)
