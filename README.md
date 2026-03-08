# 🎓 Student Attendance Portal — Flask

A full-featured web app to view and manage student attendance data.

---

## 📁 Project Structure

```
attendance_flask/
├── app.py                  ← Main Flask application
├── attendance_data.json    ← All student attendance data (54 students)
├── attendance.db           ← SQLite database (auto-created on first run)
├── requirements.txt        ← Python dependencies
├── README.md               ← This file
└── templates/
    ├── base.html           ← Shared layout & CSS
    ├── home.html           ← Login / Register page
    ├── dashboard.html      ← Student attendance dashboard
    ├── admin.html          ← Admin panel (all students)
    └── student_detail.html ← Individual student view (admin)
```

---

## ⚙️ Setup & Run (Step by Step)

### Step 1 — Install Python
Download from https://python.org (version 3.8 or higher)

### Step 2 — Open Terminal / Command Prompt
- **Windows**: Press `Win + R`, type `cmd`, press Enter
- **Mac**: Press `Cmd + Space`, type `Terminal`, press Enter

### Step 3 — Go to the project folder
```bash
cd path/to/attendance_flask
```
*(Replace `path/to/` with wherever you saved the folder)*

### Step 4 — Install Flask
```bash
pip install flask openpyxl
```

### Step 5 — Run the app
```bash
python app.py
```

### Step 6 — Open in browser
Go to: **http://127.0.0.1:5000**

That's it! 🎉

---

## 🔐 Login Credentials

### Students
- **Register number**: any valid reg number from the spreadsheet (e.g. `2401012057`)
- **First time**: click "Create Password" tab and set your password
- **Returning**: click "Student Login"

### Admin
- **Username**: `admin`
- **Password**: `admin123`

---

## ✨ Features

| Feature | Details |
|---|---|
| Student registration | Validates register number against database |
| Secure passwords | SHA-256 hashed, stored in SQLite |
| Student dashboard | NOV / DEC / JAN monthly breakdown |
| Attendance % | Color-coded with progress bars |
| Status alerts | 🟢 Good / 🟡 Caution / 🔴 Critical |
| Admin panel | View all 54 students, search by name/reg |
| Admin detail view | Per-student monthly drill-down |
| Upload spreadsheet | Admin can upload updated .xlsx files |

---

## 🛑 To Stop the Server
Press `Ctrl + C` in the terminal.

---

## 📝 Notes
- The `attendance.db` file is created automatically on first run
- Student passwords are saved permanently in `attendance.db`
- To reset all passwords: delete `attendance.db` and restart
