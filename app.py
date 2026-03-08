from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import sqlite3, hashlib, os, json, io
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'attendance_secret_2024_xk9!'

DB_PATH   = os.path.join(os.path.dirname(__file__), 'attendance.db')
DATA_PATH = os.path.join(os.path.dirname(__file__), 'attendance_data.json')

ADMIN_USER = 'admin'
ADMIN_PASS = 'admin123'

MONTH_ORDER = ['JUN','JUL','AUG','SEP','OCT','NOV','DEC','JAN','FEB','MAR','APR','MAY']

def load_students():
    with open(DATA_PATH, 'r') as f:
        return json.load(f)

STUDENTS = load_students()

def get_months():
    if not STUDENTS:
        return []
    sample = next(iter(STUDENTS.values()))
    months_in_data = list(sample['attendance'].keys())
    ordered = [m for m in MONTH_ORDER if m in months_in_data]
    extras  = [m for m in months_in_data if m not in MONTH_ORDER]
    return ordered + extras

def _parse_date_str(raw):
    formats = ['%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%m/%d/%Y','%d/%m/%y','%d-%b-%Y','%d %b %Y','%b %d %Y']
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt).strftime('%d/%m/%Y')
        except ValueError:
            pass
    return None

def parse_excel(file_bytes):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    students = {}

    for sheet_name in wb.sheetnames:
        month = sheet_name.strip().upper()
        ws    = wb[sheet_name]
        rows  = list(ws.iter_rows(values_only=True))
        if len(rows) < 3:
            continue

        header_row   = list(rows[0])
        date_map     = {}
        current_date = None

        for col_idx, cell_val in enumerate(header_row):
            if col_idx < 3:
                continue
            if cell_val is not None:
                if isinstance(cell_val, datetime):
                    current_date = cell_val.strftime('%d/%m/%Y')
                elif isinstance(cell_val, str) and cell_val.strip():
                    current_date = _parse_date_str(cell_val.strip())
                else:
                    current_date = None
            if current_date:
                date_map[col_idx] = current_date

        for row in rows[2:]:
            if not row or row[0] is None:
                continue
            roll_raw = row[0]
            reg_raw  = row[1]
            name_raw = row[2]
            if reg_raw is None or name_raw is None:
                continue
            roll = str(roll_raw).strip() if roll_raw else ''
            reg  = str(int(reg_raw)).strip() if isinstance(reg_raw, float) else str(reg_raw).strip()
            name = str(name_raw).strip().upper()
            if not reg or not name:
                continue

            date_daily = {}
            for col_idx, date_str in date_map.items():
                if col_idx >= len(row):
                    continue
                val = row[col_idx]
                v   = str(val).strip().lower() if val is not None else ''
                if date_str not in date_daily:
                    date_daily[date_str] = {'p': 0, 'a': 0, 'h': 0}
                if v == 'x':
                    date_daily[date_str]['p'] += 1
                elif v == 'a':
                    date_daily[date_str]['a'] += 1
                else:
                    date_daily[date_str]['h'] += 1

            def _date_key(d):
                try:
                    return datetime.strptime(d, '%d/%m/%Y')
                except:
                    return datetime.min

            sorted_dates = sorted(date_daily.keys(), key=_date_key)

            if reg not in students:
                students[reg] = {
                    'roll': int(roll) if roll.isdigit() else 0,
                    'name': name,
                    'attendance': {}
                }
            students[reg]['attendance'][month] = {
                'dates': sorted_dates,
                'daily': date_daily
            }

    return students

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS users (
            reg_no TEXT PRIMARY KEY, password TEXT NOT NULL,
            created DATETIME DEFAULT CURRENT_TIMESTAMP)''')
        db.commit()

def hash_pw(password):
    return hashlib.sha256(password.encode()).hexdigest()

def get_stats(reg, month):
    d = STUDENTS.get(reg)
    if not d:
        return dict(present=0, absent=0, holiday=0, total=0, pct=0)
    mdata = d['attendance'].get(month)
    if not mdata:
        return dict(present=0, absent=0, holiday=0, total=0, pct=0)
    p = a = h = 0
    for date in mdata['dates']:
        day = mdata['daily'][date]
        p += day['p']; a += day['a']; h += day['h']
    total = p + a
    return dict(present=p, absent=a, holiday=h, total=total,
                pct=round(p/total*100) if total > 0 else 0)

def get_all_stats(reg):
    p = a = h = 0
    for m in get_months():
        s = get_stats(reg, m)
        p += s['present']; a += s['absent']; h += s['holiday']
    total = p + a
    return dict(present=p, absent=a, holiday=h, total=total,
                pct=round(p/total*100) if total > 0 else 0)

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('user', {}).get('role') != 'admin':
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return wrapper

@app.route('/')
def home():
    if 'user' in session:
        role = session['user'].get('role')
        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('student_dashboard'))
    return render_template('home.html')

@app.route('/register', methods=['POST'])
def register():
    reg = request.form.get('reg_no','').strip()
    pw  = request.form.get('password','').strip()
    pw2 = request.form.get('confirm_password','').strip()
    if not reg:
        return render_template('home.html', reg_error='Please enter your register number.', tab='register')
    if reg not in STUDENTS:
        return render_template('home.html', reg_error='Register number not found in the system.', tab='register', reg_val=reg)
    if not pw or len(pw) < 4:
        return render_template('home.html', reg_error='Password must be at least 4 characters.', tab='register', reg_val=reg)
    if pw != pw2:
        return render_template('home.html', reg_error='Passwords do not match.', tab='register', reg_val=reg)
    with get_db() as db:
        if db.execute('SELECT reg_no FROM users WHERE reg_no=?', (reg,)).fetchone():
            return render_template('home.html', reg_error='A password already exists. Please login instead.', tab='login', login_val=reg)
        db.execute('INSERT INTO users (reg_no, password) VALUES (?,?)', (reg, hash_pw(pw)))
        db.commit()
    return render_template('home.html', login_success='Password created! You can now log in.', tab='login', login_val=reg)

@app.route('/login', methods=['POST'])
def login():
    reg = request.form.get('reg_no','').strip()
    pw  = request.form.get('password','').strip()
    if not reg or not pw:
        return render_template('home.html', login_error='Please enter register number and password.', tab='login', login_val=reg)
    if reg not in STUDENTS:
        return render_template('home.html', login_error='Register number not found in the system.', tab='login', login_val=reg)
    with get_db() as db:
        user = db.execute('SELECT * FROM users WHERE reg_no=?', (reg,)).fetchone()
    if not user:
        return render_template('home.html', login_error='No password set. Please create a password first.', tab='login', login_val=reg)
    if user['password'] != hash_pw(pw):
        return render_template('home.html', login_error='Incorrect password. Please try again.', tab='login', login_val=reg)
    session['user'] = {'reg': reg, 'role': 'student', 'name': STUDENTS[reg]['name']}
    return redirect(url_for('student_dashboard'))

@app.route('/admin/login', methods=['POST'])
def admin_login():
    if request.form.get('username','').strip() == ADMIN_USER and \
       request.form.get('password','').strip() == ADMIN_PASS:
        session['user'] = {'role': 'admin', 'name': 'Administrator'}
        return redirect(url_for('admin_dashboard'))
    return render_template('home.html', admin_error='Invalid admin credentials.', tab='login', show_admin_modal=True)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def student_dashboard():
    reg     = session['user']['reg']
    student = STUDENTS[reg]
    months  = get_months()
    month   = request.args.get('month', months[0] if months else 'NOV')
    if month not in months:
        month = months[0] if months else 'NOV'
    per_month = {m: get_stats(reg, m) for m in months}
    all_stats = get_all_stats(reg)
    mdata     = student['attendance'].get(month, {'dates':[], 'daily':{}})
    return render_template('dashboard.html',
        student=student, reg=reg,
        month=month, months=months,
        month_stats=get_stats(reg, month),
        all_stats=all_stats, per_month=per_month, mdata=mdata)

@app.route('/admin')
@admin_required
def admin_dashboard():
    search  = request.args.get('q','').strip().lower()
    tab     = request.args.get('tab','students')
    months  = get_months()
    student_list = []
    for reg, data in STUDENTS.items():
        if search and search not in data['name'].lower() and search not in reg:
            continue
        ov     = get_all_stats(reg)
        mstats = {m: get_stats(reg, m)['pct'] for m in months}
        student_list.append(dict(reg=reg, name=data['name'], roll=data['roll'],
                                 overall=ov['pct'], mstats=mstats))
    student_list.sort(key=lambda x: x['roll'])
    total   = len(STUDENTS)
    above75 = sum(1 for r in STUDENTS if get_all_stats(r)['pct'] >= 75)
    mid     = sum(1 for r in STUDENTS if 60 <= get_all_stats(r)['pct'] < 75)
    below60 = sum(1 for r in STUDENTS if get_all_stats(r)['pct'] < 60)
    return render_template('admin.html',
        students=student_list, search=search, tab=tab, months=months,
        total=total, above75=above75, mid=mid, below60=below60,
        upload_success=request.args.get('upload_success'),
        upload_info=request.args.get('upload_info'),
        upload_error=request.args.get('upload_error'))

@app.route('/admin/student/<reg>')
@admin_required
def admin_student_detail(reg):
    if reg not in STUDENTS:
        return redirect(url_for('admin_dashboard'))
    student   = STUDENTS[reg]
    months    = get_months()
    month     = request.args.get('month', months[0] if months else 'NOV')
    if month not in months:
        month = months[0]
    ov        = get_all_stats(reg)
    mdata     = student['attendance'].get(month, {'dates':[], 'daily':{}})
    ms        = get_stats(reg, month)
    per_month = {m: get_stats(reg, m) for m in months}
    return render_template('student_detail.html',
        student=student, reg=reg, month=month, months=months,
        ov=ov, mdata=mdata, ms=ms, per_month=per_month)

@app.route('/admin/upload', methods=['POST'])
@admin_required
def upload_attendance():
    global STUDENTS
    f = request.files.get('file')
    if not f or not f.filename:
        return redirect(url_for('admin_dashboard', tab='upload',
                                upload_error='No file selected.'))
    if not f.filename.lower().endswith(('.xlsx','.xls')):
        return redirect(url_for('admin_dashboard', tab='upload',
                                upload_error='Please upload a valid .xlsx or .xls file.'))
    try:
        new_students = parse_excel(f.read())
    except Exception as e:
        return redirect(url_for('admin_dashboard', tab='upload',
                                upload_error=f'Failed to parse file: {e}'))
    if not new_students:
        return redirect(url_for('admin_dashboard', tab='upload',
                                upload_error='No valid student data found. Please check the file format.'))
    with open(DATA_PATH, 'w') as fp:
        json.dump(new_students, fp)
    STUDENTS = new_students
    months_found = get_months()
    info = f"Loaded {len(new_students)} students across {len(months_found)} month(s): {', '.join(months_found)}"
    return redirect(url_for('admin_dashboard', tab='upload',
                            upload_success='1', upload_info=info))

if __name__ == '__main__':
    init_db()
    months = get_months()
    print(f"\n✅ Attendance Portal running")
    print(f"Loaded {len(STUDENTS)} students | Months: {', '.join(months)}\n")

    app.run(host="0.0.0.0", port=10000)