document.addEventListener("DOMContentLoaded", () => {
  const content = document.getElementById("dashboard-content");

  // Mark Attendance
  document.getElementById("btn-mark-attendance").addEventListener("click", () => {
    content.innerHTML = `
      <h3>Mark Attendance</h3>
      <form id="attendance-form">
        <label for="classroom">Classroom:</label>
        <select id="classroom"></select>

        <label for="subject">Subject:</label>
        <select id="subject"></select>

        <button type="button" id="load-students">Load Students</button>
        <div id="student-list"></div>
        <button type="submit">Save Attendance</button>
      </form>
    `;

    // Fetch classrooms and subjects dynamically
    fetchClassrooms();
    fetchSubjects();
    attachAttendanceHandlers();
  });

  // Assign Classes
  document.getElementById("btn-assign-classes").addEventListener("click", () => {
    content.innerHTML = `
      <h3>Assign Classes</h3>
      <p>Here you will assign classes to teachers (to be implemented).</p>
    `;
  });

  // View Reports
  document.getElementById("btn-view-reports").addEventListener("click", () => {
    content.innerHTML = `
      <h3>Attendance Reports</h3>
      <p>Here you will see attendance summaries and charts (to be implemented).</p>
    `;
  });
});

// Load classrooms (API simulation)
function fetchClassrooms() {
  fetch("/api/classrooms/")
    .then(res => res.json())
    .then(data => {
      const select = document.getElementById("classroom");
      data.classrooms.forEach(c => {
        let opt = document.createElement("option");
        opt.value = c.id;
        opt.textContent = c.name;
        select.appendChild(opt);
      });
    });
}

// Load subjects (API simulation)
function fetchSubjects() {
  fetch("/api/subjects/")
    .then(res => res.json())
    .then(data => {
      const select = document.getElementById("subject");
      data.subjects.forEach(s => {
        let opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = s.name;
        select.appendChild(opt);
      });
    });
}

// Attach form logic
function attachAttendanceHandlers() {
  document.getElementById("load-students").addEventListener("click", () => {
    const classroomId = document.getElementById("classroom").value;
    fetch(`/attendance/api/get-students/?classroom_id=${classroomId}`)
      .then(res => res.json())
      .then(data => {
        const container = document.getElementById("student-list");
        container.innerHTML = data.students.map(s => `
          <div>
            <label>
              ${s.name} (${s.student_id})
              <select name="status-${s.id}">
                <option value="PRESENT">Present</option>
                <option value="ABSENT">Absent</option>
                <option value="LATE">Late</option>
                <option value="EXCUSE">EXCUSE</option>
              </select>
            </label>
          </div>
        `).join("");
      });
  });

  document.getElementById("attendance-form").addEventListener("submit", (e) => {
    e.preventDefault();

    const classroomId = document.getElementById("classroom").value;
    const subjectId = document.getElementById("subject").value;
    const today = new Date().toISOString().split("T")[0];

    // Create attendance session
    fetch("/attendance/api/create-session/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ classroom_id: classroomId, subject_id: subjectId, date: today })
    })
    .then(res => res.json())
    .then(session => {
      const records = [];
      document.querySelectorAll("#student-list select").forEach(select => {
        const studentId = select.name.split("-")[1];
        records.push({ student_id: studentId, status: select.value });
      });

      // Save attendance records
      return fetch("/attendance/api/save-records/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: session.session_id, records: records })
      });
    })
    .then(res => res.json())
    .then(data => {
      alert("Attendance saved successfully!");
    });
  });
}
