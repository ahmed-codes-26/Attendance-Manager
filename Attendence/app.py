import pywhatkit as pwk
import datetime
import os
import shutil
import pandas as pd

STUDENT_FILE = "students.txt"
STATS_FILE = "master_attendance.txt"
DAILY_DIR = "daily_attendance"
BACKUP_DIR = "backups"
DELETED_STUDENTS_FILE = "deleted_students.txt"
FEES_FILE = "fees.txt"
PHONE_NO = ""  # Add the phone number here to send fee stats

# --- Helper Functions for Input Validation and Calculations ---

def get_valid_month_and_year_input():
    """Prompts user for a valid month name and year."""
    while True:
        month_input = input("Enter the month name (e.g., September): ").strip().title()
        year_input = input("Enter the year (e.g., 2024): ").strip()
        
        try:
            month_number = datetime.datetime.strptime(month_input, "%B").month
            year = int(year_input)
            return month_input, month_number, year
        except ValueError:
            print("Invalid month name or year format. Please use the full month name (e.g., January) and a four-digit year (e.g., 2024).")

def get_monthly_attendance_stats(name, month_number, year):
    """Calculates monthly P/A/L stats for a single student."""
    presents = 0
    absents = 0
    leaves = 0
    
    if not os.path.exists(DAILY_DIR):
        return None

    found_records = False
    for filename in os.listdir(DAILY_DIR):
        if filename.endswith('.txt'):
            try:
                file_date = datetime.datetime.strptime(filename.replace('.txt', ''), "%Y-%m-%d")
                if file_date.month == month_number and file_date.year == year:
                    with open(os.path.join(DAILY_DIR, filename), 'r') as file:
                        for line in file:
                            line_name, status = line.strip().split(',')
                            if line_name.strip().lower() == name.lower():
                                found_records = True
                                status = status.strip().upper()
                                if status == 'P':
                                    presents += 1
                                elif status == 'A':
                                    absents += 1
                                elif status == 'L':
                                    leaves += 1
            except ValueError:
                continue
    
    if not found_records:
        return None
    
    total_days = presents + absents + leaves
    # Calculate percentage based on total days excluding authorized leaves
    if total_days > 0 and (total_days - leaves) > 0:
        percentage = (presents / (total_days - leaves)) * 100
    else:
        percentage = 0
    
    return {
        "presents": presents,
        "absents": absents,
        "leaves": leaves,
        "total_days": total_days,
        "percentage": percentage
    }

# --- Core Student Management Functions ---

def load_students():
    students = []
    if not os.path.exists(STUDENT_FILE):
        return students
    
    deleted_students = []
    if os.path.exists(DELETED_STUDENTS_FILE):
        with open(DELETED_STUDENTS_FILE, "r") as file:
            deleted_students = [line.strip().lower() for line in file]

    with open(STUDENT_FILE, "r") as file:
        for line in file:
            parts = line.strip().split(",")
            if len(parts) == 5:
                name, phone, grade, reg_num, joining_date = parts
                if name.lower() not in deleted_students:
                    students.append((name, phone, grade, reg_num, joining_date))
    return students

def add_student():
    while True:
        grade = input("Enter student grade: ").strip()
        name = input("Enter student name: ").title()
        phone = input("Enter parent's phone number: ")

        # Count total students from file to ensure unique registration numbers
        total_students = 0
        if os.path.exists(STUDENT_FILE):
            with open(STUDENT_FILE, "r") as file:
                total_students = len(file.readlines())

        reg_number = total_students + 1
        year = str(datetime.date.today().year)[-2:]
        grade_str = f"{int(grade):02}"
        registration_number = f"MA{year}{grade_str}{reg_number:02}"

        use_custom = input("Do you want to enter a custom joining date? (Y/N): ").strip().upper()
        if use_custom == "Y":
            while True:
                custom_date = input("Enter joining date (YYYY-MM-DD): ").strip()
                try:
                    datetime.datetime.strptime(custom_date, "%Y-%m-%d")
                    joining_date = custom_date
                    break
                except ValueError:
                    print("Invalid format. Please use YYYY-MM-DD.")
        else:
            joining_date = datetime.date.today().isoformat()

        with open(STUDENT_FILE, "a") as file:
            file.write(f"{name},{phone},{grade},{registration_number},{joining_date}\n")

        with open(STATS_FILE, "a") as file:
            file.write(f"{name},0,0,0\n")

        cont = input("Do you want to add another student? (y/n): ").lower()
        if cont != 'y':
            break

def delete_student():
    students = load_students()
    if not students:
        print("No active students to delete.")
        return

    print("\nSelect a student to delete:")
    for i, student in enumerate(students):
        print(f"{i+1}. {student[0]} (Reg: {student[3]})")

    try:
        choice = int(input("Enter the number of the student to delete: ")) - 1
        if 0 <= choice < len(students):
            student_to_delete = students[choice][0]
            with open(DELETED_STUDENTS_FILE, "a") as file:
                file.write(f"{student_to_delete}\n")
            print(f"Student '{student_to_delete}' marked as deleted. Their records are kept, but they will not appear in future attendance or reports.")
        else:
            print("Invalid choice.")
    except ValueError:
        print("Invalid input. Please enter a valid number.")

def view_student_stats():
    while True:
        student_name = input("Enter the student's name: ").strip().title()
        
        all_students_data = {s[0].lower(): s for s in load_students()}
        if student_name.lower() not in all_students_data:
            print(f"No active student found with the name {student_name}.")
            continue
            
        print("\nSelect an option:")
        print("1. View stats for all records (Master File)")
        print("2. View stats for a specific month (Calculated)")
        
        choice = input("Enter your choice (1 or 2): ").strip()
        
        student = all_students_data[student_name.lower()]
        name = student[0]
        registration_number = student[3]
        grade = student[2]
        joining_date = student[4]

        if choice == '1':
            if not os.path.exists(STATS_FILE):
                print("Master attendance file doesn't exist.")
                continue

            with open(STATS_FILE, "r") as file:
                for line in file:
                    line_name, p, a, l = line.strip().split(",")
                    if line_name.lower() == name.lower():
                        total_classes = int(p) + int(a) + int(l)
                        percentage = (int(p) / (total_classes - int(l))) * 100 if total_classes > 0 else 0
                        
                        print(f"\nStats for {name} (All Time):")
                        print(f"Registration Number: {registration_number}")
                        print(f"Grade: {grade}")
                        print(f"Joining Date: {joining_date}")
                        print(f"Total Classes: {total_classes}")
                        print(f"Total Presents: {p}")
                        print(f"Total Leaves: {l}")
                        print(f"Total Absents: {a}")
                        print(f"Attendance Percentage: {percentage:.2f}%")
                        break

        elif choice == '2':
            month_input, month_number, year = get_valid_month_and_year_input()
            
            stats = get_monthly_attendance_stats(name, month_number, year)
            
            if stats:
                print(f"\nMonthly Stats for {name} ({month_input} {year}):")
                print(f"Total Classes: {stats['total_days']}")
                print(f"Presents: {stats['presents']}")
                print(f"Absents: {stats['absents']}")
                print(f"Leaves: {stats['leaves']}")
                print(f"Attendance Percentage: {stats['percentage']:.2f}%")
            else:
                print(f"No attendance records found for {name} in {month_input} {year}.")

        else:
            print("Invalid choice. Please enter 1 or 2.")
            continue

        continue_check = input("\nDo you want to check another student's record? (y/n): ").lower()
        if continue_check != 'y':
            break

# --- Attendance and Backup Functions (Unchanged Logic) ---

def take_attendance():
    students = load_students()
    send_messages = True

    use_custom_date = input("Do you want to enter a custom date for this attendance? (Y/N): ").strip().upper()
    if use_custom_date == "Y":
        send_messages = False
        while True:
            custom_date_input = input("Enter the date (YYYY-MM-DD): ").strip()
            try:
                datetime.datetime.strptime(custom_date_input, "%Y-%m-%d")
                today = custom_date_input
                break
            except ValueError:
                print("Invalid date format. Please use YYYY-MM-DD.")
    else:
        today = datetime.date.today().isoformat()

    if not os.path.exists(DAILY_DIR):
        os.makedirs(DAILY_DIR)

    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r") as file:
            all_records = file.readlines()
    else:
        all_records = [f"{student[0]},0,0,0\n" for student in students]
        with open(STATS_FILE, "w") as file:
            file.writelines(all_records)

    for i, student in enumerate(students):
        print(f"{i + 1}. {student[0]} (Grade {student[2]})")

    absent_students = []
    daily_lines = []

    for i, student in enumerate(students):
        while True:
            attendance = input(f"Enter attendance for {student[0]} (P/A/L): ").strip().upper()
            if attendance in ["P", "A", "L"]:
                break
            else:
                print("Invalid input. Please enter P (Present), A (Absent), or L (Leave).")

        daily_lines.append(f"{student[0]},{attendance}\n")

        for j, line in enumerate(all_records):
            name, p, a, l = line.strip().split(",")
            if name.lower() == student[0].lower():
                if attendance == "P":
                    all_records[j] = f"{name},{int(p)+1},{a},{l}\n"
                elif attendance == "A":
                    all_records[j] = f"{name},{p},{int(a)+1},{l}\n"
                    absent_students.append(student)
                elif attendance == "L":
                    all_records[j] = f"{name},{p},{a},{int(l)+1}\n"

    with open(STATS_FILE, "w") as file:
        file.writelines(all_records)

    with open(os.path.join(DAILY_DIR, f"{today}.txt"), "w") as daily_file:
        daily_file.writelines(daily_lines)

    if send_messages:
        for student in absent_students:
            phone_number = student[1]
            message = f"Assalam o Alaikum, {student[0]} is absent today.\nDate: {today}\nAhmed Ali"

            try:
                pwk.sendwhatmsg_instantly(phone_number, message, wait_time=15, tab_close=True, close_time=3)
            except Exception as e:
                print(f"Error sending message to {student[0]}: {e}")

    print("Attendance recorded and messages sent.")

def create_backup():
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)

    today = datetime.date.today()
    formatted_date = today.strftime("%d_%b_%Y")

    student_backup = os.path.join(BACKUP_DIR, f"students_{formatted_date}.txt")
    stats_backup = os.path.join(BACKUP_DIR, f"master_attendance_{formatted_date}.txt")

    shutil.copy(STUDENT_FILE, student_backup)
    shutil.copy(STATS_FILE, stats_backup)
    print("Backup created successfully.")

def restore_backup():
    if not os.path.exists(BACKUP_DIR):
        print("No backup directory found.")
        return

    backups = os.listdir(BACKUP_DIR)
    student_backups = sorted([f for f in backups if f.startswith("students_")])
    stats_backups = sorted([f for f in backups if f.startswith("master_attendance_")])

    if not student_backups or not stats_backups:
        print("No backup files found.")
        return

    print("Available student backups:")
    for i, f in enumerate(student_backups):
        print(f"{i+1}. {f}")

    try:
        choice = int(input("Enter the number of the backup you want to restore: ")) - 1
        if 0 <= choice < len(student_backups):
            shutil.copy(os.path.join(BACKUP_DIR, student_backups[choice]), STUDENT_FILE)
            shutil.copy(os.path.join(BACKUP_DIR, stats_backups[choice]), STATS_FILE)
            print("Backup restored successfully.")
        else:
            
            print("Invalid choice.")
    except ValueError:
        print("Invalid input. Please enter a valid number.")

def view_attendance_by_date():
    name = input("Enter student name: ").strip().lower()
    if not os.path.exists(DAILY_DIR):
        print("No daily attendance records found.")
        return

    print("\nSelect view option:")
    print("1. Show all records")
    print("2. Show only absent dates")
    choice = input("Enter your choice (1 or 2): ").strip()

    show_all = choice == "1"

    attendance_records = []
    found = False
    for filename in sorted(os.listdir(DAILY_DIR)):
        path = os.path.join(DAILY_DIR, filename)
        with open(path, "r") as f:
            for line in f:
                s_name, status = line.strip().split(",")
                if s_name.strip().lower() == name:
                    status_upper = status.strip().upper()
                    found = True
                    if show_all or status_upper == "A":
                        date_display = datetime.datetime.strptime(filename.replace('.txt', ''), '%Y-%m-%d').strftime('%d %b %Y')
                        attendance_records.append([date_display, status_upper])

    if not found:
        print(f"No matching attendance records found for {name.title()}.")
        return

    print(f"\nDate-wise attendance for {name.title()}:")
    
    # Calculate column widths dynamically
    date_width = max(len('Date'), max(len(row[0]) for row in attendance_records) if attendance_records else len('Date'))
    status_width = max(len('Status'), max(len(row[1]) for row in attendance_records) if attendance_records else len('Status'))

    header_format = f"| {{:^{date_width}}} | {{:^{status_width}}} |"
    row_format = f"| {{:^{date_width}}} | {{:^{status_width}}} |"
    line = "-" * (date_width + status_width + 7)

    if not attendance_records:
        print(f"No attendance records found for {name.title()} with the selected filter.")
        return

    print("\n" + line)
    print(header_format.format('Date', 'Status'))
    print(line)

    for row in attendance_records:
        print(row_format.format(row[0], row[1]))
        print(line)

def view_attendance_on_specific_date():
    if not os.path.exists(DAILY_DIR):
        print("No daily attendance records found.")
        return

    print("\nAvailable attendance dates:")
    files = sorted(os.listdir(DAILY_DIR))
    for idx, filename in enumerate(files):
        date_display = datetime.datetime.strptime(filename.replace('.txt', ''), '%Y-%m-%d').strftime('%d %b %Y')
        print(f"{idx+1}. {date_display}")

    try:
        choice = int(input("Enter the number of the date you want to view: ")) - 1
        if 0 <= choice < len(files):
            selected_file = files[choice]
            print(f"\nAttendance on {selected_file.replace('.txt','')}")
            with open(os.path.join(DAILY_DIR, selected_file), "r") as f:
                for line in f:
                    s_name, status = line.strip().split(",")
                    print(f"{s_name}: {status}")
        else:
            print("Invalid choice.")
    except ValueError:
        print("Invalid input. Please enter a valid number.")

def edit_attendance_record():
    if not os.path.exists(DAILY_DIR):
        print("No attendance records found.")
        return

    print("\nAvailable attendance dates:")
    files = sorted(os.listdir(DAILY_DIR))
    for idx, filename in enumerate(files):
        date_display = datetime.datetime.strptime(filename.replace('.txt', ''), '%Y-%m-%d').strftime('%d %b %Y')
        print(f"{idx+1}. {date_display}")

    try:
        choice = int(input("Select the date number to edit: ")) - 1
        if 0 <= choice < len(files):
            selected_file = files[choice]
            file_path = os.path.join(DAILY_DIR, selected_file)

            with open(file_path, "r") as f:
                lines = f.readlines()

            record_dict = {line.split(",")[0].strip(): line.split(",")[1].strip() for line in lines}

            while True:
                print("\nCurrent Records:")
                for name, status in record_dict.items():
                    print(f"{name}: {status}")

                name_to_edit = input("\nEnter the student's name to edit (or type 'done' to finish): ").strip()
                if name_to_edit.lower() == "done":
                    break

                if name_to_edit not in record_dict:
                    print("Student not found in this date's record.")
                    continue

                new_status = input(f"Enter new status for {name_to_edit} (P/A/L): ").strip().upper()
                if new_status not in ["P", "A", "L"]:
                    print("Invalid status. Use P, A, or L.")
                    continue

                old_status = record_dict[name_to_edit]
                record_dict[name_to_edit] = new_status

                # Update master record accordingly
                if os.path.exists(STATS_FILE):
                    with open(STATS_FILE, "r") as f:
                        master_lines = f.readlines()
                    for i in range(len(master_lines)):
                        parts = master_lines[i].strip().split(",")
                        if parts[0].lower() == name_to_edit.lower():
                            p, a, l = int(parts[1]), int(parts[2]), int(parts[3])
                            # Subtract old status
                            if old_status == "P":
                                p -= 1
                            elif old_status == "A":
                                a -= 1
                            elif old_status == "L":
                                l -= 1
                            # Add new status
                            if new_status == "P":
                                p += 1
                            elif new_status == "A":
                                a += 1
                            elif new_status == "L":
                                l += 1
                            master_lines[i] = f"{parts[0]},{p},{a},{l}\n"
                            break
                    with open(STATS_FILE, "w") as f:
                        f.writelines(master_lines)

            # Rewrite daily file
            with open(file_path, "w") as f:
                for name, status in record_dict.items():
                    f.write(f"{name},{status}\n")

            print("Attendance record updated.")
        else:
            print("Invalid choice.")
    except ValueError:
        print("Please enter a valid number.")
     
def txt_to_xls():
    month_input, month_number, year_input = get_valid_month_and_year_input()
    year_input = str(year_input)

    if not os.path.exists(DAILY_DIR):
        print("No daily attendance records found to export.")
        return

    attendance_data = {}
    name_order = []

    files_to_process = []
    for filename in sorted(os.listdir(DAILY_DIR)):
        if filename.endswith('.txt'):
            try:
                file_date = datetime.datetime.strptime(filename.replace('.txt', ''), "%Y-%m-%d")
                if file_date.month == month_number and file_date.year == int(year_input):
                    files_to_process.append(filename)
            except ValueError:
                continue

    if not files_to_process:
        print("No attendance records found for the specified month.")
        return

    for idx, file_name in enumerate(files_to_process):
        date = file_name.replace('.txt', '')
        file_path = os.path.join(DAILY_DIR, file_name)

        with open(file_path, 'r') as file:
            for line in file:
                name, status = line.strip().split(',')
                
                deleted_students = []
                if os.path.exists(DELETED_STUDENTS_FILE):
                    with open(DELETED_STUDENTS_FILE, "r") as del_file:
                        deleted_students = [line.strip().lower() for line in del_file]
                
                if name.lower() not in deleted_students:
                    if name not in attendance_data:
                        attendance_data[name] = {}
                        if idx == 0:
                            name_order.append(name)

                    attendance_data[name][date] = status

    for name in attendance_data:
        if name not in name_order:
            name_order.append(name)

    df = pd.DataFrame.from_dict(attendance_data, orient='index')
    df.index.name = 'Student Name'
    df = df.loc[name_order]
    
    if df.empty:
        print("No active student records to export for the specified month.")
        return

    output_path = f"Attendance_{month_input}_{year_input}.xlsx"
    df.to_excel(output_path)

    print(f"✅ Ordered attendance for {month_input} {year_input} exported to '{output_path}' successfully!")

def print_student_stats():
    while True:
        print("\nView and Export Student Stats:")
        print("1. All Records")
        print("2. Specific Month")
        print("3. Back to Student Management Menu")
        sub_choice = input("Choose an option: ").strip()

        if sub_choice == '1':
            if not os.path.exists(STATS_FILE):
                print("Master attendance file doesn't exist.")
                return

            stats_data = {}
            with open(STATS_FILE, "r") as f:
                for line in f:
                    name, p, a, l = line.strip().split(',')
                    stats_data[name] = {'Presents': int(p), 'Absents': int(a), 'Leaves': int(l)}

            students = load_students()
            
            table_data = []
            for student in students:
                name = student[0]
                reg_num = student[3]
                if name in stats_data:
                    presents = stats_data[name]['Presents']
                    absents = stats_data[name]['Absents']
                    leaves = stats_data[name]['Leaves']
                    total_classes = presents + absents + leaves
                    
                    if total_classes > 0 and (total_classes - leaves) > 0:
                        percentage = (presents / (total_classes - leaves)) * 100
                    else:
                        percentage = 0
                    
                    table_data.append([name, reg_num, presents, absents, leaves, f"{percentage:.2f}%"])
            
            if not table_data:
                print("No active student stats found.")
                continue

            name_width = max(len('Name'), max(len(row[0]) for row in table_data))
            regno_width = max(len('Regno'), max(len(row[1]) for row in table_data))
            presents_width = max(len('Presents'), max(len(str(row[2])) for row in table_data))
            absents_width = max(len('Absents'), max(len(str(row[3])) for row in table_data))
            leaves_width = max(len('Leaves'), max(len(str(row[4])) for row in table_data))
            percentage_width = max(len('Percentage'), max(len(row[5]) for row in table_data))

            header_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{presents_width}}} | {{:^{absents_width}}} | {{:^{leaves_width}}} | {{:^{percentage_width}}} |"
            row_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{presents_width}}} | {{:^{absents_width}}} | {{:^{leaves_width}}} | {{:^{percentage_width}}} |"
            line = "-" * (name_width + regno_width + presents_width + absents_width + leaves_width + percentage_width + 17)

            print("\n" + line)
            print(header_format.format('Name', 'Regno', 'Presents', 'Absents', 'Leaves', 'Percentage'))
            print(line)

            for row in table_data:
                print(row_format.format(row[0], row[1], row[2], row[3], row[4], row[5]))
                print(line)

        elif sub_choice == '2':
            month_input, month_number, year = get_valid_month_and_year_input()

            students = load_students()
            monthly_stats = {}
            students_info = {s[0]: s for s in students}
            
            if not os.path.exists(DAILY_DIR):
                print("No daily attendance records found.")
                continue

            for student in students:
                name = student[0]
                stats = get_monthly_attendance_stats(name, month_number, year)
                if stats:
                    monthly_stats[name] = stats
            
            table_data = []
            for name, stats in monthly_stats.items():
                reg_num = students_info[name][3]
                presents = stats['presents']
                absents = stats['absents']
                leaves = stats['leaves']
                percentage = stats['percentage']
                
                table_data.append([name, reg_num, presents, absents, leaves, f"{percentage:.2f}%"])

            if not table_data:
                print(f"No active student stats found for {month_input} {year}.")
                continue

            name_width = max(len('Name'), max(len(row[0]) for row in table_data))
            regno_width = max(len('Regno'), max(len(row[1]) for row in table_data))
            presents_width = max(len('Presents'), max(len(str(row[2])) for row in table_data))
            absents_width = max(len('Absents'), max(len(str(row[3])) for row in table_data))
            leaves_width = max(len('Leaves'), max(len(str(row[4])) for row in table_data))
            percentage_width = max(len('Percentage'), max(len(row[5]) for row in table_data))

            header_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{presents_width}}} | {{:^{absents_width}}} | {{:^{leaves_width}}} | {{:^{percentage_width}}} |"
            row_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{presents_width}}} | {{:^{absents_width}}} | {{:^{leaves_width}}} | {{:^{percentage_width}}} |"
            line = "-" * (name_width + regno_width + presents_width + absents_width + leaves_width + percentage_width + 17)

            print("\n" + line)
            print(header_format.format('Name', 'Regno', 'Presents', 'Absents', 'Leaves', 'Percentage'))
            print(line)

            for row in table_data:
                print(row_format.format(row[0], row[1], row[2], row[3], row[4], row[5]))
                print(line)

        elif sub_choice == '3':
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 3.")


# --- Fee Management Functions ---
def record_fee_submission():
    students = load_students()
    if not students:
        print("No active students to record fees for.")
        return

    print("\nSelect a student to record fee submission:")
    for i, student in enumerate(students):
        print(f"{i+1}. {student[0]} (Reg: {student[3]})")

    try:
        choice = int(input("Enter the number of the student: ")) - 1
        if 0 <= choice < len(students):
            student_to_update = students[choice]
            name = student_to_update[0]
            reg_num = student_to_update[3]
            
            month_input, month_number, year = get_valid_month_and_year_input()
            year_input = str(year)
            submission_date = datetime.date.today().isoformat()
            
            fee_records = []
            if os.path.exists(FEES_FILE):
                with open(FEES_FILE, "r") as file:
                    fee_records = file.readlines()
            
            record_found = False
            for i, line in enumerate(fee_records):
                parts = line.strip().split(",")
                if len(parts) >= 4 and parts[0].strip().lower() == name.lower() and parts[2].strip() == month_input and parts[3].strip() == year_input:
                    fee_records[i] = f"{name},{reg_num},{month_input},{year_input},Submitted,{submission_date}\n"
                    record_found = True
                    break

            if not record_found:
                fee_records.append(f"{name},{reg_num},{month_input},{year_input},Submitted,{submission_date}\n")

            with open(FEES_FILE, "w") as file:
                file.writelines(fee_records)
            
            print(f"✅ Fee submission for {name} for {month_input} {year_input} recorded successfully!")
        else:
            print("Invalid choice. Please select a valid student number.")
    except ValueError:
        print("Invalid input. Please enter a number.")

def check_fee_stats():
    month_input, month_number, year_to_check = get_valid_month_and_year_input()
    year_input = str(year_to_check)

    all_students = load_students()
    
    students_to_report = {}
    for student in all_students:
        name, _, _, reg_num, joining_date_str = student
        try:
            joining_date = datetime.datetime.strptime(joining_date_str, "%Y-%m-%d").date()
            if joining_date.year < year_to_check or (joining_date.year == year_to_check and joining_date.month <= month_number):
                students_to_report[name] = reg_num
        except ValueError:
            print(f"Warning: Invalid joining date format for student {name}. Skipping.")
            continue

    fee_data = {name: {'Status': 'Not Submitted', 'Date': '-'} for name in students_to_report.keys()}
    
    if os.path.exists(FEES_FILE):
        with open(FEES_FILE, 'r') as file:
            for line in file:
                parts = line.strip().split(',')
                if len(parts) == 6:
                    name, reg_num, month, year, status, date = [p.strip() for p in parts]
                    if month == month_input and year == year_input and name in fee_data:
                        fee_data[name]['Status'] = status
                        fee_data[name]['Date'] = date
    
    table_data = []
    for name, reg_num in students_to_report.items():
        table_data.append([name, reg_num, fee_data[name]['Status'], fee_data[name]['Date']])

    if not table_data:
        print(f"No active student records found for {month_input} {year_input}.")
        return

    name_width = max(len('Name'), max(len(row[0]) for row in table_data))
    regno_width = max(len('Regno'), max(len(row[1]) for row in table_data))
    status_width = max(len('Fee Status'), max(len(row[2]) for row in table_data))
    date_width = max(len('Date of Submission'), max(len(row[3]) for row in table_data))
    
    header_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{status_width}}} | {{:^{date_width}}} |"
    row_format = f"| {{:^{name_width}}} | {{:^{regno_width}}} | {{:^{status_width}}} | {{:^{date_width}}} |"
    line = "-" * (name_width + regno_width + status_width + date_width + 11)

    print("\n" + line)
    print(header_format.format('Name', 'Regno', 'Fee Status', 'Date of Submission'))
    print(line)
    
    for row in table_data:
        print(row_format.format(row[0], row[1], row[2], row[3]))
        print(line)

def check_specific_student_fee_stats():
    student_name = input("Enter student name: ").strip().title()
    month_input, _, year = get_valid_month_and_year_input()
    year_input = str(year)
    
    found_record = False
    
    if not os.path.exists(FEES_FILE):
        print(f"No fee records found for {student_name}.")
        return

    with open(FEES_FILE, 'r') as file:
        for line in file:
            parts = line.strip().split(',')
            if len(parts) == 6:
                name, reg_num, month, current_year, status, date = [p.strip() for p in parts]
                if name.lower() == student_name.lower() and month == month_input and current_year == year_input:
                    print(f"\nFee Stats for {student_name} ({month_input} {year_input}):")
                    print(f"Registration Number: {reg_num}")
                    print(f"Fee Status: {status}")
                    print(f"Date of Submission: {date}")
                    found_record = True
                    break
    
    if not found_record:
        print(f"No fee record found for {student_name} in {month_input} {year_input}.")
        
def view_or_delete_fee_submission():
    student_name = input("Enter student name to view/delete fee record: ").strip().title()
    month_input, _, year = get_valid_month_and_year_input()
    year_input = str(year)
    
    if not os.path.exists(FEES_FILE):
        print("No fee records file found.")
        return

    fee_records = []
    record_index = -1
    record_details = None
    
    with open(FEES_FILE, 'r') as file:
        fee_records = file.readlines()

    for i, line in enumerate(fee_records):
        parts = line.strip().split(',')
        if len(parts) == 6:
            name, reg_num, month, current_year, status, date = [p.strip() for p in parts]
            if name.lower() == student_name.lower() and month == month_input and current_year == year_input:
                record_index = i
                record_details = (name, reg_num, month, current_year, status, date)
                break

    if record_index == -1:
        print(f"No fee submission found for {student_name} for {month_input} {year_input}.")
        return

    print(f"\nFound Record for {record_details[0]} ({record_details[2]} {record_details[3]}):")
    print(f"   Status: {record_details[4]}")
    print(f"   Date: {record_details[5]}")
    
    action = input("\nDo you want to DELETE this record? (Y/N): ").strip().upper()

    if action == 'Y':
        del fee_records[record_index]
        with open(FEES_FILE, "w") as file:
            file.writelines(fee_records)
        print(f"✅ Fee record for {student_name} for {month_input} {year_input} has been deleted.")
    else:
        print("Deletion cancelled. Returning to menu.")


def send_monthly_fee_stats():
    if not PHONE_NO:
        print("Please set the PHONE_NO variable at the top of the script to use this feature.")
        return

    month_input, month_number, year_to_check = get_valid_month_and_year_input()
    year_input = str(year_to_check)

    all_students = load_students()
    
    students_to_report = {}
    for student in all_students:
        name, _, _, reg_num, joining_date_str = student
        try:
            joining_date = datetime.datetime.strptime(joining_date_str, "%Y-%m-%d").date()
            if joining_date.year < year_to_check or (joining_date.year == year_to_check and joining_date.month <= month_number):
                students_to_report[name] = reg_num
        except ValueError:
            continue

    fee_data = {name: {'Status': 'Not Submitted'} for name in students_to_report.keys()}
    
    if os.path.exists(FEES_FILE):
        with open(FEES_FILE, 'r') as file:
            for line in file:
                parts = line.strip().split(',')
                if len(parts) == 6:
                    name, _, month, year, status, _ = [p.strip() for p in parts]
                    if month == month_input and year == year_input and name in fee_data:
                        fee_data[name]['Status'] = status
    
    if not students_to_report:
        print(f"No active student records found for {month_input} {year_input}.")
        return

    message_body = f"Fees Report for {month_input} {year_input}:\n\n"
    for name, reg_num in students_to_report.items():
        status = fee_data[name]['Status']
        
        message_body += f"Name: {name}\n"
        message_body += f"Status: {status}\n"
        message_body += "-"*25 + "\n"
        
    try:
        print("Sending message...")
        pwk.sendwhatmsg_instantly(PHONE_NO, message_body, wait_time=15, tab_close=True, close_time=3)
        print("✅ Fee stats sent successfully!")
    except Exception as e:
        print(f"❌ Error sending message: {e}")

def send_monthly_attendance_stats_to_parents():
    print("\nSend Monthly Attendance Stats:")
    print("1. Send to a particular student")
    print("2. Send to all students")
    
    choice = input("Choose an option: ").strip()

    if choice not in ['1', '2']:
        print("Invalid choice. Returning to menu.")
        return

    month_input, month_number, year = get_valid_month_and_year_input()

    if choice == '1':
        student_name = input("Enter student name: ").strip().title()
        
        students_info = {s[0].lower(): s for s in load_students()}
        if student_name.lower() not in students_info:
            print(f"No student found with the name {student_name}.")
            return
            
        student = students_info[student_name.lower()]
        name, phone, _, _, _ = student
        
        if not phone:
            print(f"No phone number found for {name}. Skipping message.")
            return
            
        stats = get_monthly_attendance_stats(name, month_number, year)
        
        if stats:
            message_body = f"Assalam o Alaikum, Here is the monthly attendence stats of {name} for {month_input} {year}:-\n"
            message_body += f"Total Days => {stats['total_days']}\n"
            message_body += f"Presents => {stats['presents']}\n"
            message_body += f"Absents => {stats['absents']}\n"
            message_body += f"Leaves => {stats['leaves']}\n"
            message_body += f"Percentage => {stats['percentage']:.2f}%\n"
            
            try:
                print(f"Sending message to {name}'s parent...")
                pwk.sendwhatmsg_instantly(phone, message_body, wait_time=15, tab_close=True, close_time=3)
                print(f"✅ Attendance stats sent successfully for {name}!")
            except Exception as e:
                print(f"❌ Error sending message to {name}'s parent: {e}")
        else:
            print(f"No attendance records found for {name} in {month_input} {year}.")
            
    elif choice == '2':
        students = load_students()
        if not students:
            print("No active students to send stats to.")
            return
            
        for student in students:
            name, phone, _, _, _ = student
            if not phone:
                print(f"No phone number found for {name}. Skipping message.")
                continue

            stats = get_monthly_attendance_stats(name, month_number, year)

            if stats:
                message_body = f"Assalam o Alaikum, Here is the monthly attendence stats of {name} for {month_input} {year}:-\n"
                message_body += f"Total Days => {stats['total_days']}\n"
                message_body += f"Presents => {stats['presents']}\n"
                message_body += f"Absents => {stats['absents']}\n"
                message_body += f"Leaves => {stats['leaves']}\n"
                message_body += f"Percentage => {stats['percentage']:.2f}%\n"
                
                try:
                    print(f"Sending message to {name}'s parent...")
                    pwk.sendwhatmsg_instantly(phone, message_body, wait_time=15, tab_close=True, close_time=3)
                    print(f"✅ Attendance stats sent successfully for {name}!")
                except Exception as e:
                    print(f"❌ Error sending message to {name}'s parent: {e}")
            else:
                print(f"No attendance records found for {name} in {month_input} {year}. Skipping message.")
                
def analyze_attendance_trends():
    print("\n--- Attendance Trend Analysis ---")
    
    month_input, month_number, year = get_valid_month_and_year_input()

    # --- Configuration ---
    CONSECUTIVE_ABSENCE_THRESHOLD = 3
    HIGH_ABSENCE_PERCENTAGE = 10 # 10%
    
    students = load_students()
    
    # 1. Gather all daily attendance records for the month
    attendance_by_date = {} # {date: {student_name: status}}
    
    if not os.path.exists(DAILY_DIR):
        print("No daily attendance records found. Cannot perform analysis.")
        return
        
    sorted_files = sorted(os.listdir(DAILY_DIR))
    
    for filename in sorted_files:
        if filename.endswith('.txt'):
            try:
                file_date = datetime.datetime.strptime(filename.replace('.txt', ''), "%Y-%m-%d")
                if file_date.month == month_number and file_date.year == year:
                    current_date_str = file_date.strftime('%Y-%m-%d')
                    attendance_by_date[current_date_str] = {}
                    
                    with open(os.path.join(DAILY_DIR, filename), 'r') as file:
                        for line in file:
                            name, status = line.strip().split(',')
                            attendance_by_date[current_date_str][name.strip().lower()] = status.strip().upper()
            except ValueError:
                continue

    if not attendance_by_date:
        print(f"No attendance records found for {month_input} {year}.")
        return
        
    dates = sorted(attendance_by_date.keys())
    
    # 2. Analyze trends for each student
    consecutive_absence_flags = {}
    high_absence_flags = {}
    
    for student in students:
        name = student[0]
        student_lower = name.lower()
        
        # Track consecutive absences
        max_consecutive_absences = 0
        current_consecutive_absences = 0
        
        # Track total stats for percentage calculation
        total_days_tracked = 0
        total_absent = 0

        for i, date in enumerate(dates):
            status = attendance_by_date[date].get(student_lower, 'N/A') # Use N/A if student not in record (e.g. joined later)
            
            if status == 'A':
                total_absent += 1
                total_days_tracked += 1
                current_consecutive_absences += 1
            
            elif status in ['P', 'L']:
                total_days_tracked += 1
                if current_consecutive_absences >= CONSECUTIVE_ABSENCE_THRESHOLD:
                    max_consecutive_absences = max(max_consecutive_absences, current_consecutive_absences)
                current_consecutive_absences = 0
            
            # Update max if streak is ongoing at end of month
            if i == len(dates) - 1 and current_consecutive_absences >= CONSECUTIVE_ABSENCE_THRESHOLD:
                max_consecutive_absences = max(max_consecutive_absences, current_consecutive_absences)
        
        # Final checks
        if max_consecutive_absences >= CONSECUTIVE_ABSENCE_THRESHOLD:
            consecutive_absence_flags[name] = max_consecutive_absences
            
        if total_days_tracked > 0:
            absence_percentage = (total_absent / total_days_tracked) * 100
            if absence_percentage >= HIGH_ABSENCE_PERCENTAGE:
                high_absence_flags[name] = absence_percentage

    # 3. Print Results
    
    print(f"\n--- Analysis Results for {month_input} {year} ---")
    
    # Consecutive Absences Report
    if consecutive_absence_flags:
        print(f"\n🚨 CONSECUTIVE ABSENCE ALERT (>= {CONSECUTIVE_ABSENCE_THRESHOLD} Days):")
        print("-" * 40)
        for name, streak in sorted(consecutive_absence_flags.items()):
            print(f"| {name:<20} | {streak} days missed in a row |")
        print("-" * 40)
    else:
        print("\n✅ No students flagged for long consecutive absence streaks.")

    # High Absence Rate Report
    if high_absence_flags:
        print(f"\n⚠️ HIGH ABSENCE RATE ALERT (>= {HIGH_ABSENCE_PERCENTAGE}% of Days):")
        print("-" * 40)
        for name, percentage in sorted(high_absence_flags.items(), key=lambda item: item[1], reverse=True):
            print(f"| {name:<20} | {percentage:.2f}% Absent |")
        print("-" * 40)
    else:
        print("\n✅ No students flagged for high overall absence rate.")

# --- Main menu ---
def main():
    print("Welcome to My Academy Attendance System")

    while True:
        print("\nMenu:")
        print("1. Student Management")
        print("2. Take attendance and send absence messages")
        print("3. Backup")
        print("4. View and Edit Attendance Records")
        print("5. Copy attendance to Excel file")
        print("6. Fees Management")
        print("7. Send Monthly Attendance Stats to Parents")
        print("8. Exit")

        choice = input("Choose an option: ").strip()
        if not choice.isdigit():
            print("Invalid input. Please enter a number.")
            continue

        if choice == '1':
            while True:
                print("\nStudent Management:")
                print("1. Add new student(s)")
                print("2. Delete a student")
                print("3. View student attendance stats (Specific Student)")
                print("4. View date-wise attendance for a student")
                print("5. View and Export Student Stats (Table Format)")
                print("6. Attendance Trend Analysis")
                print("7. Back to Main Menu")
                
                sub_choice = input("Choose an option: ").strip()
                if sub_choice == '1':
                    add_student()
                elif sub_choice == '2':
                    delete_student()
                elif sub_choice == '3':
                    view_student_stats()
                elif sub_choice == '4':
                    view_attendance_by_date()
                elif sub_choice == '5':
                    print_student_stats()
                elif sub_choice == '6':
                    analyze_attendance_trends()
                elif sub_choice == '7':
                    break
                else:
                    print("Invalid choice. Please enter a number between 1 and 7.")

        elif choice == '2':
            take_attendance()
        elif choice == '3':
            while True:
                print("\nBackup:")
                print("1. Create Backup")
                print("2. Restore from Backup")
                print("3. Back to Main Menu")

                sub_choice = input("Choose an option: ").strip()
                if sub_choice == '1':
                    create_backup()
                elif sub_choice == '2':
                    restore_backup()
                elif sub_choice == '3':
                    break
                else:
                    print("Invalid choice. Please enter a number between 1 and 3.")

        elif choice == '4':
            while True:
                print("\nView and Edit Attendance:")
                print("1. View attendance of a specific date")
                print("2. Edit attendance record for a date")
                print("3. Back to Main Menu")

                sub_choice = input("Choose an option: ").strip()
                if sub_choice == '1':
                    view_attendance_on_specific_date()
                elif sub_choice == '2':
                    edit_attendance_record()
                elif sub_choice == '3':
                    break
                else:
                    print("Invalid choice. Please enter a number between 1 and 3.")

        elif choice == '5':
            txt_to_xls()
        elif choice == '6':
            while True:
                print("\nFees Management:")
                print("1. Check All Student's Fee Stats")
                print("2. Enter Fee Submission")
                print("3. Check Specific Student's Fee Stats")
                print("4. Send monthly fee stats (to PHONE_NO)")
                print("5. View/Delete Fee Submission")
                print("6. Back to Main Menu")

                sub_choice = input("Choose an option: ").strip()
                if sub_choice == '1':
                    check_fee_stats()
                elif sub_choice == '2':
                    record_fee_submission()
                elif sub_choice == '3':
                    check_specific_student_fee_stats()
                elif sub_choice == '4':
                    send_monthly_fee_stats()
                elif sub_choice == '5':
                    view_or_delete_fee_submission()
                elif sub_choice == '6':
                    break
                else:
                    print("Invalid choice. Please enter a number between 1 and 6.")

        elif choice == '7':
            send_monthly_attendance_stats_to_parents()
        elif choice == '8':
            print("Goodbye! Exiting program.")
            break
        else:
            print("Invalid choice! Please enter a number between 1 and 8.")

        continue_menu = input("\nDo you want to go back to the main menu? (y/n): ").lower()
        if continue_menu != 'y':
            print("Goodbye! Exiting program.")
            break

if __name__ == "__main__":
    main()