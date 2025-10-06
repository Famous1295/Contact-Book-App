import ttkbootstrap as tb
from ttkbootstrap.constants import *
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from tkinter import messagebox, filedialog
import hashlib
# ---------------- Database Setup ----------------
def init_db():
    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            address TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()

# ---------------- Helper Functions ----------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ---------------- Login/Register ----------------
def register_user():
    username = entry_username.get()
    password = entry_password.get()

    if username == "" or password == "":
        messagebox.showwarning("Input Error", "Username and Password required!")
        return

    hashed_pw = hash_password(password)

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_pw))
        conn.commit()
        messagebox.showinfo("Success", "User registered successfully! You can now login.")
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "Username already exists!")
    conn.close()

def login_user():
    global current_user_id
    username = entry_username.get()
    password = entry_password.get()
    hashed_pw = hash_password(password)

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username=? AND password=?", (username, hashed_pw))
    user = cursor.fetchone()
    conn.close()

    if user:
        current_user_id = user[0]
        messagebox.showinfo("Success", f"Welcome {username}!")
        login_frame.pack_forget()
        main_frame.pack(fill="both", expand=True)
        lbl_welcome.configure(text=f"Logged in as: {username}")
        load_contacts()
    else:
        messagebox.showerror("Error", "Invalid Username or Password!")

def logout_user():
    global current_user_id
    current_user_id = None
    main_frame.pack_forget()
    login_frame.pack(fill="both", expand=True)
    entry_username.delete(0, 'end')
    entry_password.delete(0, 'end')
    messagebox.showinfo("Logged Out", "You have been logged out successfully!")

# ---------------- Contact Functions ----------------
def add_contact():
    name = entry_name.get()
    phone = entry_phone.get()
    email = entry_email.get()
    address = entry_address.get()

    if name == "" or phone == "":
        messagebox.showwarning("Input Error", "Name and Phone are required!")
        return

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO contacts (user_id, name, phone, email, address) VALUES (?, ?, ?, ?, ?)",
                   (current_user_id, name, phone, email, address))
    conn.commit()
    conn.close()

    clear_entries()
    load_contacts()
    messagebox.showinfo("Success", "Contact added successfully!")

def load_contacts(sort_by=None):
    for row in contact_list.get_children():
        contact_list.delete(row)

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()

    if sort_by == "name":
        cursor.execute("SELECT * FROM contacts WHERE user_id=? ORDER BY name ASC", (current_user_id,))
    elif sort_by == "phone":
        cursor.execute("SELECT * FROM contacts WHERE user_id=? ORDER BY phone ASC", (current_user_id,))
    else:
        cursor.execute("SELECT * FROM contacts WHERE user_id=?", (current_user_id,))

    rows = cursor.fetchall()
    for row in rows:
        contact_list.insert("", "end", values=row)
    conn.close()

def delete_contact():
    selected_item = contact_list.selection()
    if not selected_item:
        messagebox.showwarning("Selection Error", "Please select a contact to delete.")
        return

    contact_id = contact_list.item(selected_item)["values"][0]

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contacts WHERE id=?", (contact_id,))
    conn.commit()
    conn.close()

    load_contacts()
    messagebox.showinfo("Success", "Contact deleted successfully!")

def update_contact():
    selected_item = contact_list.selection()
    if not selected_item:
        messagebox.showwarning("Selection Error", "Please select a contact to update.")
        return

    contact_id = contact_list.item(selected_item)["values"][0]

    name = entry_name.get()
    phone = entry_phone.get()
    email = entry_email.get()
    address = entry_address.get()

    if name == "" or phone == "":
        messagebox.showwarning("Input Error", "Name and Phone are required!")
        return

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE contacts SET name=?, phone=?, email=?, address=? WHERE id=?",
                   (name, phone, email, address, contact_id))
    conn.commit()
    conn.close()

    clear_entries()
    load_contacts()
    messagebox.showinfo("Success", "Contact updated successfully!")

def clear_entries():
    entry_name.delete(0, "end")
    entry_phone.delete(0, "end")
    entry_email.delete(0, "end")
    entry_address.delete(0, "end")

def select_contact(event):
    selected_item = contact_list.selection()
    if not selected_item:
        return

    contact = contact_list.item(selected_item)["values"]

    clear_entries()
    entry_name.insert(0, contact[2])
    entry_phone.insert(0, contact[3])
    entry_email.insert(0, contact[4])
    entry_address.insert(0, contact[5])

def search_contact():
    query = entry_search.get()
    for row in contact_list.get_children():
        contact_list.delete(row)

    conn = sqlite3.connect("contacts.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contacts WHERE user_id=? AND (name LIKE ? OR phone LIKE ?)",
                   (current_user_id, f"%{query}%", f"%{query}%"))
    rows = cursor.fetchall()
    for row in rows:
        contact_list.insert("", "end", values=row)
    conn.close()

def export_csv():
    conn = sqlite3.connect("contacts.db")
    df = pd.read_sql_query(f"SELECT * FROM contacts WHERE user_id={current_user_id}", conn)
    conn.close()

    if df.empty:
        messagebox.showwarning("No Data", "No contacts to export.")
        return

    file = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
    if file:
        df.to_csv(file, index=False)
        messagebox.showinfo("Exported", f"Contacts exported to {file}")

def analyze_contacts():
    conn = sqlite3.connect("contacts.db")
    df = pd.read_sql_query(f"SELECT * FROM contacts WHERE user_id={current_user_id}", conn)
    conn.close()

    if df.empty:
        messagebox.showwarning("No Data", "No contacts available for analysis.")
        return

    df["city"] = df["address"].apply(lambda x: str(x).split()[-1] if x else "Unknown")
    city_counts = df["city"].value_counts()

    city_counts.plot(kind="bar", title="Contacts per City", color="lightblue")
    plt.ylabel("Number of Contacts")
    plt.show()

# ---------------- GUI (Modern Dark Theme) ----------------
app = tb.Window(themename="superhero")  # dark blue theme
app.title("Contact Book Pro")
app.geometry("950x650")
app.resizable(False, False)

current_user_id = None

# --- Login Frame ---
login_frame = tb.Frame(app)
login_frame.pack(fill="both", expand=True)

tb.Label(login_frame, text="🔒 Contact Book Login", font=("Segoe UI", 22, "bold"), bootstyle="info").pack(pady=30)

tb.Label(login_frame, text="Username:", bootstyle="info").pack(pady=5)
entry_username = tb.Entry(login_frame, width=30)
entry_username.pack(pady=5)

tb.Label(login_frame, text="Password:", bootstyle="info").pack(pady=5)
entry_password = tb.Entry(login_frame, show="*", width=30)
entry_password.pack(pady=5)

tb.Button(login_frame, text="Login", bootstyle="success-outline", command=login_user, width=20).pack(pady=10)
tb.Button(login_frame, text="Register", bootstyle="warning-outline", command=register_user, width=20).pack(pady=5)

# --- Main Frame ---
main_frame = tb.Frame(app)

lbl_welcome = tb.Label(main_frame, text="", bootstyle="info", font=("Segoe UI", 12, "bold"))
lbl_welcome.pack(anchor="ne", padx=10, pady=10)

# Logout button
tb.Button(main_frame, text="Logout", bootstyle="danger", command=logout_user).pack(anchor="ne", padx=10)

# Contact Info Section
frame_input = tb.Labelframe(main_frame, text="📇 Contact Information", bootstyle="primary")
frame_input.pack(pady=10, fill="x", padx=10)

tb.Label(frame_input, text="Name:").grid(row=0, column=0, padx=5, pady=5)
entry_name = tb.Entry(frame_input, width=40)
entry_name.grid(row=0, column=1, padx=5, pady=5)

tb.Label(frame_input, text="Phone:").grid(row=1, column=0, padx=5, pady=5)
entry_phone = tb.Entry(frame_input, width=40)
entry_phone.grid(row=1, column=1, padx=5, pady=5)

tb.Label(frame_input, text="Email:").grid(row=2, column=0, padx=5, pady=5)
entry_email = tb.Entry(frame_input, width=40)
entry_email.grid(row=2, column=1, padx=5, pady=5)

tb.Label(frame_input, text="Address:").grid(row=3, column=0, padx=5, pady=5)
entry_address = tb.Entry(frame_input, width=40)
entry_address.grid(row=3, column=1, padx=5, pady=5)

# Buttons
frame_buttons = tb.Frame(main_frame)
frame_buttons.pack(pady=10)
tb.Button(frame_buttons, text="Add", bootstyle="success", command=add_contact, width=18).grid(row=0, column=0, padx=5)
tb.Button(frame_buttons, text="Update", bootstyle="warning", command=update_contact, width=18).grid(row=0, column=1, padx=5)
tb.Button(frame_buttons, text="Delete", bootstyle="danger", command=delete_contact, width=18).grid(row=0, column=2, padx=5)
tb.Button(frame_buttons, text="Clear", bootstyle="secondary", command=clear_entries, width=18).grid(row=0, column=3, padx=5)

# Search and Sort
frame_search = tb.Frame(main_frame)
frame_search.pack(pady=10)
entry_search = tb.Entry(frame_search, width=40)
entry_search.grid(row=0, column=0, padx=5)
tb.Button(frame_search, text="Search", bootstyle="info", command=search_contact).grid(row=0, column=1, padx=5)
tb.Button(frame_search, text="Sort by Name", bootstyle="light", command=lambda: load_contacts("name")).grid(row=0, column=2, padx=5)
tb.Button(frame_search, text="Sort by Phone", bootstyle="light", command=lambda: load_contacts("phone")).grid(row=0, column=3, padx=5)

# Tools
frame_tools = tb.Frame(main_frame)
frame_tools.pack(pady=10)
tb.Button(frame_tools, text="Export CSV", bootstyle="secondary", command=export_csv, width=20).grid(row=0, column=0, padx=10)
tb.Button(frame_tools, text="Analyze Contacts", bootstyle="info", command=analyze_contacts, width=20).grid(row=0, column=1, padx=10)

# Contact List
columns = ("ID", "UserID", "Name", "Phone", "Email", "Address")
contact_list = tb.Treeview(main_frame, columns=columns, show="headings", bootstyle="dark")
for col in columns:
    contact_list.heading(col, text=col)
    contact_list.column(col, width=140)

contact_list.pack(fill="both", expand=True, pady=10, padx=10)
contact_list.bind("<<TreeviewSelect>>", select_contact)

# Init DB
init_db()
app.mainloop()