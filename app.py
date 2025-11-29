from flask import Flask, render_template, request, redirect, url_for, flash, session
import json, os, random, smtplib
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = 'studentdatasecret'

DATA_FILE = os.path.join('database', 'student.json')
ADMIN_FILE = os.path.join('database', 'admin.json')
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)



def load_students():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w') as f: json.dump([], f)
        return []
    with open(DATA_FILE, 'r') as f: return json.load(f)

def save_students(students):
    with open(DATA_FILE, 'w') as f: json.dump(students, f, indent=2)

def generate_otp(): return str(random.randint(100000, 999999))

import smtplib
from email.mime.text import MIMEText

def send_otp(email, otp):
    sender_email = "absarabsar9677@gmail.com"
    app_password = "allw wgsg pjxv lhko"  

    subject = "Your OTP Code"
    body = f"Your OTP code is {otp}"

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = email  

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, app_password)
            server.sendmail(sender_email, email, msg.as_string())  
        print("✅ OTP sent successfully!")
    except Exception as e:
        print("❌ Email not sent. Error:", e)

@app.route('/')
def welcome(): return render_template('welcome.html')

@app.route('/student_login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        id = request.form.get('id')
        password = request.form.get('password')
        student = next((s for s in load_students() if s['id'] == id and s['password'] == password), None)
        if student: return render_template('registered.html', student=student)
        flash('Invalid ID or Password')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        student = {k: request.form.get(k) for k in [
            'id','name','age','gender','email','password','college_name','degree',
            'year_of_study','field_of_study','contact_number','date_of_birth','address']}
        student['photo'] = ''
        photo = request.files.get('photo')
        if photo and photo.filename:
            photo_filename = f"{student['id']}.jpg"
            photo.save(os.path.join(UPLOAD_FOLDER, photo_filename))
            student['photo'] = photo_filename
        students = load_students()
        if any(s['id']==student['id'] for s in students):
            flash('Student ID already registered'); return redirect(url_for('register'))
        students.append(student); save_students(students)
        flash('Registered successfully!'); return redirect(url_for('student_login'))
    return render_template('register.html')


@app.route('/forget', methods=['GET', 'POST'])
def forget():
    if request.method == 'POST':
        email_input = request.form.get('email','').strip().lower()
        student = next((s for s in load_students() if s['email'].strip().lower()==email_input), None)
        if student:
            otp = generate_otp(); send_otp(student['email'], otp)
            flash('OTP sent to your email.')
            return render_template('verify_otp.html', student=student, otp=otp)
        flash('Email not found.')
    return render_template('forget.html')


@app.route('/verify_otp/<string:id>', methods=['POST'])
def verify_otp_route(id):
    student = next((s for s in load_students() if s['id']==id), None)
    if request.form.get('entered_otp') == request.form.get('otp'):
        return render_template('show_password.html', student=student)
    flash('Invalid OTP. Try again.'); return render_template('verify_otp.html', student=student, otp=request.form.get('otp'))

def load_admin():
    os.makedirs(os.path.dirname(ADMIN_FILE), exist_ok=True)
    if os.path.exists(ADMIN_FILE):
        with open(ADMIN_FILE,'r') as f: return json.load(f)
    default_admin = {"username":"admin","password":"admin123","email":"absarabsar9677@gmail.com"}
    with open(ADMIN_FILE,'w') as f: json.dump(default_admin,f,indent=2)
    return default_admin

def save_admin(admin_data):
    os.makedirs(os.path.dirname(ADMIN_FILE), exist_ok=True)
    with open(ADMIN_FILE,'w') as f: json.dump(admin_data,f,indent=2)


@app.route('/admin_login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        username, password = request.form.get('username'), request.form.get('password')
        admin_data = load_admin()
        if username==admin_data['username'] and password==admin_data['password']:
            return render_template('student_board.html', students=load_students())
        flash('Invalid admin credentials.')
    return render_template('admin_login.html')


@app.route('/admin_register', methods=['GET','POST'])
def admin_register():
    if request.method=='POST':
        admin_data = {k: request.form.get(k) for k in ['admin_id','username','email','password']}
        save_admin(admin_data); flash('Admin registered successfully!'); return redirect(url_for('admin_login'))
    return render_template('admin_register.html')


@app.route('/student_board')
def student_board(): return render_template('student_board.html', students=load_students())


@app.route('/view/<string:id>')
def view(id):
    student = next((s for s in load_students() if s['id']==id), None)
    if student: return render_template('view.html', student=student)
    flash('Student not found.'); return redirect(url_for('student_board'))


@app.route('/update/<string:id>', methods=['GET','POST'])
def update(id):
    students = load_students()
    student = next((s for s in students if s['id']==id), None)
    if not student: flash('Student not found.'); return redirect(url_for('student_board'))
    if request.method=='POST':
        for key in ['name','age','gender','email','password','college_name','degree','year_of_study','field_of_study','contact_number','date_of_birth','address']:
            student[key] = request.form.get(key)
        photo = request.files.get('photo')
        if photo and photo.filename:
            student['photo'] = f"{id}.jpg"; photo.save(os.path.join(UPLOAD_FOLDER, student['photo']))
        save_students(students); flash('Student updated successfully.'); return redirect(url_for('student_board'))
    return render_template('update.html', student=student)


@app.route('/delete/<string:id>')
def delete(id):
    students = [s for s in load_students() if s['id']!=id]
    save_students(students); flash('Student deleted successfully.'); return redirect(url_for('student_board'))


@app.route('/admin_forgot_password', methods=['GET','POST'])
def admin_forgot_password():
    if request.method=='POST':
        email_input = request.form.get('email','').strip().lower()
        admin_data = load_admin()
        if email_input==admin_data['email'].lower():
            otp = generate_otp(); send_otp(admin_data['email'], otp)
            session['admin_reset_otp'], session['admin_reset_email'] = otp, admin_data['email']
            flash("OTP sent. Verify below."); return redirect(url_for('admin_verify_otp'))
        flash("Admin email not found.")
    return render_template('admin_forgot_password.html')


@app.route('/admin_verify_otp', methods=['GET','POST'])
def admin_verify_otp():
    if request.method=='POST':
        entered_otp = request.form.get('otp')
        if entered_otp==session.get('admin_reset_otp'):
            session['otp_verified'] = True; flash("OTP verified."); return redirect(url_for('admin_reset_password'))
        flash("Invalid OTP. Try again.")
    return render_template('admin_verify_otp.html')


@app.route('/admin_reset_password', methods=['GET','POST'])
def admin_reset_password():
    if not session.get('otp_verified'):
        flash("You must verify OTP first."); return redirect(url_for('admin_forgot_password'))
    if request.method=='POST':
        new_password = request.form.get('password'); confirm_password = request.form.get('confirm_password')
        if new_password != confirm_password: flash("Passwords do not match."); return redirect(url_for('admin_reset_password'))
        admin_data = load_admin(); admin_data['password'] = new_password; save_admin(admin_data)
        session.pop('admin_reset_otp', None); session.pop('admin_reset_email', None); session.pop('otp_verified', None)
        flash("Password reset successfully."); return redirect(url_for('admin_login'))
    return render_template('admin_reset_password.html')

if __name__ == '__main__':
    app.run(debug=True)
