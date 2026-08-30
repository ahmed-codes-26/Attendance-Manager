import pywhatkit as pwk
import datetime
import os

# --- Configuration & Paths ---
STUDENT_FILE = "students.txt"
DAILY_DIR = "daily_attendance"
DELETED_STUDENTS_FILE = "deleted_students.txt"

# --- 1. Student Data Loading ---

def load_students():
    """Loads active students from students.txt."""
    students = []
    if not os.path.exists(STUDENT_FILE): return students
    
    deleted = []
    if os.path.exists(DELETED_STUDENTS_FILE):
        with open(DELETED_STUDENTS_FILE, "r") as f:
            deleted = [line.strip().lower() for line in f]

    with open(STUDENT_FILE, "r") as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) == 5 and parts[0].lower() not in deleted:
                students.append(parts)
    return students

# --- 2. Attendance & Messaging ---

def take_exam_attendance():
    """
    Takes attendance using IP/IA/IL/A.
    Stores only P/A. Sends messages after the loop.
    """
    students = load_students()
    if not students: 
        print("No active students found.")
        return

    session = input("Enter session (Morning/Noon): ").strip().capitalize()
    use_custom = input("Use custom date? (Y/N): ").strip().upper()
    today = input("Enter date (YYYY-MM-DD): ").strip() if use_custom == "Y" else datetime.date.today().isoformat()

    if not os.path.exists(DAILY_DIR): os.makedirs(DAILY_DIR)

    daily_records = []
    msg_queue = []
    
    print(f"\n--- Exam Attendance: {today} ({session}) ---")
    print("Keywords: IP (Present), IA (Absent), IL (Late), A (Not Included)")

    for s in students:
        name, phone = s[0], s[1]
        while True:
            choice = input(f"{name}: ").strip().upper()
            if choice in ["IP", "IA", "IL", "A"]: break
            print("Invalid input! Use IP, IA, IL, or A.")

        if choice == "A": continue # Excluded from the .txt file

        # STORAGE LOGIC: Store only as P or A
        status_to_store = "A" if choice == "IA" else "P"
        daily_records.append(f"{name},{status_to_store}\n")

        # NOTIFICATION LOGIC: Late and Absent triggers
        if choice == "IA":
            msg = f"Assalam o Alaikum, {name} is ABSENT in the {session} today ({today}).\nAhmed Ali"
            msg_queue.append((phone, msg, name))
        elif choice == "IL":
            msg = f"Assalam o Alaikum, {name} arrived LATE in the {session} today ({today}).\nAhmed Ali"
            msg_queue.append((phone, msg, name))

    # Save clean record to file
    filename = f"{today}_{session}.txt"
    with open(os.path.join(DAILY_DIR, filename), "w") as f:
        f.writelines(daily_records)
    print(f"\n✅ Clean record (P/A) saved to {filename}.")

    # Batch send notifications after attendance is finished
    if msg_queue:
        print(f"\n--- Sending {len(msg_queue)} WhatsApp Notifications ---")
        for ph, m, n in msg_queue:
            try:
                print(f"Notifying {n}...")
                pwk.sendwhatmsg_instantly(ph, m, wait_time=15, tab_close=True, close_time=3)
            except Exception as e: print(f"Error sending to {n}: {e}")

# --- 3. Stats & Reporting ---

def view_all_stats_table():
    """Displays a clean table of stats for every registered student."""
    students = load_students()
    if not students or not os.path.exists(DAILY_DIR):
        print("No data available to generate stats.")
        return

    # Aggregate data from all session files
    master_stats = {s[0]: {"P": 0, "A": 0} for s in students}
    
    for f_name in os.listdir(DAILY_DIR):
        if f_name.endswith(".txt"):
            with open(os.path.join(DAILY_DIR, f_name), "r") as f:
                for line in f:
                    name, status = line.strip().split(",")
                    if name in master_stats:
                        master_stats[name][status] += 1

    print("\n" + "="*75)
    print(f"{'Student Name':<25} | {'Presents':<10} | {'Total Classes':<15} | {'Percentage':<10}")
    print("-" * 75)

    for name, counts in master_stats.items():
        total = counts["P"] + counts["A"]
        presents = counts["P"]
        percentage = (presents / total * 100) if total > 0 else 0
        print(f"{name:<25} | {presents:<10} | {total:<15} | {percentage:.1f}%")
    print("="*75)

def view_individual_stats():
    """Calculates detailed career stats for a single student."""
    name_query = input("Enter Student Name: ").strip().lower()
    total_p = 0
    total_a = 0

    if not os.path.exists(DAILY_DIR): return

    for f_name in os.listdir(DAILY_DIR):
        with open(os.path.join(DAILY_DIR, f_name), "r") as f:
            for line in f:
                name, status = line.strip().split(",")
                if name.lower() == name_query:
                    if status == "P": total_p += 1
                    else: total_a += 1

    total_classes = total_p + total_a
    if total_classes == 0:
        print(f"No records found for '{name_query.title()}'.")
        return

    percentage = (total_p / total_classes) * 100
    print(f"\nName: {name_query.title()}")
    print(f"Total Classes: {total_classes}")
    print(f"Present: {total_p}")
    print(f"Absent: {total_a}")
    print(f"Percentage(%): {percentage:.2f}%")

def view_specific_session():
    """Checks a specific session file for a student's status."""
    date = input("Enter date (YYYY-MM-DD): ").strip()
    session = input("Enter session (Morning/Noon): ").strip().capitalize()
    name_query = input("Enter Student Name: ").strip().lower()
    
    filename = f"{date}_{session}.txt"
    path = os.path.join(DAILY_DIR, filename)

    if not os.path.exists(path):
        print(f"Error: Record '{filename}' not found.")
        return

    found = False
    with open(path, "r") as f:
        for line in f:
            name, status = line.strip().split(",")
            if name.lower() == name_query:
                print(f"\nResult: {name_query.title()} was {'PRESENT' if status == 'P' else 'ABSENT'}")
                found = True
                break
    
    if not found:
        print(f"\nResult: {name_query.title()} was NOT INCLUDED in this session.")

# --- 4. Main Controller ---

def main():
    while True:
        print("\n" + "="*35)
        print("   MYACADEMY EXAM ATTENDANCE   ")
        print("="*35)
        print("1. Take Exam Attendance")
        print("2. View Stats of All Students")
        print("3. View Individual Career Stats")
        print("4. Check Specific Session/Date")
        print("5. Exit")
        
        choice = input("\nSelect Option: ").strip()
        
        if choice == '1':
            take_exam_attendance()
        elif choice == '2':
            view_all_stats_table()
        elif choice == '3':
            view_individual_stats()
        elif choice == '4':
            view_specific_session()
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()