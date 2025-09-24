import mysql.connector
import uuid
import datetime
import io
from flask import Flask, request, jsonify, render_template, send_file
import qrcode

app = Flask(__name__)

# ---------- MySQL Connection ----------
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="password",
        database="attendance_db"
    )

# ---------- Helpers ----------
def create_session_token():
    return uuid.uuid4().hex

# ---------- Routes ----------

@app.route("/")
def home():
    return "QR + Location Attendance System ✅"

# Teacher creates session
@app.route("/create_session", methods=["POST"])
def create_session():
    data = request.json
    class_name = data.get("class_name", "Unnamed Class")
    duration = int(data.get("duration", 10))

    token = create_session_token()
    created = datetime.datetime.utcnow()
    expires = created + datetime.timedelta(minutes=duration)

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO sessions (token, class_name, created_at, expires_at) VALUES (%s, %s, %s, %s)",
        (token, class_name, created, expires)
    )
    db.commit()
    cursor.close()
    db.close()

    return jsonify({"ok": True, "token": token, "expires": expires.isoformat()})

# Generate QR code
@app.route("/qr/<token>")
def qr_code(token):
    url = request.url_root.rstrip("/") + "/scan/" + token
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

# Scan page (asks for location permission)
@app.route("/scan/<token>")
def scan(token):
    return f"""
    <h2>Attendance Scan</h2>
    <p>Allow location access to mark attendance.</p>
    <form id="attForm" method="post" action="/mark">
        <input type="hidden" name="token" value="{token}">
        Student ID: <input type="text" name="student_id" required><br>
        Name: <input type="text" name="name"><br>
        <input type="hidden" name="lat" id="lat">
        <input type="hidden" name="lng" id="lng">
        <button type="submit">Mark Attendance</button>
    </form>

    <script>
      if (navigator.geolocation) {{
          navigator.geolocation.getCurrentPosition(function(pos) {{
              document.getElementById('lat').value = pos.coords.latitude;
              document.getElementById('lng').value = pos.coords.longitude;
          }}, function(err) {{
              alert("Location access denied!");
          }});
      }} else {{
          alert("Geolocation not supported!");
      }}
    </script>
    """

# Mark attendance with location
@app.route("/mark", methods=["POST"])
def mark():
    token = request.form.get("token")
    student_id = request.form.get("student_id")
    name = request.form.get("name", "")
    lat = request.form.get("lat")
    lng = request.form.get("lng")

    if not all([token, student_id, lat, lng]):
        return "Missing data", 400

    db = get_db()
    cursor = db.cursor()

    # Validate session
    cursor.execute("SELECT expires_at FROM sessions WHERE token=%s", (token,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        db.close()
        return "Invalid session", 404
    if datetime.datetime.utcnow() > row[0]:
        cursor.close()
        db.close()
        return "Session expired", 400

    # Check if location inside a zone
    cursor.execute("""
        SELECT zone_name FROM campus_zones 
        WHERE ST_Contains(boundary, ST_GeomFromText(%s, 4326))
    """, (f"POINT({lat} {lng})",))
    zone = cursor.fetchone()

    if not zone:
        cursor.close()
        db.close()
        return "You are outside campus zone ❌", 403

    try:
        cursor.execute("""
            INSERT INTO attendance (token, student_id, name, location)
            VALUES (%s, %s, %s, ST_GeomFromText(%s, 4326))
        """, (token, student_id, name, f"POINT({lat} {lng})"))
        db.commit()
    except mysql.connector.IntegrityError:
        cursor.close()
        db.close()
        return "Already marked ✅", 409

    cursor.close()
    db.close()
    return f"Attendance marked ✅ (Zone: {zone[0]})"
