# 🌍 Tourism & Cultural Heritage Management System (TCHMS)

A full-stack web application designed to manage tourism sites, tours, bookings, and visitor feedback. The system connects a Flask backend with a MySQL database and a responsive HTML/CSS frontend to provide a complete tourism management platform.

---

## 📌 Overview

The Tourism & Cultural Heritage Management System (TCHMS) is built to simplify tourism operations by allowing users to explore destinations, book tours, and share feedback while enabling administrators to manage all system data efficiently.

It is a full-stack application with:
- Frontend (User Interface)
- Backend (Business Logic)
- Database (Data Storage)

---

## ⚙️ Tech Stack

**Frontend:**
- HTML5
- CSS3
- Bootstrap
- Jinja2 Templates

**Backend:**
- Python 3
- Flask Framework

**Database:**
- MySQL
- mysql-connector-python

**Tools:**
- Visual Studio Code
- MySQL Workbench

---

## 🏗 Features

### 👤 User Side
- View tourism sites and tours
- Book tours
- Submit feedback
- View personal booking history

### 🛠 Admin Side
- Add, update, delete sites
- Manage tours
- Approve and update bookings
- Manage feedback
- Access dashboard with full control

---

## 🗃 Database Design

The system includes five main tables:

- **Users** → Stores user details and roles (Admin/User)
- **Sites** → Tourism site information
- **Tours** → Tour details linked with sites
- **Bookings** → Tracks user bookings and status
- **Feedback** → Stores user reviews and ratings

Relationships are handled using foreign keys to maintain data integrity.

---

## 🔄 CRUD Operations

The system supports full CRUD functionality:

- **Create:** Add bookings, tours, sites, feedback
- **Read:** Display all data dynamically on UI
- **Update:** Modify bookings, tours, and site details
- **Delete:** Remove records (Admin only)

---

## 🔐 Role-Based Access

- **Admin:** Full control over system (CRUD on all data)
- **User:** Limited access (booking, feedback, and viewing data)

Access control is implemented using Flask decorators.

---

## 🧠 Backend Logic

- SQL queries are embedded inside Flask routes
- JOIN operations are used to fetch related data
- Connection pooling improves performance
- Efficient query handling ensures smooth UI response

---

## 📊 Main Dashboard

The Admin Dashboard provides:
- List of all tourism sites
- Site ID, name, location, description
- Central control panel for managing system data

---

## 🧾 Why MySQL?

MySQL was chosen because:
- Strong support for relational data
- Easy handling of connected tables using foreign keys
- High performance with indexing
- Seamless integration with Python & Flask
- Reliable and widely used in industry

---

## 🚀 How to Run This Project

### 1. Clone repository
```bash
git clone https://github.com/your-username/Tourism_Project.git