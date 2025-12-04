import sys
import sqlite3

# --- Try to import the Leaderboard App ---
# This assumes you saved the first file as 'leaderboard_app.py'
try:
    from app import LeaderboardApp
    LEADERBOARD_AVAILABLE = True
except ImportError:
    print("Leaderboard app (app.py) not found. Link will be disabled.")
    LEADERBOARD_AVAILABLE = False

try:
    from PrincipalLogin import PrincipalLoginWindow
    PRINCIPAL_LOGIN_AVAILABLE = True
except ImportError:
    print("Principal login app (PrincipalLogin.py) not found. Link will be disabled.")
    PRINCIPAL_LOGIN_AVAILABLE = False

try:
    from TeacherAdmin import TeacherAdminPanel
    TEACHER_ADMIN_AVAILABLE = True
except ImportError:
    print("TeacherAdmin.py not found. Using placeholder.")
    TEACHER_ADMIN_AVAILABLE = False

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QLineEdit, QPushButton
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, pyqtSignal

# --- DATABASE CONFIGURATION ---
# SQLite database file
DB_FILE = 'minor.db'

# Import database connection function
from db import get_db_connection, hash_password, verify_password
# ------------------------------


class ClickableLabel(QLabel):
    """A QLabel that emits a 'clicked' signal when clicked."""
    clicked = pyqtSignal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, ev):
        self.clicked.emit()


class TeacherAdminWindow(QMainWindow):
    """Placeholder window for after successful teacher login."""
    def __init__(self, teacher_data):
        super().__init__()
        self.teacher_data = teacher_data
        self.setWindowTitle("Teacher Admin Panel")
        self.setGeometry(200, 200, 600, 400)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        name = self.teacher_data.get('name', 'Teacher')
        school = self.teacher_data.get('school_name', 'your school')
        
        welcome_label = QLabel(f"Welcome, {name}!")
        welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_label.setFont(QFont("Poppins", 18, QFont.Weight.Bold))
        layout.addWidget(welcome_label)
        
        school_label = QLabel(f"Managing: {school}")
        school_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        school_label.setFont(QFont("Poppins", 14))
        layout.addWidget(school_label)


class TeacherLoginWindow(QMainWindow):
    """The Teacher Admin Login Window."""
    def __init__(self):
        super().__init__()
        self.leaderboard_window = None      # To hold leaderboard instance
        self.admin_window = None            # To hold admin window instance

        self.setWindowTitle("Teacher Admin Login")

        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        # Main central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        central_layout = QVBoxLayout(central_widget)
        central_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Login Container
        self.login_container = QWidget()
        self.login_container.setObjectName("LoginContainer")
        self.login_container.setFixedWidth(380)
        
        container_layout = QVBoxLayout(self.login_container)
        container_layout.setContentsMargins(35, 40, 35, 40)
        container_layout.setSpacing(15)

        # Form Title
        form_title = QLabel("Teacher Admin Login")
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
        
        # Teacher Email
        container_layout.addWidget(QLabel("Teacher Email"))
        self.email_input = QLineEdit(placeholderText="Enter teacher email")
        container_layout.addWidget(self.email_input)
        
        # School Password
        container_layout.addWidget(QLabel("School Password"))
        self.password_input = QLineEdit(placeholderText="Enter school password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        container_layout.addWidget(self.password_input)
        
        # Login Button
        self.login_button = QPushButton("Login to Teacher Admin")
        self.login_button.setObjectName("ActionButton")
        self.login_button.clicked.connect(self.handle_login)
        container_layout.addWidget(self.login_button)

        # Leaderboard Link
        self.leaderboard_link = ClickableLabel("🏆 View Leaderboard")
        self.leaderboard_link.setObjectName("ToggleLink")
        self.leaderboard_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if LEADERBOARD_AVAILABLE:
            self.leaderboard_link.clicked.connect(self.open_leaderboard)

        else:
            self.leaderboard_link.setText("🏆 Leaderboard (disabled)")
            self.leaderboard_link.setEnabled(False)
        container_layout.addWidget(self.leaderboard_link)

        self.principal_link = ClickableLabel("Login as Principal Admin")
        self.principal_link.setObjectName("ToggleLink")
        self.principal_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if PRINCIPAL_LOGIN_AVAILABLE:
            self.principal_link.clicked.connect(self.open_principal_login)
        else:
            self.principal_link.setText("Principal Login (disabled)")
            self.principal_link.setEnabled(False)
        container_layout.addWidget(self.principal_link)

        # Add container to central layout
        central_layout.addWidget(self.login_container)

    def handle_login(self):
        """Processes the login attempt based on PHP logic."""
        email = self.email_input.text()
        password = self.password_input.text()

        if not email or not password:
            self.show_error("Email and password are required.")
            return

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Prepare and bind
                query = "SELECT id, name, school_id, password FROM teachers WHERE email = ?"
                cursor.execute(query, (email,))
                teacher = cursor.fetchone()

                if teacher:
                    stored_password = teacher['password']

                    # Verify the password
                    if verify_password(password, stored_password):
                        # Login successful
                        teacher_data = dict(teacher)
                        # Fetch school_name from schools table using school_id
                        school_id = teacher['school_id']
                        school_name_query = "SELECT school_name FROM schools WHERE id = ?"
                        cursor.execute(school_name_query, (school_id,))
                        school_name_row = cursor.fetchone()
                        if school_name_row:
                            teacher_data['school_name'] = school_name_row['school_name']
                        self.open_teacher_admin(teacher_data)
                    else:
                        # Invalid password
                        self.show_error("Invalid password.")
                else:
                    # User not found
                    self.show_error("Teacher not found.")

        except sqlite3.Error as err:
            self.show_error(f"Database error: {err}")
            print(f"Database Error: {err}")

    def show_error(self, message):
        """Displays an error message in the UI."""
        self.error_label.setText(message)
        self.error_label.setVisible(True)

    def open_teacher_admin(self, teacher_data):
        """Closes login window and opens the teacher admin panel."""
        if TEACHER_ADMIN_AVAILABLE:
            teacher_id = teacher_data['id']
            teacher_name = teacher_data['name']
            school_name = teacher_data['school_name']
            self.admin_window = TeacherAdminPanel(teacher_id, teacher_name, school_name)
            self.admin_window.show()
            self.close()
        else:
            self.admin_window = TeacherAdminWindow(teacher_data)
            self.admin_window.show()
            self.close()

    def open_leaderboard(self):
        """Opens the leaderboard window."""
        if LEADERBOARD_AVAILABLE:
            # Store as member to prevent garbage collection
            self.leaderboard_window = LeaderboardApp()
            self.leaderboard_window.show()
            self.close()

    def open_principal_login(self):
        """Opens the Principal Login window."""
        if PRINCIPAL_LOGIN_AVAILABLE:
            self.principal_login_window = PrincipalLoginWindow()
            self.principal_login_window.show()
            self.close()

    def apply_styles(self):
        """Applies the QSS stylesheet."""
        qss = """
        QMainWindow {
            font-family: "Poppins", sans-serif;
            background-color: #f0f2f5; /* Fallback background */
        }
        
        #LoginContainer {
            background: #fff;
            padding: 40px 35px;
            border-radius: 15px;
            border: 1px solid #ddd; /* Simulates shadow */
        }
        
        #FormTitle {
            font-size: 22px;
            font-weight: 600;
            color: #333;
            margin-bottom: 10px;
        }
        
        /* Input Fields Styling */
        QLabel {
            font-size: 14px;
            color: #444;
            margin-bottom: 2px;
        }
        
        QLineEdit {
            padding: 11px 12px;
            border-radius: 8px;
            border: 1px solid #ccc;
            font-size: 14px;
        }
        
        QLineEdit:focus {
            border-color: #6e8efb;
        }
        
        /* Action Button */
        QPushButton#ActionButton {
            padding: 12px;
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 15px;
            margin-top: 10px;
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6e8efb, stop:1 #a777e3);
        }
        
        QPushButton#ActionButton:hover {
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #5a7de1, stop:1 #9268da);
        }

        /* Toggle/Back Link */
        QLabel#ToggleLink {
            color: #6e8efb;
            font-weight: 500;
            font-size: 14px;
            margin-top: 10px;
        }
        
        QLabel#ToggleLink:hover {
            color: #a777e3;
        }
        
        /* Error Message */
        QLabel#ErrorMessage {
            color: red;
            font-size: 14px;
            margin-top: -5px;
            margin-bottom: 5px;
        }
        """
        self.setStyleSheet(qss)


if __name__ == '__main__':
    app = QApplication(sys.argv)

    # Run TeacherLoginWindow directly
    window = TeacherLoginWindow()
    window.show()

    sys.exit(app.exec())
