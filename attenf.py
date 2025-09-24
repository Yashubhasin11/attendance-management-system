from flask import Flask, render_template

app = Flask(__name__)

@app.route('/')
def attendance_marks():
    subjects = [
        {"subject": "HTML", "attended": 12, "total": 30, "ces": 18, "internal": 22},
        {"subject": "JAVA", "attended": 20, "total": 30, "ces": 19, "internal": 24},
        {"subject": "PYTHON", "attended": 15, "total": 30, "ces": 20, "internal": 20},
        {"subject": "C#", "attended": 10, "total": 30, "ces": 17, "internal": 21},
    ]

    # Calculate overall attendance and marks
    total_attended = sum(sub['attended'] for sub in subjects)
    total_classes = sum(sub['total'] for sub in subjects)
    overall_attendance = (total_attended / total_classes) * 100
    marks = round((overall_attendance / 100) * 10, 1)  # Marks out of 10

    # Add attendance marks for each subject
    for sub in subjects:
        sub['attendance_marks'] = marks

    return render_template(
        "attendance.html",
        subjects=subjects,
        total_attended=total_attended,
        total_classes=total_classes,
        overall_attendance=overall_attendance,
        marks=marks
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0',debug=True)
