import sys
import sqlite3

# --- Try to import other app windows ---
# --- These files must be in the same directory ---
try:
    from app import LeaderboardApp
    LEADERBOARD_AVAILABLE = True
except ImportError:
    print("Leaderboard app (app.py) not found. Link will be disabled.")
    LEADERBOARD_AVAILABLE = False

try:
    from TeacherLogin import TeacherLoginWindow
    TEACHER_LOGIN_AVAILABLE = True
except ImportError:
    print("Teacher Login app (TeacherLogin.py) not found. Link will be disabled.")
    TEACHER_LOGIN_AVAILABLE = False

try:
    from SchoolRegistration import SchoolRegistrationForm
    REGISTRATION_AVAILABLE = True
except ImportError:
    print("School Registration app (SchoolRegistration.py) not found. Registration link will be disabled.")
    REGISTRATION_AVAILABLE = False

try:
    from PrincipalAdmin import PrincipalDashboard
    PRINCIPAL_ADMIN_AVAILABLE = True
except ImportError:
    print("Principal Admin app (PrincipalAdmin.py) not found. Link will be disabled.")
    PRINCIPAL_ADMIN_AVAILABLE = False

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QLineEdit, QPushButton
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, pyqtSignal as Signal

# --- DATABASE CONFIGURATION ---
# SQLite database file
DB_FILE = 'minor.db'

# Import database connection function
from db import get_db_connection, hash_password, verify_password
# ------------------------------


class ClickableLabel(QLabel):
    """A QLabel that emits a 'clicked' signal when clicked."""
    clicked = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, ev):
        self.clicked.emit()


class PrincipalAdminPanel(QMainWindow):
    """Placeholder window for after successful principal login."""
    def __init__(self, school_data):
        super().__init__()
        self.school_data = school_data
        self.setWindowTitle("Principal Login Panel")
        self.setGeometry(200, 200, 700, 500)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        school_name = self.school_data.get('school_name', 'Your School')

        welcome_label = QLabel(f"Welcome, Principal of {school_name}!")
        welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_label.setFont(QFont("Poppins", 18, QFont.Bold))
        layout.addWidget(welcome_label)


class SchoolRegistrationWindow(QMainWindow):
    """Placeholder window for school registration."""
    def __init__(self, parent_window=None):
        super().__init__()
        self.parent_window = parent_window
        self.setWindowTitle("Register Your School")
        self.setGeometry(200, 200, 500, 400)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        label = QLabel("School Registration Form")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setFont(QFont("Poppins", 16, QFont.Bold))
        layout.addWidget(label)
        
        # Add a back button
        back_button = QPushButton("Back to Principal Login")
        back_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        back_button.clicked.connect(self.go_back)
        layout.addWidget(back_button)

    def go_back(self):
        if self.parent_window:
            self.parent_window.show()
        self.close()

    def closeEvent(self, event):
        """Show parent window when this one is closed."""
        if self.parent_window:
            self.parent_window.show()
        event.accept()


class PrincipalLoginWindow(QMainWindow):
    """The Principal Admin Login Window."""
    def __init__(self):
        super().__init__()

        # To hold instances of other windows
        self.leaderboard_window = None
        self.admin_window = None
        self.teacher_login_window = None
        self.registration_window = None

        self.setWindowTitle("Principal Admin Login")

        # Main background
        self.setObjectName("MainWindow")

        self.init_ui()
        self.apply_styles()
        self.setGeometry(0, 0, 1920, 1080)

    def init_ui(self):
        # Main central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        central_layout = QVBoxLayout(central_widget)
        central_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Login Container
        self.login_container = QWidget()
        self.login_container.setObjectName("LoginContainer")
        self.login_container.setFixedWidth(400)
        
        container_layout = QVBoxLayout(self.login_container)
        container_layout.setContentsMargins(35, 40, 35, 40)
        container_layout.setSpacing(15)

        # Form Title
        form_title = QLabel("Principal Admin Login")
        form_title.setObjectName("FormTitle")
        form_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(form_title)
        
        # Error Message
        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorMessage")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        container_layout.addWidget(self.error_label)
        self.error_label.setVisible(False)
        
        # --- Form Fields ---
        container_layout.addWidget(QLabel("Principal Email"))
        self.email_input = QLineEdit(placeholderText="Enter principal email")
        container_layout.addWidget(self.email_input)
        
        container_layout.addWidget(QLabel("Password"))
        self.password_input = QLineEdit(placeholderText="Enter password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        container_layout.addWidget(self.password_input)
        
        # Login Button
        self.login_button = QPushButton("Login to Principal Admin")
        self.login_button.setObjectName("ActionButton")
        self.login_button.clicked.connect(self.handle_login)
        container_layout.addWidget(self.login_button)

        # Divider
        divider = QLabel("or")
        divider.setObjectName("DividerLabel")
        divider.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(divider)
        
        # Register School Link
        self.register_link = ClickableLabel("🏫 Register your school to get started!")
        self.register_link.setObjectName("RegisterNote")
        self.register_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.register_link.clicked.connect(self.open_registration)
        container_layout.addWidget(self.register_link)

        # Teacher Login Link
        self.teacher_link = ClickableLabel("Login as Teacher Admin")
        self.teacher_link.setObjectName("ToggleLink")
        self.teacher_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if TEACHER_LOGIN_AVAILABLE:
            self.teacher_link.clicked.connect(self.open_teacher_login)
        else:
            self.teacher_link.setText("Login as Teacher Admin (disabled)")
            self.teacher_link.setEnabled(False)
        container_layout.addWidget(self.teacher_link)

        # Leaderboard Link
        self.leaderboard_link = ClickableLabel("🏆 View Leaderboard")
        self.leaderboard_link.setObjectName("ToggleLink")
        self.leaderboard_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if LEADERBOARD_AVAILABLE:
            self.leaderboard_link.clicked.connect(self.open_leaderboard)
        else:
            self.leaderboard_link.setText("🏆 View Leaderboard (disabled)")
            self.leaderboard_link.setEnabled(False)
        container_layout.addWidget(self.leaderboard_link)

        # Add container to central layout
        central_layout.addWidget(self.login_container)

    def handle_login(self):
        """Processes the login attempt based on inferred PHP logic."""
        email = self.email_input.text()
        password = self.password_input.text()

        print(f"Email entered: '{email}'")
        print(f"Password entered: '{password}'")

        if not email or not password:
            self.show_error("Email and password are required.")
            return

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

            # --- INFERRED QUERY ---
            # Adjust table/column names if this is incorrect
            query = "SELECT id, school_name, principal_name, password FROM schools WHERE email = ?"

            cursor.execute(query, (email,))
            school_data = cursor.fetchone()

            print(f"Query result: {school_data}")

            if school_data:
                # Convert tuple to dictionary
                school_data = {
                    'id': school_data[0],
                    'school_name': school_data[1],
                    'principal_name': school_data[2],
                    'password': school_data[3]
                }
                # Verify the input password against the stored hash
                stored_password = school_data['password']
                print(f"Stored password: '{stored_password}'")
                print(f"Input password: '{password}'")
                print(f"Stored password starts with $2b$: {stored_password.startswith('$2b$')}")
                verify_result = verify_password(password, stored_password)
                print(f"Verify result: {verify_result}")

                if verify_result:
                    # Login successful
                    self.open_principal_admin(dict(school_data), email)
                else:
                    # Invalid password
                    self.show_error("Invalid password.")
            else:
                # User not found
                self.show_error("Principal not found.")

            cursor.close()
            conn.close()

        except sqlite3.Error as err:
            self.show_error(f"Database error: {err}")
            print(f"Database Error: {err}")

    def show_error(self, message):
        """Displays an error message in the UI."""
        self.error_label.setText(message)
        self.error_label.setVisible(True)

    def open_principal_admin(self, school_data, login_email):
        """Closes login window and opens the principal admin panel."""
        if PRINCIPAL_ADMIN_AVAILABLE:
            # Extract necessary data for PrincipalDashboard
            school_id = school_data.get('id', 1)  # Assuming id is available, else default to 1
            school_name = school_data.get('school_name', 'Unknown School')
            principal_name = school_data.get('principal_name', 'Principal')  # Assuming principal_name is in school_data

            self.admin_window = PrincipalDashboard(school_id, school_name, principal_name, login_email)
            self.admin_window.show()
            self.close()
        else:
            # Fallback to placeholder if not available
            self.admin_window = PrincipalAdminPanel(school_data)
            self.admin_window.show()
            self.close()

    def open_leaderboard(self):
        if LEADERBOARD_AVAILABLE:
            self.leaderboard_window = LeaderboardApp()
            self.leaderboard_window.show()
            self.close()

    def open_teacher_login(self):
        if TEACHER_LOGIN_AVAILABLE:
            # Pass this window as the parent, so teacher login can come "back"
            self.teacher_login_window = TeacherLoginWindow()
            self.teacher_login_window.show()
            self.hide()

    def open_registration(self):
        self.registration_window = SchoolRegistrationForm()
        self.registration_window.show()
        self.hide()
        
    def closeEvent(self, event):
        """Handle window close event."""
        # This is overridden to prevent the parent window logic,
        # but allows the app to close if this is the main window.
        event.accept()

    def apply_styles(self):
        """Applies the QSS stylesheet."""
        qss = """
        #MainWindow {
            font-family: "Poppins", sans-serif;
            background-color: #f0f2f5;
        }
        
        #LoginContainer {
            background: #fff;
            padding: 40px 35px;
            border-radius: 15px;
            /* A simple border fallback for shadow */
            border: 1px solid #ddd;
        }
        
        #FormTitle {
            font-size: 24px;
            font-weight: 600;
            color: #224abe;
            margin-bottom: 10px;
        }
        
        /* Input Fields Styling */
        QLabel {
            font-family: "Poppins";
            font-size: 14px;
            font-weight: 600;
            color: #555;
            margin-bottom: 10px; /* Tighten up spacing */
            margin-top: 10px;
        }
        
        QLineEdit {
            font-family: "Poppins";
            padding: 10px 12px;
            border-radius: 8px;
            border: 1px solid #ccc;
            font-size: 15px;
            margin-top: 6px;
        }
        
        QLineEdit:focus {
            border-color: #224abe;
        }
        
        /* Action Button */
        QPushButton#ActionButton {
            font-family: "Poppins";
            padding: 10px;
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 16px;
            margin-top: 10px;
            background-color: #224abe;
        }
        
        QPushButton#ActionButton:hover {
            background-color: #1e3f8e;
        }
        
        /* Divider */
        QLabel#DividerLabel {
            font-family: "Poppins";
            font-size: 14px;
            color: #888;
            margin-top: 5px;
            margin-bottom: 5px;
        }

        /* Register Note */
        QLabel#RegisterNote {
            font-family: "Poppins";
            background-color: #f0f4ff;
            color: #224abe;
            font-weight: 500;
            border-radius: 8px;
            padding: 12px;
            border: 1px solid #e1e7ff;
            font-size: 14px;
        }
        QLabel#RegisterNote:hover {
            background-color: #e1e7ff;
        }

        /* Toggle/Back Link */
        QLabel#ToggleLink {
            font-family: "Poppins";
            color: #224abe;
            font-weight: 600;
            font-size: 14px;
            margin-top: 5px;
        }
        
        QLabel#ToggleLink:hover {
            text-decoration: underline;
        }
        
        /* Error Message */
        QLabel#ErrorMessage {
            font-family: "Poppins";
            color: red;
            font-size: 14px;
            margin-top: -5px;
            margin-bottom: 5px;
        }
        """
        self.setStyleSheet(qss)


if __name__ == '__main__':
    app = QApplication(sys.argv)

    # Launch PrincipalLoginWindow directly
    window = PrincipalLoginWindow()
    window.show()

    sys.exit(app.exec())
