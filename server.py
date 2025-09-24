from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy

# Base directory for backend assets (index.html, script.js, style.css)
BASE_DIR = Path(__file__).parent.resolve()
DB_PATH = BASE_DIR / "app.db"

app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# --- Models ---
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)


# --- Initialize DB ---
with app.app_context():
    db.create_all()


# --- Static: serve the backend/index.html and assets ---
@app.route("/")
def root():
    # Serves /Users/muskan/Desktop/proxy/backend/index.html
    return send_from_directory(app.static_folder, "index.html")


# --- API Endpoints expected by frontend/script.js ---
@app.get("/students")
def get_students():
    students = Student.query.all()
    return jsonify([{"id": s.id, "name": s.name, "email": s.email} for s in students])


@app.post("/add_student")
def add_student():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()

    if not name or not email:
        return jsonify({"error": "name and email are required"}), 400

    # Basic duplicate check
    if Student.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409

    student = Student(name=name, email=email)
    db.session.add(student)
    db.session.commit()

    return jsonify({"message": "student added", "id": student.id}), 201


if __name__ == "__main__":
    # Run on 127.0.0.1:5000 to match frontend apiBase
    app.run(host="127.0.0.1", port=5000, debug=True)