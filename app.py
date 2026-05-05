import os
from functools import wraps

from flask import (
    Flask, jsonify, render_template, request,
    redirect, url_for, flash, session, g
)
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

# ---------------- Config / DB ----------------
load_dotenv()

db_config = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DB", "tourism_db"),
}

pool = pooling.MySQLConnectionPool(pool_name="tourism_pool", pool_size=5, **db_config)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev_key")


# ---------------- Demo Role Switch (no passwords) ----------------
@app.before_request
def inject_role():
    # Default "User" view; toggle via /role/user or /role/admin
    g.role = session.get("demo_role", "user")

def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if g.role != "admin":
            flash("Admin action — switch to Admin view to continue.", "danger")
            return redirect(url_for("sites_page"))
        return fn(*a, **kw)
    return wrapper

@app.route("/role/<role>")
def set_role(role):
    session["demo_role"] = "admin" if role == "admin" else "user"
    flash(f"Switched to {session['demo_role']} view.", "success")
    return redirect(request.referrer or url_for("sites_page"))


# ---------------- Health & API ----------------
@app.route("/pingdb")
def pingdb():
    try:
        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close(); conn.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/top_sites")
def api_top_sites():
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT s.site_id, s.name, COUNT(b.booking_id) AS bookings
        FROM Sites s
        LEFT JOIN Tours t ON t.site_id = s.site_id
        LEFT JOIN Bookings b ON b.tour_id = t.tour_id
            AND b.status IN ('Pending','Confirmed')
        GROUP BY s.site_id, s.name
        ORDER BY bookings DESC, s.name
        LIMIT 5
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


# ---------------- HTML: Sites (Admin creates/edits) ----------------
@app.route("/")
def sites_page():
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT site_id, name, location, description FROM Sites ORDER BY site_id DESC")
    sites = cur.fetchall()
    cur.close(); conn.close()
    return render_template("sites.html", sites=sites, active_page="sites")

@app.route("/sites/new", methods=["GET", "POST"])
@admin_required
def site_create():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        location = request.form.get("location","").strip()
        description = request.form.get("description","").strip()
        if not name or not location:
            flash("Name and Location are required.", "danger")
            return redirect(url_for("site_create"))
        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO Sites (name, location, description) VALUES (%s,%s,%s)",
            (name, location, description)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Site created.", "success")
        return redirect(url_for("sites_page"))
    return render_template("site_form.html", mode="create", site=None, active_page="sites")

@app.route("/sites/<int:site_id>/edit", methods=["GET", "POST"])
@admin_required
def site_edit(site_id):
    if request.method == "POST":
        name = request.form.get("name","").strip()
        location = request.form.get("location","").strip()
        description = request.form.get("description","").strip()
        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE Sites SET name=%s, location=%s, description=%s WHERE site_id=%s",
            (name, location, description, site_id)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Site updated.", "success")
        return redirect(url_for("sites_page"))

    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Sites WHERE site_id=%s", (site_id,))
    site = cur.fetchone()
    cur.close(); conn.close()
    if not site:
        flash("Site not found.", "danger")
        return redirect(url_for("sites_page"))
    return render_template("site_form.html", mode="edit", site=site, active_page="sites")

@app.route("/sites/<int:site_id>/delete", methods=["POST"])
@admin_required
def site_delete(site_id):
    conn = pool.get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Sites WHERE site_id=%s", (site_id,))
        conn.commit()
        flash("Site deleted.", "success")
    except mysql.connector.Error as e:
        flash(f"Cannot delete site (tours/bookings depend on it): {e.msg}", "danger")
    finally:
        cur.close(); conn.close()
    return redirect(url_for("sites_page"))


# ---------------- HTML: Tours (Admin only) ----------------
@app.route("/tours")
def tours_page():
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT t.tour_id, t.tour_name, t.price, t.available_dates,
               s.site_id, s.name AS site_name
        FROM Tours t
        JOIN Sites s ON s.site_id = t.site_id
        ORDER BY t.tour_id DESC
    """)
    tours = cur.fetchall()
    cur.execute("SELECT site_id, name FROM Sites ORDER BY name")
    site_opts = cur.fetchall()
    cur.close(); conn.close()
    return render_template("tours.html", tours=tours, site_opts=site_opts, active_page="tours")

@app.route("/tours/new", methods=["GET","POST"])
@admin_required
def tour_create():
    if request.method == "POST":
        site_id = request.form.get("site_id")
        tour_name = request.form.get("tour_name","").strip()
        price = request.form.get("price")
        available_dates = request.form.get("available_dates","").strip()
        if not site_id or not tour_name or not price:
            flash("Site, Tour name, and Price are required.", "danger")
            return redirect(url_for("tour_create"))
        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO Tours (site_id, tour_name, price, available_dates) VALUES (%s,%s,%s,%s)",
            (site_id, tour_name, price, available_dates)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Tour created.", "success")
        return redirect(url_for("tours_page"))

    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT site_id, name FROM Sites ORDER BY name")
    site_opts = cur.fetchall()
    cur.close(); conn.close()
    return render_template("tour_form.html", mode="create", tour=None, site_opts=site_opts, active_page="tours")

@app.route("/tours/<int:tour_id>/edit", methods=["GET","POST"])
@admin_required
def tour_edit(tour_id):
    if request.method == "POST":
        site_id = request.form.get("site_id")
        tour_name = request.form.get("tour_name","").strip()
        price = request.form.get("price")
        available_dates = request.form.get("available_dates","").strip()
        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE Tours SET site_id=%s, tour_name=%s, price=%s, available_dates=%s WHERE tour_id=%s",
            (site_id, tour_name, price, available_dates, tour_id)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Tour updated.", "success")
        return redirect(url_for("tours_page"))

    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Tours WHERE tour_id=%s", (tour_id,))
    tour = cur.fetchone()
    cur.execute("SELECT site_id, name FROM Sites ORDER BY name")
    site_opts = cur.fetchall()
    cur.close(); conn.close()
    if not tour:
        flash("Tour not found.", "danger")
        return redirect(url_for("tours_page"))
    return render_template("tour_form.html", mode="edit", tour=tour, site_opts=site_opts, active_page="tours")

@app.route("/tours/<int:tour_id>/delete", methods=["POST"])
@admin_required
def tour_delete(tour_id):
    conn = pool.get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Tours WHERE tour_id=%s", (tour_id,))
        conn.commit()
        flash("Tour deleted.", "success")
    except mysql.connector.Error as e:
        flash(f"Cannot delete tour (bookings may depend on it): {e.msg}", "danger")
    finally:
        cur.close(); conn.close()
    return redirect(url_for("tours_page"))


# ---------------- HTML: Bookings ----------------
@app.route("/bookings", methods=["GET", "POST"])
def bookings_page():
    if request.method == "POST":
        # Only USERS can create bookings
        if g.role != "user":
            flash("Only users can create bookings. Switch to User view.", "danger")
            return redirect(url_for("bookings_page"))

        user_id = request.form.get("user_id")
        tour_id = request.form.get("tour_id")
        booking_date = request.form.get("booking_date")
        status = request.form.get("status", "Pending")

        if not user_id or not tour_id or not booking_date:
            flash("User, Tour, and Date are required.", "danger")
            return redirect(url_for("bookings_page"))

        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO Bookings (user_id, tour_id, booking_date, status) VALUES (%s,%s,%s,%s)",
            (user_id, tour_id, booking_date, status)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Booking created.", "success")
        return redirect(url_for("bookings_page"))

    # GET: list bookings + dropdown options
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT b.*, u.name AS user_name, t.tour_name, s.name AS site_name
        FROM Bookings b
        JOIN Users u ON u.user_id=b.user_id
        JOIN Tours t ON t.tour_id=b.tour_id
        JOIN Sites s ON s.site_id=t.site_id
        ORDER BY b.booking_id DESC
    """)
    bookings = cur.fetchall()
    cur.execute("SELECT user_id, name FROM Users ORDER BY name")
    user_opts = cur.fetchall()
    cur.execute("SELECT tour_id, tour_name FROM Tours ORDER BY tour_id DESC")
    tour_opts = cur.fetchall()
    cur.close(); conn.close()
    return render_template("bookings.html",
                           bookings=bookings,
                           user_opts=user_opts,
                           tour_opts=tour_opts,
                           active_page="bookings")

@app.route("/bookings/<int:booking_id>/status", methods=["POST"])
@admin_required
def update_booking_status(booking_id):
    status = request.form.get("status", "Pending")
    conn = pool.get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE Bookings SET status=%s WHERE booking_id=%s", (status, booking_id))
    conn.commit()
    cur.close(); conn.close()
    flash("Booking updated.", "success")
    return redirect(url_for("bookings_page"))

@app.route("/bookings/<int:booking_id>/delete", methods=["POST"])
@admin_required
def booking_delete(booking_id):
    conn = pool.get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM Bookings WHERE booking_id=%s", (booking_id,))
    conn.commit()
    cur.close(); conn.close()
    flash("Booking deleted.", "success")
    return redirect(url_for("bookings_page"))


# ---------------- HTML: Feedback ----------------
@app.route("/feedback", methods=["GET", "POST"])
def feedback_page():
    if request.method == "POST":
        # Only USERS can add feedback
        if g.role != "user":
            flash("Only users can add feedback. Switch to User view.", "danger")
            return redirect(url_for("feedback_page"))

        user_id = request.form.get("user_id")
        site_id = request.form.get("site_id")
        rating = request.form.get("rating")
        comments = request.form.get("comments","").strip()

        if not user_id or not site_id or not rating:
            flash("User, Site, and Rating are required.", "danger")
            return redirect(url_for("feedback_page"))

        conn = pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO Feedback (user_id, site_id, rating, comments) VALUES (%s,%s,%s,%s)",
            (user_id, site_id, rating, comments)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Feedback added.", "success")
        return redirect(url_for("feedback_page"))

    # GET: list feedback + dropdown options
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT f.*, u.name AS user_name, s.name AS site_name
        FROM Feedback f
        JOIN Users u ON u.user_id=f.user_id
        JOIN Sites s ON s.site_id=f.site_id
        ORDER BY f.feedback_id DESC
    """)
    rows = cur.fetchall()
    cur.execute("SELECT user_id, name FROM Users ORDER BY name")
    user_opts = cur.fetchall()
    cur.execute("SELECT site_id, name FROM Sites ORDER BY name")
    site_opts = cur.fetchall()
    cur.close(); conn.close()
    return render_template("feedback.html",
                           feedback=rows,
                           user_opts=user_opts,
                           site_opts=site_opts,
                           active_page="feedback")

@app.route("/feedback/<int:feedback_id>/delete", methods=["POST"])
@admin_required
def feedback_delete(feedback_id):
    conn = pool.get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM Feedback WHERE feedback_id=%s", (feedback_id,))
    conn.commit()
    cur.close(); conn.close()
    flash("Feedback deleted.", "success")
    return redirect(url_for("feedback_page"))


# ---------------- Main ----------------
if __name__ == "__main__":
    app.run(debug=True)
