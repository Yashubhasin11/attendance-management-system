const apiBase = "http://127.0.0.1:5000";

// Fetch students
async function loadStudents() {
    const res = await fetch(`${apiBase}/students`);
    const students = await res.json();
    const list = document.getElementById('studentList');
    list.innerHTML = '';
    students.forEach(s => {
        list.innerHTML += `<li>${s.name} (${s.email})</li>`;
    });
}

// Add student
async function addStudent() {
    const name = document.getElementById('name').value;
    const email = document.getElementById('email').value;

    await fetch(`${apiBase}/add_student`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name, email})
    });

    loadStudents();
}

// Load on page start
loadStudents();
