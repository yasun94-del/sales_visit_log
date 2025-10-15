from flask import Flask, render_template, request, redirect, jsonify, Response
import sqlite3

DB_PATH = 'sales_visit_log.db'
app = Flask(__name__)

# ---------- Database Connection ----------
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- Ensure Tables Exist ----------
def ensure_tables():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS agencies (
            agency_id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_name TEXT NOT NULL,
            location TEXT,
            phone TEXT,
            email TEXT,
            type TEXT,
            notes TEXT
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS staff (
            staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_name TEXT NOT NULL,
            designation TEXT,
            phone TEXT,
            email TEXT,
            agency_id INTEGER,
            FOREIGN KEY (agency_id) REFERENCES agencies(agency_id)
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS visits (
            visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_date TEXT,
            agency_id INTEGER,
            purpose TEXT,
            remarks TEXT,
            follow_up TEXT,
            sales_rep TEXT,
            sales_type TEXT DEFAULT 'Visit',
            FOREIGN KEY (agency_id) REFERENCES agencies(agency_id)
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS visit_staff (
            visit_id INTEGER,
            staff_id INTEGER,
            FOREIGN KEY (visit_id) REFERENCES visits (visit_id),
            FOREIGN KEY (staff_id) REFERENCES staff (staff_id)
        );
    ''')
    conn.commit()
    conn.close()

ensure_tables()

# ---------- Home / Dashboard ----------
@app.route('/', methods=('GET', 'POST'))
def index():
    conn = get_db_connection()
    agency_filter = request.args.get('agency_id')
    staff_filter = request.args.get('staff_id')
    date_filter = request.args.get('visit_date')

    visits = conn.execute('''
        SELECT
            v.visit_id, v.visit_date, v.purpose, v.remarks, v.follow_up, v.sales_rep, v.sales_type,
            a.agency_name,
            (SELECT group_concat(s.staff_name, ', ')
             FROM visit_staff vs
             JOIN staff s ON vs.staff_id = s.staff_id
             WHERE vs.visit_id = v.visit_id) AS staff_names
        FROM visits v
        LEFT JOIN agencies a ON v.agency_id = a.agency_id
        ORDER BY v.visit_date DESC
    ''').fetchall()

    # Filters
    if agency_filter:
        visits = [v for v in visits if v['agency_name'] == agency_filter]
    if staff_filter:
        visits = [v for v in visits if v['staff_names'] and staff_filter in v['staff_names']]
    if date_filter:
        visits = [v for v in visits if v['visit_date'] == date_filter]

    agencies = conn.execute('SELECT * FROM agencies ORDER BY agency_name').fetchall()
    staff_list = conn.execute('SELECT * FROM staff ORDER BY staff_name').fetchall()
    conn.close()
    return render_template('index.html', visits=visits, agencies=agencies, staff_list=staff_list,
                           agency_filter=agency_filter, staff_filter=staff_filter, date_filter=date_filter)

# ---------- Agency Routes ----------
@app.route('/add-agency', methods=('GET', 'POST'))
def add_agency():
    if request.method == 'POST':
        agency_name = request.form['agency_name']
        location = request.form.get('location')
        phone = request.form.get('phone')
        email = request.form.get('email')
        type_ = request.form.get('type')
        notes = request.form.get('notes')
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO agencies (agency_name, location, phone, email, type, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (agency_name, location, phone, email, type_, notes))
        conn.commit()
        conn.close()
        return redirect('/list-agencies')
    return render_template('add_agency.html')

@app.route('/list-agencies')
def list_agencies():
    conn = get_db_connection()
    agencies = conn.execute('SELECT * FROM agencies ORDER BY agency_name').fetchall()
    conn.close()
    return render_template('list_agencies.html', agencies=agencies)

@app.route('/edit-agency/<int:agency_id>', methods=('GET', 'POST'))
def edit_agency(agency_id):
    conn = get_db_connection()
    agency = conn.execute('SELECT * FROM agencies WHERE agency_id = ?', (agency_id,)).fetchone()
    if request.method == 'POST':
        agency_name = request.form['agency_name']
        location = request.form.get('location')
        phone = request.form.get('phone')
        email = request.form.get('email')
        type_ = request.form.get('type')
        notes = request.form.get('notes')
        conn.execute('''
            UPDATE agencies
            SET agency_name = ?, location = ?, phone = ?, email = ?, type = ?, notes = ?
            WHERE agency_id = ?
        ''', (agency_name, location, phone, email, type_, notes, agency_id))
        conn.commit()
        conn.close()
        return redirect('/list-agencies')
    conn.close()
    return render_template('edit_agency.html', agency=agency)

@app.route('/delete-agency/<int:agency_id>', methods=('POST',))
def delete_agency(agency_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM agencies WHERE agency_id = ?', (agency_id,))
    conn.commit()
    conn.close()
    return redirect('/list-agencies')

# ---------- Staff Routes ----------
@app.route('/add-staff', methods=('GET', 'POST'))
def add_staff():
    conn = get_db_connection()
    agencies = conn.execute('SELECT * FROM agencies ORDER BY agency_name').fetchall()
    if request.method == 'POST':
        staff_name = request.form['staff_name']
        designation = request.form.get('designation')
        phone = request.form.get('phone')
        email = request.form.get('email')
        agency_id = request.form.get('agency_id') or None
        conn.execute('''
            INSERT INTO staff (staff_name, designation, phone, email, agency_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (staff_name, designation, phone, email, agency_id))
        conn.commit()
        conn.close()
        return redirect('/list-staff')
    conn.close()
    return render_template('add_staff.html', agencies=agencies)

@app.route('/list-staff')
def list_staff():
    conn = get_db_connection()
    staff_list = conn.execute('''
        SELECT s.*, a.agency_name
        FROM staff s
        LEFT JOIN agencies a ON s.agency_id = a.agency_id
        ORDER BY s.staff_name
    ''').fetchall()
    conn.close()
    return render_template('list_staff.html', staff_list=staff_list)

@app.route('/edit-staff/<int:staff_id>', methods=('GET', 'POST'))
def edit_staff(staff_id):
    conn = get_db_connection()
    staff_member = conn.execute('SELECT * FROM staff WHERE staff_id = ?', (staff_id,)).fetchone()
    agencies = conn.execute('SELECT * FROM agencies ORDER BY agency_name').fetchall()
    if request.method == 'POST':
        staff_name = request.form['staff_name']
        designation = request.form.get('designation')
        phone = request.form.get('phone')
        email = request.form.get('email')
        agency_id = request.form.get('agency_id') or None
        conn.execute('''
            UPDATE staff
            SET staff_name = ?, designation = ?, phone = ?, email = ?, agency_id = ?
            WHERE staff_id = ?
        ''', (staff_name, designation, phone, email, agency_id, staff_id))
        conn.commit()
        conn.close()
        return redirect('/list-staff')
    conn.close()
    return render_template('edit_staff.html', staff=staff_member, agencies=agencies)

@app.route('/delete-staff/<int:staff_id>', methods=('POST',))
def delete_staff(staff_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM visit_staff WHERE staff_id = ?', (staff_id,))
    conn.execute('DELETE FROM staff WHERE staff_id = ?', (staff_id,))
    conn.commit()
    conn.close()
    return redirect('/list-staff')

# ---------- Visit Routes ----------
@app.route('/add-visit', methods=('GET', 'POST'))
def add_visit():
    conn = get_db_connection()
    agencies = conn.execute('SELECT * FROM agencies ORDER BY agency_name').fetchall()
    all_staff = conn.execute('SELECT * FROM staff ORDER BY staff_name').fetchall()
    if request.method == 'POST':
        visit_date = request.form['visit_date']
        agency_id = request.form.get('agency_id') or None
        purpose = request.form.get('purpose')
        remarks = request.form.get('remarks')
        follow_up = request.form.get('follow_up')
        sales_rep = request.form.get('sales_rep')
        sales_type = request.form.get('sales_type')
        staff_ids = request.form.getlist('staff_ids')

        cur = conn.cursor()
        cur.execute('''
            INSERT INTO visits (visit_date, agency_id, purpose, remarks, follow_up, sales_rep, sales_type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (visit_date, agency_id, purpose, remarks, follow_up, sales_rep, sales_type))
        visit_id = cur.lastrowid

        for sid in staff_ids:
            if sid:
                conn.execute('INSERT INTO visit_staff (visit_id, staff_id) VALUES (?, ?)', (visit_id, sid))

        conn.commit()
        conn.close()
        return redirect('/list-visits')
    conn.close()
    return render_template('add_visit.html', agencies=agencies, all_staff=all_staff)

@app.route('/list-visits')
def list_visits():
    conn = get_db_connection()
    visits = conn.execute('''
        SELECT v.visit_id, v.visit_date, v.purpose, v.remarks, v.follow_up, v.sales_rep, v.sales_type,
               a.agency_name,
               (SELECT group_concat(s.staff_name, ', ')
                FROM visit_staff vs
                JOIN staff s ON vs.staff_id = s.staff_id
                WHERE vs.visit_id = v.visit_id) AS staff_names
        FROM visits v
        LEFT JOIN agencies a ON v.agency_id = a.agency_id
        ORDER BY v.visit_date DESC
    ''').fetchall()
    conn.close()
    return render_template('list_visits.html', visits=visits)

# ---------- Run App ----------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
