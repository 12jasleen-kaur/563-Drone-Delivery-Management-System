import customtkinter as ctk
from tkinter import ttk, messagebox
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime

# ------------------ MongoDB Connection ------------------
try:
    client = MongoClient("mongodb://localhost:27017/")
    db = client["563_drones_db"]        # Database name
    collection = db["563_drones"]       # Collection name
except Exception as e:
    print("Error connecting to MongoDB:", e)
    exit()

# ------------------ Helpers ------------------
STATUS_CHOICES = ["Scheduled", "In-Transit", "Delivered", "Delayed", "Cancelled"]

def parse_dt(s: str):
    """
    Accept common datetime formats; normalize to 'YYYY-MM-DD HH:MM'.
    Returns (ok: bool, normalized_or_msg: str)
    """
    s = s.strip()
    if not s:
        return False, "Empty date/time."
    fmts = [
        "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M",
        "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%dT%H:%M",
        "%d %b %Y %H:%M", "%d %B %Y %H:%M",
    ]
    for f in fmts:
        try:
            dt = datetime.strptime(s, f)
            return True, dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return False, "Use format like 2025-08-20 14:30"

def validate_inputs():
    drone_id = entry_drone_id.get().strip()
    package_id = entry_package_id.get().strip()
    origin = entry_origin.get().strip()
    destination = entry_destination.get().strip()
    dep_raw = entry_dep_time.get().strip()
    eta_raw = entry_eta_time.get().strip()
    status = status_var.get().strip()
    battery_raw = entry_battery.get().strip()

    if not all([drone_id, package_id, origin, destination, dep_raw, eta_raw, status, battery_raw]):
        return False, "Please fill all fields."

    ok_dep, dep_norm = parse_dt(dep_raw)
    if not ok_dep:
        return False, f"Invalid Departure Time. {dep_norm}"

    ok_eta, eta_norm = parse_dt(eta_raw)
    if not ok_eta:
        return False, f"Invalid Estimated Arrival Time. {eta_norm}"

    if not battery_raw.isdigit():
        return False, "Battery % must be a number between 0 and 100."
    battery = int(battery_raw)
    if not (0 <= battery <= 100):
        return False, "Battery % must be between 0 and 100."

    data = {
        "drone_id": drone_id,
        "package_id": package_id,
        "origin": origin,
        "destination": destination,
        "departure": dep_norm,
        "eta": eta_norm,
        "status": status,
        "battery": battery
    }
    return True, data

# ------------------ CRUD Functions ------------------
def insert_data():
    ok, payload = validate_inputs()
    if not ok:
        messagebox.showwarning("Input Error", payload)
        return
    try:
        collection.insert_one(payload)
        messagebox.showinfo("Success", "Drone record inserted successfully!")
        clear_fields()
        fetch_data()
    except Exception as e:
        messagebox.showerror("Error", str(e))

def fetch_data():
    for row in tree.get_children():
        tree.delete(row)
    try:
        for doc in collection.find().sort("_id", 1):  # Show oldest first
            tree.insert(
                "",
                "end",
                iid=str(doc["_id"]),
                values=(
                    doc.get("drone_id", ""),
                    doc.get("package_id", ""),
                    doc.get("origin", ""),
                    doc.get("destination", ""),
                    doc.get("departure", ""),
                    doc.get("eta", ""),
                    doc.get("status", ""),
                    f'{doc.get("battery", "")}%',
                ),
            )
    except Exception as e:
        messagebox.showerror("Error", str(e))

def update_data():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Selection Error", "Please select a record to update.")
        return

    ok, payload = validate_inputs()
    if not ok:
        messagebox.showwarning("Input Error", payload)
        return

    record_id = ObjectId(selected[0])
    try:
        collection.update_one({"_id": record_id}, {"$set": payload})
        messagebox.showinfo("Success", "Drone record updated successfully!")
        clear_fields()
        fetch_data()
    except Exception as e:
        messagebox.showerror("Error", str(e))

def delete_data():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Selection Error", "Please select a record to delete.")
        return

    record_id = ObjectId(selected[0])
    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this record?")
    if confirm:
        try:
            collection.delete_one({"_id": record_id})
            messagebox.showinfo("Success", "Drone record deleted successfully!")
            fetch_data()
        except Exception as e:
            messagebox.showerror("Error", str(e))

def clear_fields():
    entry_drone_id.delete(0, "end")
    entry_package_id.delete(0, "end")
    entry_origin.delete(0, "end")
    entry_destination.delete(0, "end")
    entry_dep_time.delete(0, "end")
    entry_eta_time.delete(0, "end")
    status_var.set(STATUS_CHOICES[0])
    entry_battery.delete(0, "end")

def select_record(event):
    selected = tree.selection()
    if selected:
        record = collection.find_one({"_id": ObjectId(selected[0])})
        if record:
            clear_fields()
            entry_drone_id.insert(0, record.get("drone_id", ""))
            entry_package_id.insert(0, record.get("package_id", ""))
            entry_origin.insert(0, record.get("origin", ""))
            entry_destination.insert(0, record.get("destination", ""))
            entry_dep_time.insert(0, record.get("departure", ""))
            entry_eta_time.insert(0, record.get("eta", ""))
            status_var.set(record.get("status", STATUS_CHOICES[0]))
            entry_battery.insert(0, str(record.get("battery", "")))

# ------------------ CustomTkinter Setup ------------------
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

root = ctk.CTk()
root.title("🚁 Delivery Drone Management System")
root.geometry("980x620")  # Wider to fit 8 fields comfortably

# Title
title_label = ctk.CTkLabel(root, text="🚁 Delivery Drone Management System",
                           font=ctk.CTkFont(size=22, weight="bold"))
title_label.pack(pady=15)

# Form Frame
form_frame = ctk.CTkFrame(root)
form_frame.pack(pady=10, padx=20, fill="x")

# ---- Row 1 ----
entry_drone_id = ctk.CTkEntry(form_frame, placeholder_text="Drone ID (e.g., DRN101)", width=200)
entry_drone_id.grid(row=0, column=0, padx=10, pady=10)

entry_package_id = ctk.CTkEntry(form_frame, placeholder_text="Package ID (e.g., PKG556)", width=200)
entry_package_id.grid(row=0, column=1, padx=10, pady=10)

entry_origin = ctk.CTkEntry(form_frame, placeholder_text="Origin (Pickup Location)", width=200)
entry_origin.grid(row=0, column=2, padx=10, pady=10)

entry_destination = ctk.CTkEntry(form_frame, placeholder_text="Destination (Delivery Location)", width=200)
entry_destination.grid(row=0, column=3, padx=10, pady=10)

# ---- Row 2 ----
entry_dep_time = ctk.CTkEntry(form_frame, placeholder_text="Departure (YYYY-MM-DD HH:MM)", width=220)
entry_dep_time.grid(row=1, column=0, padx=10, pady=10)

entry_eta_time = ctk.CTkEntry(form_frame, placeholder_text="ETA (YYYY-MM-DD HH:MM)", width=220)
entry_eta_time.grid(row=1, column=1, padx=10, pady=10)

status_var = ctk.StringVar(value=STATUS_CHOICES[0])
status_menu = ctk.CTkOptionMenu(form_frame, variable=status_var, values=STATUS_CHOICES, width=180)
status_menu.grid(row=1, column=2, padx=10, pady=10)
status_menu.set(STATUS_CHOICES[0])

entry_battery = ctk.CTkEntry(form_frame, placeholder_text="Battery % (0-100)", width=200)
entry_battery.grid(row=1, column=3, padx=10, pady=10)

# Buttons
btn_frame = ctk.CTkFrame(root)
btn_frame.pack(pady=5)

ctk.CTkButton(btn_frame, text="Add", command=insert_data, fg_color="green").grid(row=0, column=0, padx=10, pady=5)
ctk.CTkButton(btn_frame, text="Update", command=update_data, fg_color="blue").grid(row=0, column=1, padx=10, pady=5)
ctk.CTkButton(btn_frame, text="Delete", command=delete_data, fg_color="red").grid(row=0, column=2, padx=10, pady=5)
ctk.CTkButton(btn_frame, text="Read", command=fetch_data, fg_color="orange").grid(row=0, column=3, padx=10, pady=5)
ctk.CTkButton(btn_frame, text="Clear", command=clear_fields, fg_color="gray").grid(row=0, column=4, padx=10, pady=5)

# Table
tree_frame = ctk.CTkFrame(root)
tree_frame.pack(pady=10, padx=20, fill="both", expand=True)

columns = ("Drone ID", "Package ID", "Origin", "Destination", "Departure", "ETA", "Status", "Battery")
tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)

for col in columns:
    tree.heading(col, text=col)

# Column widths
tree.column("Drone ID", anchor="center", width=110)
tree.column("Package ID", anchor="center", width=110)
tree.column("Origin", anchor="center", width=130)
tree.column("Destination", anchor="center", width=140)
tree.column("Departure", anchor="center", width=160)
tree.column("ETA", anchor="center", width=160)
tree.column("Status", anchor="center", width=110)
tree.column("Battery", anchor="center", width=90)

tree.pack(fill="both", expand=True)
tree.bind("<<TreeviewSelect>>", select_record)

# Fetch initial data
fetch_data()

root.mainloop()
