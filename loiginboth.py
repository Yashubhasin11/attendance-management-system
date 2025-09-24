from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

app = Flask(__name__)

# MySQL Database setup (replace credentials)
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:1234@localhost/college_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = "supersecretkey"  # change in production

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# ---------------- MODELS ---------------- #
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # "teacher" or "student"

# ---------------- LOGIN ROUTE ---------------- #
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify({"error": "Invalid username or password"}), 401

    # create JWT token
    token = create_access_token(identity={"id": user.id, "role": user.role})
    return jsonify({"token": token, "role": user.role}), 200

# ---------------- DASHBOARD EXAMPLES ---------------- #
@app.route("/teacher/dashboard", methods=["GET"])
@jwt_required()
def teacher_dashboard():
    current_user = get_jwt_identity()
    if current_user["role"] != "teacher":
        return jsonify({"error": "Unauthorized"}), 403
    return jsonify({"message": f"Welcome Teacher {current_user['id']}!"})

@app.route("/student/dashboard", methods=["GET"])
@jwt_required()
def student_dashboard():
    current_user = get_jwt_identity()
    if current_user["role"] != "student":
        return jsonify({"error": "Unauthorized"}), 403
    return jsonify({"message": f"Welcome Student {current_user['id']}!"})

if __name__ == "__main__":
    app.run(host='0.0.0.0',debug=True)
