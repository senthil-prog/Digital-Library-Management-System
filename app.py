from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db, init_db
from datetime import date
from functools import wraps

app = Flask(__name__)
app.secret_key = "library-management-secret-key"

init_db()


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "admin" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    if "admin" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin"] = username
            return redirect(url_for("dashboard"))

        flash("Invalid username or password")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()

    books = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    members = conn.execute(
        "SELECT COUNT(*) FROM members"
    ).fetchone()[0]

    issued = conn.execute(
        "SELECT COUNT(*) FROM transactions WHERE status='Issued'"
    ).fetchone()[0]

    available = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM books"
    ).fetchone()[0]

    recent = conn.execute("""
        SELECT t.*, b.title, m.name
        FROM transactions t
        JOIN books b ON t.book_id=b.id
        JOIN members m ON t.member_id=m.id
        ORDER BY t.id DESC LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        books=books,
        members=members,
        issued=issued,
        available=available,
        recent=recent
    )


@app.route("/books", methods=["GET", "POST"])
@login_required
def books():
    conn = get_db()

    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        category = request.form["category"]
        quantity = int(request.form["quantity"])

        conn.execute("""
            INSERT INTO books(title, author, category, quantity)
            VALUES (?, ?, ?, ?)
        """, (title, author, category, quantity))

        conn.commit()
        flash("Book added successfully!")

    search = request.args.get("search", "")

    book_list = conn.execute("""
        SELECT * FROM books
        WHERE title LIKE ? OR author LIKE ? OR category LIKE ?
        ORDER BY id DESC
    """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()

    conn.close()

    return render_template("books.html", books=book_list, search=search)


@app.route("/edit_book/<int:id>", methods=["POST"])
@login_required
def edit_book(id):
    title = request.form["title"]
    author = request.form["author"]
    category = request.form["category"]
    quantity = int(request.form["quantity"])

    conn = get_db()
    conn.execute("""
        UPDATE books
        SET title=?, author=?, category=?, quantity=?
        WHERE id=?
    """, (title, author, category, quantity, id))

    conn.commit()
    conn.close()

    flash("Book updated!")
    return redirect(url_for("books"))


@app.route("/delete_book/<int:id>")
@login_required
def delete_book(id):
    conn = get_db()

    active = conn.execute("""
        SELECT COUNT(*) FROM transactions
        WHERE book_id=? AND status='Issued'
    """, (id,)).fetchone()[0]

    if active:
        flash("Cannot delete a book that is currently issued.")
    else:
        conn.execute("DELETE FROM transactions WHERE book_id=?", (id,))
        conn.execute("DELETE FROM books WHERE id=?", (id,))
        conn.commit()
        flash("Book deleted!")

    conn.close()
    return redirect(url_for("books"))


@app.route("/members", methods=["GET", "POST"])
@login_required
def members():
    conn = get_db()

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]

        try:
            conn.execute(
                "INSERT INTO members(name, email) VALUES (?, ?)",
                (name, email)
            )
            conn.commit()
            flash("Member added successfully!")
        except Exception:
            flash("Email already exists.")

    member_list = conn.execute(
        "SELECT * FROM members ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template("members.html", members=member_list)


@app.route("/delete_member/<int:id>")
@login_required
def delete_member(id):
    conn = get_db()

    active = conn.execute("""
        SELECT COUNT(*) FROM transactions
        WHERE member_id=? AND status='Issued'
    """, (id,)).fetchone()[0]

    if active:
        flash("Member has an active issued book.")
    else:
        conn.execute("DELETE FROM transactions WHERE member_id=?", (id,))
        conn.execute("DELETE FROM members WHERE id=?", (id,))
        conn.commit()
        flash("Member deleted!")

    conn.close()
    return redirect(url_for("members"))


@app.route("/transactions")
@login_required
def transactions():
    conn = get_db()

    records = conn.execute("""
        SELECT t.*, b.title, m.name
        FROM transactions t
        JOIN books b ON t.book_id=b.id
        JOIN members m ON t.member_id=m.id
        ORDER BY t.id DESC
    """).fetchall()

    book_list = conn.execute(
        "SELECT * FROM books WHERE quantity > 0"
    ).fetchall()

    member_list = conn.execute(
        "SELECT * FROM members"
    ).fetchall()

    conn.close()

    return render_template(
        "transactions.html",
        records=records,
        books=book_list,
        members=member_list
    )


@app.route("/issue", methods=["POST"])
@login_required
def issue():
    book_id = request.form["book_id"]
    member_id = request.form["member_id"]

    conn = get_db()

    book = conn.execute(
        "SELECT quantity FROM books WHERE id=?", (book_id,)
    ).fetchone()

    member = conn.execute(
        "SELECT id FROM members WHERE id=?", (member_id,)
    ).fetchone()

    if book and member and book["quantity"] > 0:
        conn.execute("""
            INSERT INTO transactions(book_id, member_id, issue_date)
            VALUES (?, ?, ?)
        """, (book_id, member_id, str(date.today())))

        conn.execute(
            "UPDATE books SET quantity=quantity-1 WHERE id=?",
            (book_id,)
        )

        conn.commit()
        flash("Book issued successfully!")
    else:
        flash("Invalid member or book unavailable.")

    conn.close()
    return redirect(url_for("transactions"))


@app.route("/return/<int:id>")
@login_required
def return_book(id):
    conn = get_db()

    record = conn.execute("""
        SELECT * FROM transactions
        WHERE id=? AND status='Issued'
    """, (id,)).fetchone()

    if record:
        conn.execute("""
            UPDATE transactions
            SET status='Returned', return_date=?
            WHERE id=?
        """, (str(date.today()), id))

        conn.execute(
            "UPDATE books SET quantity=quantity+1 WHERE id=?",
            (record["book_id"],)
        )

        conn.commit()
        flash("Book returned successfully!")
    else:
        flash("Transaction not found or already returned.")

    conn.close()
    return redirect(url_for("transactions"))


if __name__ == "__main__":
    app.run(debug=True)