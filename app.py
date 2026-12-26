from datetime import datetime, timezone
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

app = Flask(__name__)

app.config["SECRET_KEY"] = "change-this-later"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///student.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Student model
class Student(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  name = db.Column(db.String(100), nullable=False)
  email = db.Column(
      db.String(120), unique=True, nullable=False
  )  # Added unique=True
  course = db.Column(db.String(100), nullable=False)
  phone = db.Column(db.String(20), nullable=False)
  created_at = db.Column(
      db.DateTime,  # Fixed capitalization: DateTime
      default=lambda: datetime.now(timezone.utc),
      nullable=False,
  )


# Validation and normalization from data
def get_student_data():
  name = request.form.get("name", "").strip()
  email = request.form.get("email", "").strip()
  course = request.form.get("course", "").strip()
  phone = request.form.get("phone", "").strip()

  # All returns now return a 2-item tuple: (data, error)
  if not all([name, email, course, phone]):
    return None, "All fields are required!"
  if len(name) > 100:
    return None, "Name must be 100 characters or less!"
  if len(email) > 120 or "@" not in email:
    return None, "Please enter a valid Email!"
  if len(course) > 100:
    return None, "Course must be 100 characters or less!"
  if len(phone) > 20:
    return None, "Phone must be 20 characters or less!"

  return {"name": name, "email": email, "course": course, "phone": phone}, None


# List, search and pagination
@app.route("/")
def index():
  return redirect(url_for("list_students"))


@app.route("/students")
def list_students():
  q = request.args.get("q", "").strip()  # Fixed: strip() instead of strips()
  page = request.args.get("page", 1, type=int)
  per_page = 10
  if page is None or page < 1:
    page = 1
  stmt = select(Student)
  if q:
    pattern = f"%{q}%"
    stmt = stmt.where(
        or_(
            Student.name.ilike(pattern),
            Student.email.ilike(pattern),
            Student.course.ilike(pattern),
        )
    )
  stmt = stmt.order_by(Student.id.desc())
  pagination = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
  return render_template(
      "student.html", pagination=pagination, students=pagination.items, q=q
  )


# Create students
@app.route("/students/add", methods=["POST", "GET"])
def add_student():
  if request.method == "POST":
    data, error = get_student_data()
    if error:
      flash(error, "danger")  # Fixed category
      return render_template("student_form.html", student=None)  # Fixed template
    student = Student(**data)
    db.session.add(student)
    try:
      db.session.commit()
    except IntegrityError:
      db.session.rollback()
      flash("This Email ID is already registered!", "danger")
      return render_template("student_form.html", student=None)
    flash("Student added successfully!", "success")
    return redirect(url_for("list_students"))
  return render_template("student_form.html", student=None)


# Update student
@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def edit_student(student_id):
  student = db.get_or_404(Student, student_id)
  if request.method == "POST":
    data, error = get_student_data()
    if error:
      flash(error, "danger")  # Fixed category
      return render_template(
          "student_form.html", student=student
      )  # Fixed template
    for key, value in data.items():
      setattr(student, key, value)
    try:
      db.session.commit()
    except IntegrityError:
      db.session.rollback()
      flash("This Email ID is already registered!", "danger")
      return render_template("student_form.html", student=student)
    flash("Student updated successfully!", "success")  # Fixed message
    return redirect(url_for("list_students"))
  return render_template("student_form.html", student=student)


# Delete student
@app.route(
    "/students/<int:student_id>/delete", methods=["POST"]
)  # Added leading /
def delete_student(student_id):
  student = db.get_or_404(Student, student_id)
  db.session.delete(student)
  db.session.commit()
  flash("Student deleted successfully!", "success")
  return redirect(url_for("list_students"))

with app.app_context():
  db.create_all()

if __name__ == "__main__":
  app.run(debug=True)