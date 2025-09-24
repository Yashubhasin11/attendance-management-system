from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ---------------- Models ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    check_in_time = db.Column(db.DateTime, nullable=True)
    check_out_time = db.Column(db.DateTime, nullable=True)

# ---------------- Routes ----------------
@app.route('/checkin', methods=['POST'])
def check_in():
    user_id = request.json.get('user_id')
    today = datetime.now().date()

    # Check if already checked in today
    record = Attendance.query.filter_by(user_id=user_id, date=today).first()
    if record and record.check_in_time:
        return jsonify({'message': 'Already checked in'}), 400

    if not record:
        record = Attendance(user_id=user_id, date=today)

    record.check_in_time = datetime.now()
    db.session.add(record)
    db.session.commit()
    return jsonify({'message': 'Check-in successful', 'time': record.check_in_time.isoformat()})

@app.route('/checkout', methods=['POST'])
def check_out():
    user_id = request.json.get('user_id')
    today = datetime.now().date()

    record = Attendance.query.filter_by(user_id=user_id, date=today).first()
    if not record or not record.check_in_time:
        return jsonify({'message': 'No check-in found'}), 400
    if record.check_out_time:
        return jsonify({'message': 'Already checked out'}), 400

    record.check_out_time = datetime.now()
    db.session.commit()

    duration = (record.check_out_time - record.check_in_time).total_seconds() / 60
    return jsonify({
        'message': 'Check-out successful',
        'check_in': record.check_in_time.isoformat(),
        'check_out': record.check_out_time.isoformat(),
        'duration_minutes': duration
    })

@app.route('/report/<int:user_id>')
def report(user_id):
    records = Attendance.query.filter_by(user_id=user_id).all()
    result = []
    for r in records:
        duration = None
        if r.check_in_time and r.check_out_time:
            duration = (r.check_out_time - r.check_in_time).total_seconds() / 60
        result.append({
            'date': r.date.isoformat(),
            'check_in': r.check_in_time.isoformat() if r.check_in_time else None,
            'check_out': r.check_out_time.isoformat() if r.check_out_time else None,
            'duration_minutes': duration
        })
    return jsonify(result)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # create tables on first run
    app.run(host='0.0.0.0',debug=True)
