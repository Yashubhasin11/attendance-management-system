from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
import os

app = Flask(__name__)

# MySQL Database setup (replace with your credentials)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:1234@localhost/college_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['JWT_SECRET_KEY'] = 'super-secret-key'  # change in production

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# ---------------- MODELS ---------------- #
class Teacher(db.Model):
    __tablename__ = 'teachers'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Notice(db.Model):
    __tablename__ = 'notices'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    file_path = db.Column(db.String(300), nullable=True)

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

class Note(db.Model):
    __tablename__ = 'notes'
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(300), nullable=False)

    subject = db.relationship("Subject", backref="notes")

with app.app_context():
    db.create_all()

# ---------------- AUTH ---------------- #
@app.route('/register_teacher', methods=['POST'])
def register_teacher():
    username = request.json.get('username')
    password = request.json.get('password')

    if Teacher.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists"}), 400

    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    new_teacher = Teacher(username=username, password=hashed_pw)
    db.session.add(new_teacher)
    db.session.commit()
    return jsonify({"message": "Teacher registered successfully"}), 201

@app.route('/login', methods=['POST'])
def login():
    username = request.json.get('username')
    password = request.json.get('password')

    teacher = Teacher.query.filter_by(username=username).first()
    if not teacher or not bcrypt.check_password_hash(teacher.password, password):
        return jsonify({"error": "Invalid credentials"}), 401

    access_token = create_access_token(identity=teacher.id)
    return jsonify({"token": access_token}), 200

# ---------------- NOTICE ROUTES ---------------- #
@app.route('/upload_notice', methods=['POST'])
@jwt_required()
def upload_notice():
    title = request.form.get('title')
    description = request.form.get('description')
    file = request.files.get('file')

    if not title or not description:
        return jsonify({"error": "Title and description required"}), 400

    file_path = None
    if file:
        filename = file.filename
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], "notices", filename)
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        file.save(save_path)
        file_path = save_path

    new_notice = Notice(title=title, description=description, file_path=file_path)
    db.session.add(new_notice)
    db.session.commit()

    return jsonify({"message": "Notice uploaded successfully"}), 201

@app.route('/notices', methods=['GET'])
def get_notices():
    notices = Notice.query.all()
    return jsonify([
        {"id": n.id, "title": n.title, "description": n.description, "file": n.file_path}
        for n in notices
    ]), 200

# ---------------- NOTES ROUTES ---------------- #
@app.route('/add_subject', methods=['POST'])
@jwt_required()
def add_subject():
    name = request.json.get('name')
    if Subject.query.filter_by(name=name).first():
        return jsonify({"error": "Subject already exists"}), 400

    new_subject = Subject(name=name)
    db.session.add(new_subject)
    db.session.commit()
    return jsonify({"message": "Subject added successfully"}), 201

@app.route('/upload_note', methods=['POST'])
@jwt_required()
def upload_note():
    subject_name = request.form.get('subject')
    title = request.form.get('title')
    file = request.files.get('file')

    if not subject_name or not title or not file:
        return jsonify({"error": "Subject, title, and file required"}), 400

    subject = Subject.query.filter_by(name=subject_name).first()
    if not subject:
        return jsonify({"error": "Subject not found"}), 404

    filename = file.filename
    save_dir = os.path.join(app.config['UPLOAD_FOLDER'], "notes", subject_name)
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, filename)
    file.save(save_path)

    new_note = Note(subject_id=subject.id, title=title, file_path=save_path)
    db.session.add(new_note)
    db.session.commit()

    return jsonify({"message": "Note uploaded successfully"}), 201

@app.route('/subjects', methods=['GET'])
def get_subjects():
    subjects = Subject.query.all()
    return jsonify([{"id": s.id, "name": s.name} for s in subjects]), 200

@app.route('/notes/<subject_name>', methods=['GET'])
def get_notes(subject_name):
    subject = Subject.query.filter_by(name=subject_name).first()
    if not subject:
        return jsonify({"error": "Subject not found"}), 404

    notes = Note.query.filter_by(subject_id=subject.id).all()
    return jsonify([
        {"id": n.id, "title": n.title, "file": n.file_path}
        for n in notes
    ]), 200

# ---------------- RUN ---------------- #
if __name__ == '__main__':
    app.run(debug=True)

