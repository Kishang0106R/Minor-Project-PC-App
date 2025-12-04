import smtplib
import sys
import sqlite3
from email.message import EmailMessage
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QTextEdit, QPushButton, QGroupBox, QLabel,
    QScrollArea, QFrame, QMessageBox
)
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtCore import Qt

# Import database connection function
from db import create_school_table, create_teacher_table, get_db_connection, hash_password

class SchoolRegistrationForm(QWidget):
    """
    A PyQt6 implementation of the school registration web form.
    """
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.apply_styles()
        # OTP data
        self.generated_otp = None
        self.pending_school_data = None
        self.pending_teacher_data = None

    
    def init_ui(self):
        self.setWindowTitle("School Registration")
        self.showMaximized()# Set a minimum size

        # --- Root Layout (for centering) ---
        root_layout = QHBoxLayout(self)
        root_layout.addStretch(1) # Spacer

        # --- Scroll Area ---
        # The form can be long, so we put everything in a scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setObjectName("ScrollArea")
        
        # --- Main Container Frame (like .registration-container) ---
        self.container_frame = QFrame()
        self.container_frame.setObjectName("RegistrationContainer")
        container_layout = QVBoxLayout(self.container_frame)
        container_layout.setSpacing(20)

        # --- Title ---
        title_label = QLabel("School Registration")
        title_label.setObjectName("TitleLabel")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(title_label)

        # --- School & Principal Details GroupBox (like <fieldset>) ---
        school_gb = QGroupBox("School & Principal Details")
        school_layout = QFormLayout(school_gb)
        school_layout.setSpacing(15)

        self.school_name = QLineEdit()
        self.school_code = QLineEdit()
        self.district = QComboBox()
        self.district.addItems([
            "Select District", "Central Delhi", "East Delhi", "New Delhi", 
            "North Delhi", "North East Delhi", "North West Delhi", 
            "South Delhi", "South East Delhi", "South West Delhi", "West Delhi"
        ])
        self.school_type = QComboBox()
        self.school_type.addItems(["Select Type", "Govt", "Govt Aided", "Private"])
        self.address = QTextEdit()
        self.address.setAcceptRichText(False)
        self.address.setFixedHeight(80) # Like rows="3"
        self.principal_name = QLineEdit()
        self.principal_mobile = QLineEdit()
        self.principal_mobile.setPlaceholderText("XXXXXXXXXX")
        self.principal_email = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Minimum 6 characters")
        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.EchoMode.Password)
        
        school_layout.addRow("School Name *:", self.school_name)
        school_layout.addRow("School Code / DOE ID *:", self.school_code)
        school_layout.addRow("District / Zone *:", self.district)
        school_layout.addRow("School Type *:", self.school_type)
        school_layout.addRow("School Address *:", self.address)
        school_layout.addRow("Principal Name *:", self.principal_name)
        school_layout.addRow("Principal Mobile *:", self.principal_mobile)
        school_layout.addRow("Principal Email *:", self.principal_email)
        school_layout.addRow("Password *:", self.password)
        school_layout.addRow("Confirm Password *:", self.confirm_password)
        
        container_layout.addWidget(school_gb)
        
        # --- Teacher Details GroupBox ---
        teacher_gb = QGroupBox("Teacher Details")
        teacher_main_layout = QVBoxLayout(teacher_gb)
        
        # This layout will hold the dynamic teacher blocks
        self.teachers_layout = QVBoxLayout()
        self.teachers_layout.setSpacing(10)
        
        teacher_main_layout.addLayout(self.teachers_layout)
        
        self.add_teacher_btn = QPushButton("Add Another Teacher")
        self.add_teacher_btn.setObjectName("addTeacherBtn")
        self.add_teacher_btn.clicked.connect(self.add_teacher_block)
        teacher_main_layout.addWidget(self.add_teacher_btn)
        
        container_layout.addWidget(teacher_gb)

        # --- OTP Section (Hidden) ---
        self.otp_gb = QGroupBox("Email Verification")
        otp_layout = QFormLayout(self.otp_gb)
        self.otp_input = QLineEdit()
        self.otp_input.setPlaceholderText("Enter OTP sent to your email")
        self.resend_otp_btn = QPushButton("Resend OTP")
        self.resend_otp_btn.hide()
        
        self.verify_otp_btn = QPushButton("Verify OTP")
        self.verify_otp_btn.setObjectName("verifyOtpBtn")
        self.verify_otp_btn.clicked.connect(self.verify_otp_and_register)

        otp_layout.addRow("Enter 6-digit OTP *:", self.otp_input)
        otp_layout.addRow(self.verify_otp_btn)
        otp_layout.addRow(self.resend_otp_btn)
        self.otp_gb.hide() # Hide it initially
        container_layout.addWidget(self.otp_gb)

        # --- OTP Notice ---
        otp_notice = QLabel("<strong>Note:</strong> After registration, an OTP will be sent to the principal's email for verification.")
        otp_notice.setObjectName("otpNotice")
        otp_notice.setWordWrap(True)
        container_layout.addWidget(otp_notice)

        # --- Form Buttons ---
        buttons_layout = QHBoxLayout()
        self.submit_btn = QPushButton("Submit")
        self.submit_btn.setObjectName("submitBtn")
        self.submit_btn.clicked.connect(self.handle_submit)
        
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.setObjectName("resetBtn")
        self.reset_btn.clicked.connect(self.handle_reset)
        
        buttons_layout.addWidget(self.submit_btn)
        buttons_layout.addWidget(self.reset_btn)
        container_layout.addLayout(buttons_layout)

        # --- Message Label ---
        self.message_label = QLabel("This is a message")
        self.message_label.setObjectName("messageLabel")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setWordWrap(True)
        self.message_label.hide()
        container_layout.addWidget(self.message_label)
        
        # --- Final Setup ---
        self.add_teacher_block() # Add the first teacher block
        
        scroll_area.setWidget(self.container_frame)
        root_layout.addWidget(scroll_area, 0) # 0 stretch factor
        root_layout.addStretch(1) # Spacer

    def add_teacher_block(self):
        """
        Dynamically adds a new QGroupBox for a teacher's details.
        """
        teacher_block = QGroupBox()
        teacher_block.setObjectName("teacherBlock")
        
        # Main layout for the block (form + remove button)
        block_main_layout = QVBoxLayout(teacher_block)
        
        # Form layout for the fields
        block_form_layout = QFormLayout()
        block_form_layout.setSpacing(10)

        name = QLineEdit()
        designation = QComboBox()
        designation.addItems([
            "Select Designation", "PGT", "TGT", "PRT", 
            "Coordinator", "Principal", "Vice Principal", "Other"
        ])
        subject = QLineEdit()
        class_assigned = QComboBox()
        class_assigned.addItems(["Select Class", "11", "12", "Both"])
        email = QLineEdit()
        mobile = QLineEdit()
        mobile.setPlaceholderText("XXXXXXXXXX")

        block_form_layout.addRow("Teacher Name *:", name)
        block_form_layout.addRow("Designation *:", designation)
        block_form_layout.addRow("Subject:", subject)
        block_form_layout.addRow("Class Assigned *:", class_assigned)
        block_form_layout.addRow("Email:", email)
        block_form_layout.addRow("Mobile Number *:", mobile)
        password = QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        password.setPlaceholderText("Minimum 6 characters")
        block_form_layout.addRow("Password *:", password)
        
        block_main_layout.addLayout(block_form_layout)

        # Remove Button
        remove_btn = QPushButton("Remove Teacher")
        remove_btn.setObjectName("removeTeacherBtn")
        
        # Connect the button click to remove this specific block
        # We use a lambda to pass the 'teacher_block' widget itself
        remove_btn.clicked.connect(lambda: self.remove_teacher_block(teacher_block))
        
        block_main_layout.addWidget(remove_btn)
        
        self.teachers_layout.addWidget(teacher_block)
        self.renumber_teachers()

    def remove_teacher_block(self, block_widget):
        """
        Removes a teacher block widget and renumbers the rest.
        """
        # Hiding and deleting ensures it's properly removed
        block_widget.hide()
        block_widget.deleteLater()
        self.renumber_teachers()

    def renumber_teachers(self):
        """
        Updates the titles of the teacher blocks (e.g., "Teacher 1", "Teacher 2").
        """
        for i in range(self.teachers_layout.count()):
            widget = self.teachers_layout.itemAt(i).widget()
            if isinstance(widget, QGroupBox):
                widget.setTitle(f"Teacher {i + 1}")

    def show_message(self, text, status="loading"):
        """
        Displays a status message (success, error, or loading).
        Uses QSS properties to change style.
        """
        self.message_label.setText(text)
        self.message_label.setProperty("status", status) # for QSS
        
        # Re-apply stylesheet to update property-based styles
        self.message_label.setStyleSheet(self.styleSheet())
        self.message_label.show()

    def handle_submit(self):
        """
        Handles initial form submission (before OTP).
        We DO NOT insert into database yet.
        Instead:
        1. Validate
        2. Store data temporarily
        3. Send OTP
        4. Show OTP box
        """
        self.show_message("Processing registration...", "loading")

        if self.password.text() != self.confirm_password.text():
            self.show_message("Error: Passwords do not match.", "error")
            return

        if len(self.password.text()) < 6:
            self.show_message("Error: Password must be at least 6 characters.", "error")
            return

        # Collect school data
        school_data = {
            'school_name': self.school_name.text(),
            'school_code': self.school_code.text(),
            'district': self.district.currentText(),
            'school_type': self.school_type.currentText(),
            'address': self.address.toPlainText(),
            'principal_name': self.principal_name.text(),
            'principal_mobile': self.principal_mobile.text(),
            'principal_email': self.principal_email.text(),
            'password': self.password.text()
        }

        # Collect teacher data
        teachers = []
        for i in range(self.teachers_layout.count()):
            widget = self.teachers_layout.itemAt(i).widget()
            if isinstance(widget, QGroupBox):
                layout = widget.layout()
                form_layout = layout.itemAt(0).layout()

                name = form_layout.itemAt(1).widget().text()
                designation = form_layout.itemAt(3).widget().currentText()
                subject = form_layout.itemAt(5).widget().text()
                class_assigned = form_layout.itemAt(7).widget().currentText()
                email = form_layout.itemAt(9).widget().text()
                mobile = form_layout.itemAt(11).widget().text()
                password = form_layout.itemAt(13).widget().text()

                teachers.append({
                    "name": name,
                    "designation": designation,
                    "subject": subject,
                    "class_assigned": class_assigned,
                    "email": email,
                    "mobile": mobile,
                    "password": password
                })

        # Validate teacher data
        for teacher in teachers:
            if (
                not teacher["name"]
                or teacher["designation"] == "Select Designation"
                or teacher["class_assigned"] == "Select Class"
                or not teacher["mobile"]
                or not teacher["password"]
            ):
                self.show_message("Error: All required teacher fields must be filled.", "error")
                return

            if len(teacher["password"]) < 6:
                self.show_message("Error: Teacher password must be at least 6 characters.", "error")
                return

        # OTP email: principal email
        principal_email = school_data["principal_email"]

        if not principal_email:
            self.show_message("Error: Principal email is required for OTP.", "error")
            return

        # Generate OTP
        import random
        self.generated_otp = str(random.randint(100000, 999999))

        # Store data temporarily
        self.pending_school_data = school_data
        self.pending_teacher_data = teachers

        # Send OTP
        self.send_principal_otp(principal_email, self.generated_otp)

        # Show OTP section
        self.otp_gb.show()
        self.show_message(f"OTP sent to {principal_email}. Please verify.", "success")

    def send_principal_otp(self, email, otp):
        sender = "kishansingh337502@gmail.com"
        app_password = "ybrz obvg gbbw zeyz"  # Gmail App Password

        try:
            msg = EmailMessage()
            msg["Subject"] = "School Registration OTP Verification"
            msg["From"] = sender
            msg["To"] = email
            msg.set_content(
                f"Your OTP for School Registration is: {otp}\n"
                f"Do not share this OTP with anyone."
            )

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                smtp.login(sender, app_password)
                smtp.send_message(msg)

            self.show_message(f"OTP sent to {email}", "success")

        except Exception as e:
            self.show_message(f"Failed to send OTP: {e}", "error")


    def handle_reset(self):
        """
        Resets all fields in the form to their default state.
        """
        # Reset school fields
        self.school_name.clear()
        self.school_code.clear()
        self.district.setCurrentIndex(0)
        self.school_type.setCurrentIndex(0)
        self.address.clear()
        self.principal_name.clear()
        self.principal_mobile.clear()
        self.principal_email.clear()
        self.password.clear()
        self.confirm_password.clear()

        # Remove all teacher blocks
        while self.teachers_layout.count() > 0:
            item = self.teachers_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # Add one new, empty teacher block
        self.add_teacher_block()

        # Hide messages and OTP section
        self.message_label.hide()
        self.otp_gb.hide()

    def verify_otp_and_register(self):
        """
        Called after clicking verify OTP button.
        """
        entered = self.otp_input.text()

        if not entered:
            self.show_message("Please enter OTP.", "error")
            return

        if entered != self.generated_otp:
            self.show_message("Invalid OTP. Please try again.", "error")
            return

        # OTP is correct → Save data into database
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            school = self.pending_school_data

            cursor.execute("""
                INSERT INTO schools
                (name, email, password, school_name, school_code, district, school_type, address, mobile, principal_name, zone)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                school['principal_name'],
                school['principal_email'],
                hash_password(school['password']),
                school['school_name'],
                school['school_code'],
                school['district'],
                school['school_type'],
                school['address'],
                school['principal_mobile'],
                school['principal_name'],
                school['district']
            ))

            school_id = cursor.lastrowid

            # Insert teachers
            for t in self.pending_teacher_data:
                cursor.execute("""
                    INSERT INTO teachers
                    (school_id, name, designation, subject, class_assigned, email, mobile, password)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    school_id,
                    t["name"],
                    t["designation"],
                    t["subject"],
                    t["class_assigned"],
                    t["email"],
                    t["mobile"],
                    hash_password(t["password"])
                ))

            conn.commit()
            conn.close()

            self.show_message("Registration successful!", "success")
            self.otp_gb.hide()

            # Reset pending data
            self.pending_school_data = None
            self.pending_teacher_data = None
            self.generated_otp = None

        except sqlite3.Error as e:
            self.show_message(f"Database error: {e}", "error")

    def apply_styles(self):
        """
        Applies a QSS (Qt Style Sheet) to mimic the CSS from the web form.
        """
        STYLESHEET = """
        /* Main window (like body) */
        QWidget {
            font-family: "Poppins", "Segoe UI", sans-serif;
            background-color: #f0f2f5; /* Light gray background */

        }

        /* The main white form container */
        QFrame#RegistrationContainer {
            background: #ffffff;
            border-radius: 12px;
            padding: 30px 30px; /* Adjusted padding */
            /* QSS doesn't have box-shadow, so we use a border */
            border: 1px solid #ddd;
            margin: 20px;
        }

        /* The scroll area itself should be transparent */
        QScrollArea#ScrollArea {
            border: none;
            background: transparent;
        }

        /* Title Label (like h2) */
        QLabel#TitleLabel {
            font-size: 24px;
            font-weight: 600;
            color: #333;
            margin-bottom: 20px;
        }

        /* Fieldset (QGroupBox) */
        QGroupBox {
            border: 1px solid #ccc;
            border-radius: 8px;
            margin-bottom: 25px;
            padding: 25px 20px 20px 20px; /* Top padding for legend */
            background: #fafafa;
        }

        /* Legend (QGroupBox Title) */
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 10px;
            margin-left: 10px; /* Position it inset */
            font-weight: 600;
            color: #5b86e5;
            font-size: 16px;
        }

        /* Labels (from QFormLayout) */
        QLabel {
            font-weight: 500;
            color: #000000;
            font-size: 14px;
            margin-bottom: 6px; /* QSS doesn't apply this in forms */
        }

        /* Inputs, Selects, TextAreas */
        QLineEdit, QComboBox, QTextEdit {
            width: 100%;
            padding: 15px;
            font-size: 14px;
            border: 1px solid #ccc;
            border-radius: 6px;
            min-height: 20px;
            color: black;
        }

        /* QComboBox dropdown items */
        QComboBox QAbstractItemView {
            color: black;
        }

        QTextEdit {
            background-color: #fff; /* QTextEdit needs explicit bg */
        }

        /* Focus state */
        QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
            border-color: #5b86e5;
            outline: none; /* QSS doesn't use outline */
        }

        /* Buttons */
        QPushButton {
            border: none;
            outline: none;
            padding: 10px 18px;
            border-radius: 6px;
            font-size: 15px;
            font-weight: 500;
        }

        /* Add Teacher Button */
        QPushButton#addTeacherBtn {
            background: #5b86e5;
            color: white;
            margin-top: 10px;
        }
        QPushButton#addTeacherBtn:hover {
            background: #4a74d4;
        }

        /* Remove Teacher Button */
        QPushButton#removeTeacherBtn {
            background: #e74c3c;
            color: white;
            margin-top: 10px;
        }
        QPushButton#removeTeacherBtn:hover {
            background: #c0392b;
        }

        /* Submit Button */
        QPushButton#submitBtn {
            background: #36d1dc;
            color: white;
        }
        QPushButton#submitBtn:hover {
            background: #2aa8b0;
        }

        /* Reset Button */
        QPushButton#resetBtn {
            background: #f0f0f0;
            color: #333;
        }
        QPushButton#resetBtn:hover {
            background: #ddd;
        }

        /* Verify OTP Button */
        QPushButton#verifyOtpBtn {
            background: #28a745;
            color: white;
        }
        QPushButton#verifyOtpBtn:hover {
            background: #218838;
        }

        /* Teacher Block (inner groupbox) */
        QGroupBox#teacherBlock {
            border: 1px solid #ddd;
            background: #fff;
            padding: 15px;
            border-radius: 8px;
            margin-top: 10px;
        }
        QGroupBox#teacherBlock::title {
            color: #444;
            font-size: 16px;
        }

        /* OTP Notice Box */
        QLabel#otpNotice {
            background: #e8f0ff;
            padding: 10px;
            border-left: 4px solid #5b86e5;
            border-radius: 4px;
            font-size: 14px;
            color: #333;
            margin-bottom: 20px;
        }

        /* Message Box */
        QLabel#messageLabel {
            padding: 10px 15px;
            margin-top: 15px;
            border-radius: 6px;
            font-size: 14px;
            border: 1px solid transparent;
        }
        /* Message Statuses (using properties) */
        QLabel#messageLabel[status="success"] {
            background: #eafbea;
            color: #2d862d;
            border-color: #9fe79f;
        }
        QLabel#messageLabel[status="error"] {
            background: #ffe4e4;
            color: #d9534f;
            border-color: #f5b7b1;
        }
        QLabel#messageLabel[status="loading"] {
            background: #fff5e6;
            color: #b36b00;
            border-color: #ffd280;
        }
        """
        self.setStyleSheet(STYLESHEET)

def set_up_database():
    """
    Sets up the database by creating necessary tables.
    """
    create_school_table()
    create_teacher_table()

if __name__ == "__main__":
    set_up_database()
    app = QApplication(sys.argv)
    # Set app font
    font = QFont("Poppins")
    font.setPointSize(10)
    app.setFont(font)

    window = SchoolRegistrationForm()
    window.show()
    sys.exit(app.exec())
