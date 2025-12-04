import sys
import sqlite3
import time
from functools import partial
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QScrollArea, QGridLayout, QGroupBox,
    QDialog, QDialogButtonBox, QLineEdit, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QTabWidget, QFormLayout,
    QListWidget, QListWidgetItem
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, QSize

try:
    from SettingsWindow import SettingsWindow
    SETTINGS_AVAILABLE = True
except ImportError:
    print("SettingsWindow not found. Settings disabled.")
    SETTINGS_AVAILABLE = False

try:
    from TeacherAdmin import ManageMembersDialog
    TEACHER_ADMIN_AVAILABLE = True
except ImportError:
    print("TeacherAdmin not found. Manage members disabled.")
    TEACHER_ADMIN_AVAILABLE = False
from db import get_db_connection, hash_password, get_team_members, add_student_to_team, remove_student_from_team, get_user_by_email



# ----------------------------------------------------------------------
#  Custom Reusable Widgets
# ----------------------------------------------------------------------

class StatCard(QFrame):
    """A simple card for displaying a statistic."""
    def __init__(self, title, value="..."):
        super().__init__()
        self.setObjectName("StatCard")
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        self.title_label = QLabel(title)
        self.title_label.setObjectName("CardTitle")
        
        self.value_label = QLabel(str(value))
        self.value_label.setObjectName("CardValue")
        
        layout.addWidget(self.title_label, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.value_label, 0, Qt.AlignmentFlag.AlignCenter)
        
    def set_value(self, value):
        self.value_label.setText(str(value))

class TeacherCard(QFrame):
    """A card for displaying a single teacher's info."""
    def __init__(self, name, email, subject):
        super().__init__()
        self.setObjectName("TeacherCard")
        layout = QVBoxLayout(self)
        
        name_label = QLabel(name)
        name_label.setObjectName("TeacherName")
        
        email_label = QLabel(f"<b>Email:</b> {email}")
        subject_label = QLabel(f"<b>Subject:</b> {subject or 'Not specified'}")
        
        layout.addWidget(name_label)
        layout.addWidget(email_label)
        layout.addWidget(subject_label)

class ActionCard(QFrame):
    """A card that acts as a navigation button."""
    def __init__(self, title, text, button_text):
        super().__init__()
        self.setObjectName("ActionCard")
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        
        text_label = QLabel(text)
        text_label.setWordWrap(True)
        
        self.button = QPushButton(button_text)
        self.button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        
        layout.addWidget(title_label, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(text_label, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.button)
        layout.addStretch(1)


# ----------------------------------------------------------------------
#  Main Principal Dashboard Window
# ----------------------------------------------------------------------

class PrincipalDashboard(QMainWindow):
    def __init__(self, school_id, school_name, principal_name, login_email):
        super().__init__()

        # Store "session" data
        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name
        self.login_email = login_email
        
        self.setWindowTitle(f"Principal Admin Panel - {school_name}")
        self.setGeometry(100, 100, 1250, 800)
        
        self.init_ui()
        self.apply_styles()
        
        # Load data on startup
        self.load_dashboard_data()

    def init_ui(self):
        # --- Root Layout ---
        root_widget = QWidget()
        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        
        # --- 1. Header ---
        header_frame = self.create_header()
        root_layout.addWidget(header_frame)
        
        # --- 2. Scroll Area ---
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        # --- Main Content Container ---
        container = QWidget()
        container.setObjectName("Container")
        self.container_layout = QVBoxLayout(container)
        self.container_layout.setSpacing(20)
        
        # --- School Info ---
        self.school_info_group = QGroupBox("School Information")
        self.school_info_layout = QGridLayout()
        self.school_info_group.setLayout(self.school_info_layout)
        self.container_layout.addWidget(self.school_info_group)
        
        # --- Dashboard Stats ---
        self.dashboard_layout = QHBoxLayout()
        self.stat_teachers = StatCard("Total Teachers", "...")
        self.stat_teams = StatCard("Total Teams", "...")
        self.stat_points = StatCard("Total Team Points", "...")
        self.stat_status = StatCard("School Status", "Verified") # Static
        
        self.dashboard_layout.addWidget(self.stat_teachers)
        self.dashboard_layout.addWidget(self.stat_teams)
        self.dashboard_layout.addWidget(self.stat_points)
        self.dashboard_layout.addWidget(self.stat_status)
        self.container_layout.addLayout(self.dashboard_layout)

        # --- Teachers Section ---
        self.teachers_group = QGroupBox("School Teachers")
        self.teachers_layout = QVBoxLayout(self.teachers_group)
        self.teacher_list_layout = QGridLayout() # This will hold the cards
        self.teachers_layout.addLayout(self.teacher_list_layout)
        self.teachers_layout.addStretch(1)
        self.container_layout.addWidget(self.teachers_group)
        
        # --- Actions Section ---
        actions_group = QGroupBox("Actions")
        actions_layout = QGridLayout(actions_group)

        self.manage_teachers_card = ActionCard("Manage Teachers", "Add, edit, or remove teachers.", "Manage Teachers")
        actions_layout.addWidget(self.manage_teachers_card, 0, 0)
        self.manage_teams_card = ActionCard("Manage Teams", "Create and manage student teams.", "Manage Teams")
        actions_layout.addWidget(self.manage_teams_card, 0, 1)
        self.view_reports_card = ActionCard("View Reports", "Generate school reports and analytics.", "View Reports")
        actions_layout.addWidget(self.view_reports_card, 0, 2)
        self.update_profile_card = ActionCard("Update Profile", "Update school and principal details.", "Update Profile")
        actions_layout.addWidget(self.update_profile_card, 1, 0)
        self.settings_card = ActionCard("Settings", "Change password and account settings.", "Settings")
        actions_layout.addWidget(self.settings_card, 1, 1)
        self.container_layout.addWidget(actions_group)

        # Connect buttons
        self.manage_teachers_card.button.clicked.connect(self.open_manage_teachers)
        self.manage_teams_card.button.clicked.connect(self.open_manage_teams)
        self.view_reports_card.button.clicked.connect(self.open_view_reports)
        self.update_profile_card.button.clicked.connect(self.open_update_profile)
        self.settings_card.button.clicked.connect(self.open_settings)

        # --- Set Layouts ---
        scroll_area.setWidget(container)
        root_layout.addWidget(scroll_area, 1) # Scroll area takes stretch
        self.setCentralWidget(root_widget)

    def create_header(self):
        header_frame = QFrame()
        header_frame.setObjectName("Header")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setSpacing(10)

        title_label = QLabel(self.school_name)
        title_label.setObjectName("HeaderTitle")
        subtitle_label = QLabel(f"Welcome, {self.principal_name} ({self.login_email}) (Principal)")
        subtitle_label.setObjectName("HeaderSubtitle")

        header_layout.addWidget(title_label, 0, Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(subtitle_label, 0, Qt.AlignmentFlag.AlignCenter)

        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("LogoutButton")
        self.logout_btn.setFixedSize(100, 35)
        self.logout_btn.clicked.connect(self.logout)

        # Add logout to a top-right corner
        top_layout = QHBoxLayout()
        top_layout.addStretch(1)
        top_layout.addWidget(self.logout_btn)

        header_layout.addLayout(top_layout)

        # Set fixed height for header
        header_frame.setFixedHeight(120)

        return header_frame

    # --- Data Loading ---

    def load_dashboard_data(self):
        """Fetches all dashboard data from the SQLite database."""
        print("Loading dashboard data from database...")
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Fetch school info
                cursor.execute("SELECT * FROM schools WHERE id = ?", (self.school_id,))
                row = cursor.fetchone()
                if row:
                    columns = [desc[0] for desc in cursor.description]
                    school_info = dict(zip(columns, row))
                else:
                    school_info = {}

                # Fetch stats
                cursor.execute("SELECT COUNT(*) as teachers_count FROM teachers WHERE school_id = ?", (self.school_id,))
                teachers_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) as teams_count FROM teams WHERE school_id = ?", (self.school_id,))
                teams_count = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT COALESCE(SUM((p.product_price * o.quantity * 200) + (o.rating * 10000)), 0) as total_points
                    FROM teams t
                    LEFT JOIN orders o ON o.team_id = t.id
                    LEFT JOIN products p ON o.product_id = p.product_id
                    WHERE t.school_id = ?
                """, (self.school_id,))
                total_points = cursor.fetchone()[0]

                # Fetch teachers
                cursor.execute("SELECT name, email, subject FROM teachers WHERE school_id = ?", (self.school_id,))
                columns = [desc[0] for desc in cursor.description]
                teachers = [dict(zip(columns, row)) for row in cursor.fetchall()]

                # Populate dashboard
                self.populate_dashboard({
                    'school_info': school_info,
                    'stats': {
                        'teachers_count': teachers_count,
                        'teams_count': teams_count,
                        'total_team_points': total_points
                    },
                    'teachers': teachers
                })

        except sqlite3.Error as err:
            self.show_error(f"Database error: {err}")
            print(f"Database Error: {err}")

    def populate_dashboard(self, data):
        """Uses the fetched JSON data to populate the UI."""
        
        # --- Populate Stats ---
        stats = data.get('stats', {})
        self.stat_teachers.set_value(stats.get('teachers_count', 0))
        self.stat_teams.set_value(stats.get('teams_count', 0))
        self.stat_points.set_value(stats.get('total_team_points', 0))
        
        # --- Populate School Info ---
        info = data.get('school_info', {})
        self.add_info_item(0, "School Name:", info.get('school_name'))
        self.add_info_item(1, "School Code:", info.get('school_code'))
        self.add_info_item(2, "District:", info.get('district'))
        self.add_info_item(3, "Zone:", info.get('zone'))
        self.add_info_item(4, "Type:", info.get('school_type'))
        self.add_info_item(5, "Address:", info.get('address'))
        self.add_info_item(6, "Email:", info.get('email'))
        self.add_info_item(7, "Mobile:", info.get('mobile'))
        self.add_info_item(8, "Status:", "Verified")
        
        # --- Populate Teachers ---
        teachers = data.get('teachers', [])
        # Clear any existing teacher cards
        while self.teacher_list_layout.count():
            child = self.teacher_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        if not teachers:
            self.teacher_list_layout.addWidget(QLabel("No teachers registered yet."), 0, 0)
        else:
            max_cols = 3 # 3 cards per row
            for i, teacher in enumerate(teachers):
                row = i // max_cols
                col = i % max_cols
                card = TeacherCard(teacher['name'], teacher['email'], teacher.get('subject'))
                self.teacher_list_layout.addWidget(card, row, col)

    def add_info_item(self, index, key, value):
        """Helper to add an item to the school info grid."""
        key_label = QLabel(f"<b>{key}</b>")
        value_label = QLabel(str(value))
        value_label.setWordWrap(True)
        
        # Add to grid layout
        self.school_info_layout.addWidget(key_label, index, 0)
        self.school_info_layout.addWidget(value_label, index, 1)

    def show_error(self, message):
        """Displays an error message in the dashboard area."""
        error_label = QLabel(message)
        error_label.setStyleSheet("color: red; font-size: 16px;")
        # Clear stats and add error
        while self.dashboard_layout.count():
            child = self.dashboard_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.dashboard_layout.addWidget(error_label)

    def open_manage_teams(self):
        """Opens the Manage Teams window."""
        self.manage_teams_window = ManageTeamsWindow(self.school_id, self.school_name, self.principal_name)
        self.manage_teams_window.show()

    def open_view_reports(self):
        """Opens the View Reports window."""
        self.view_reports_window = ViewReportsWindow(self.school_id, self.school_name, self.principal_name)
        self.view_reports_window.show()

    def open_update_profile(self):
        """Opens the Update Profile window."""
        self.update_profile_window = UpdateProfileWindow(self.school_id, self.school_name, self.principal_name)
        self.update_profile_window.show()

    def open_manage_teachers(self):
        """Opens the Manage Teachers window."""
        self.manage_teachers_window = ManageTeachersWindow(self.school_id, self.school_name, self.principal_name)
        self.manage_teachers_window.show()

    def open_settings(self):
        """Opens the Settings window."""
        print(f"open_settings called, SETTINGS_AVAILABLE: {SETTINGS_AVAILABLE}")
        if not SETTINGS_AVAILABLE:
            print("Showing warning message")
            QMessageBox.warning(self, "Feature Unavailable", "Settings module is not available.")
            return
        print("Opening settings window")
        self.settings_window = SettingsWindow(self.school_id, self.school_name, self.principal_name)
        self.settings_window.show()

    def logout(self):
        """Logs out the principal and returns to the login window."""
        from PrincipalLogin import PrincipalLoginWindow
        self.login_window = PrincipalLoginWindow()
        self.login_window.show()
        self.close()

    # --- Stylesheet ---

    def apply_styles(self):
        self.setStyleSheet("""
        /* Base */
        QMainWindow {
            background-color: #f4f4f4;
        }
        QWidget {
            font-family: Arial, sans-serif;
            color: #333;
        }
        
        /* Header */
        QFrame#Header {
            background: #c60000;
            color: white;
        }
        QLabel#HeaderTitle {
            font-size: 28px;
            font-weight: 600;
            color: white;
            margin-bottom: 5px;
        }
        QLabel#HeaderSubtitle {
            font-size: 18px;
            color: white;
        }
        QPushButton#LogoutButton {
            background: white;
            color: #c60000;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: 600;
        }
        QPushButton#LogoutButton:hover {
            background: #eee;
        }
        
        /* Main Container */
        QWidget#Container {
            padding: 20px;
        }
        
        /* Group Boxes (Sections) */
        QGroupBox {
            background: white;
            border-radius: 8px;
            border: 1px solid #ddd;
            padding: 20px;
            margin-bottom: 20px;
        }
        QGroupBox::title {
            color: #c60000;
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 15px;
            padding-left: 5px;
        }
        
        /* Stat Cards */
        QFrame#StatCard {
            background: white;
            border-radius: 8px;
            border: 1px solid #ddd;
            padding: 20px;
            min-height: 120px;
        }
        QLabel#CardTitle {
            color: #c60000;
            font-size: 16px;
            font-weight: 600;
        }
        QLabel#CardValue {
            font-size: 24px;
            font-weight: bold;
            color: #333;
        }
        
        /* Teacher Card */
        QFrame#TeacherCard {
            background: #f9f9f9;
            padding: 15px;
            border-radius: 6px;
            border-left: 4px solid #c60000;
        }
        QLabel#TeacherName {
            color: #c60000;
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        QFrame#TeacherCard QLabel {
            font-size: 14px;
            color: #666;
        }
        
        /* Action Card */
        QFrame#ActionCard {
            background: white;
            border-radius: 8px;
            border: 1px solid #ddd;
            padding: 20px;
        }
        QFrame#ActionCard QLabel {
            color: #666;
            text-align: center;
        }
        QFrame#ActionCard QPushButton {
            background: #c60000;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 4px;
            font-size: 14px;
            font-weight: 500;
        }
        QFrame#ActionCard QPushButton:hover {
            background: #a50000;
        }
        
        /* School Info Grid */
        QGroupBox#SchoolInfo QWidget {
            background: #f9f9f9;
            padding: 10px;
            border-radius: 4px;
        }
        """)

# ----------------------------------------------------------------------
#  Manage Teams Window
# ----------------------------------------------------------------------

class EditTeamDialog(QDialog):
    """A modal dialog for editing an existing team."""
    def __init__(self, team_data, teachers, parent=None):
        super().__init__(parent)
        self.team_data = team_data
        self.teachers = teachers
        self.setWindowTitle("Edit Team")
        self.setMinimumSize(400, 250)

        form_layout = QFormLayout()

        self.name_edit = QLineEdit(team_data.get('team_name', ''))
        self.teacher_combo = QComboBox()
        self.teacher_combo.addItem("Select Teacher", None)
        for teacher in teachers:
            self.teacher_combo.addItem(teacher['name'], teacher['id'])
        # Set current teacher
        current_teacher_id = team_data.get('teacher_id')
        if current_teacher_id:
            index = self.teacher_combo.findData(current_teacher_id)
            if index != -1:
                self.teacher_combo.setCurrentIndex(index)

        form_layout.addRow("Team Name:", self.name_edit)
        form_layout.addRow("Assigned Teacher:", self.teacher_combo)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        main_layout = QVBoxLayout(self)
        main_layout.addLayout(form_layout)
        main_layout.addWidget(self.button_box)

    def get_data(self):
        return {
            'id': self.team_data.get('id'),
            'team_name': self.name_edit.text().strip(),
            'teacher_id': self.teacher_combo.currentData(),
        }

class ManageTeamsWindow(QMainWindow):
    def __init__(self, school_id, school_name, principal_name):
        super().__init__()

        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name

        self.setWindowTitle(f"Manage Teams - {school_name}")
        self.setMinimumSize(900, 700)

        self.init_ui()
        self.load_teachers()
        self.load_teams()

    def init_ui(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #ddd; padding: 10px;")
        header_layout = QHBoxLayout(header_widget)
        header_text_layout = QVBoxLayout()

        self.school_label = QLabel(self.school_name)
        self.school_label.setObjectName("HeaderSchool")
        self.principal_label = QLabel(f"Manage Teams - {self.principal_name} (Principal)")
        self.principal_label.setObjectName("HeaderPrincipal")

        header_text_layout.addWidget(self.school_label)
        header_text_layout.addWidget(self.principal_label)

        nav_button_layout = QHBoxLayout()
        self.home_button = QPushButton("Home")
        self.logout_button = QPushButton("Logout")

        nav_button_layout.addStretch()
        nav_button_layout.addWidget(self.home_button)
        nav_button_layout.addWidget(self.logout_button)
        nav_button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        header_layout.addLayout(header_text_layout, 1)
        header_layout.addLayout(nav_button_layout)

        main_layout.addWidget(header_widget)

        # Message Label
        self.message_label = QLabel("")
        self.message_label.setObjectName("MessageLabel")
        self.message_label.hide()
        main_layout.addWidget(self.message_label)

        # Tabs
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs, 1)

        # Tab 1: Add Team
        self.add_team_tab = QWidget()
        self.add_team_group = QGroupBox()
        add_form_layout = QFormLayout()
        add_form_layout.setSpacing(15)

        self.team_name_input = QLineEdit()
        self.team_name_input.setPlaceholderText("Enter team name")
        self.teacher_combo = QComboBox()
        self.teacher_combo.addItem("Select Teacher", None)

        add_form_layout.addRow(QLabel("Team Name: *"), self.team_name_input)
        add_form_layout.addRow(QLabel("Assigned Teacher:"), self.teacher_combo)

        self.add_team_button = QPushButton("Add Team")
        self.add_team_button.clicked.connect(self.handle_add_team)
        add_form_layout.addRow("", self.add_team_button)

        add_tab_layout = QVBoxLayout(self.add_team_tab)
        self.add_team_group.setLayout(add_form_layout)
        add_tab_layout.addWidget(self.add_team_group)
        add_tab_layout.addStretch()

        # Tab 2: Manage Teams
        self.teams_tab = QWidget()
        self.teams_group = QGroupBox()
        teams_layout = QVBoxLayout(self.teams_group)

        self.teams_table = QTableWidget()
        self.teams_table.setColumnCount(5)
        self.teams_table.setHorizontalHeaderLabels(["Team Name", "Assigned Teacher", "Points", "Members", "Actions"])
        self.teams_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.teams_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.teams_table.setSortingEnabled(True)
        self.teams_table.horizontalHeader().setStretchLastSection(True)
        self.teams_table.setAlternatingRowColors(True)

        teams_layout.addWidget(self.teams_table)
        teams_tab_layout = QVBoxLayout(self.teams_tab)
        teams_tab_layout.addWidget(self.teams_group)

        # Add Tabs
        self.tabs.addTab(self.add_team_tab, "Add New Team")
        self.tabs.addTab(self.teams_tab, "Manage Teams (0)")

        self.setCentralWidget(main_widget)

    def load_teachers(self):
        """Load teachers for the combo box."""
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name FROM teachers WHERE school_id = ?", (self.school_id,))
                teachers = cursor.fetchall()

                self.teachers = [{'id': row[0], 'name': row[1]} for row in teachers]
                self.teacher_combo.clear()
                self.teacher_combo.addItem("Select Teacher", None)
                for teacher in self.teachers:
                    self.teacher_combo.addItem(teacher['name'], teacher['id'])
        except sqlite3.Error as e:
            self.show_message(f"Error loading teachers: {e}", "error")

    def load_teams(self):
        """Load teams into the table."""
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Query teams with teacher name and member count
                cursor.execute("""
                    SELECT t.id, t.team_name,
                           COALESCE(SUM((p.product_price * o.quantity * 200) + (o.rating * 10000)), 0) as calculated_points,
                           t.teacher_id, te.name as teacher_name,
                           (SELECT COUNT(*) FROM team_members tm WHERE tm.team_id = t.id) as member_count
                    FROM teams t
                    LEFT JOIN teachers te ON t.teacher_id = te.id
                    LEFT JOIN orders o ON o.team_id = t.id
                    LEFT JOIN products p ON o.product_id = p.product_id
                    WHERE t.school_id = ?
                    GROUP BY t.id, t.team_name, t.teacher_id, te.name
                    ORDER BY t.team_name
                """, (self.school_id,))
                teams = cursor.fetchall()

                self.teams_table.setRowCount(0)
                for row_num, team in enumerate(teams):
                    self.teams_table.insertRow(row_num)
                    self.teams_table.setItem(row_num, 0, QTableWidgetItem(team[1]))  # team_name
                    self.teams_table.setItem(row_num, 1, QTableWidgetItem(team[4] or 'N/A'))  # teacher_name
                    self.teams_table.setItem(row_num, 2, QTableWidgetItem(str(team[2])))  # points
                    self.teams_table.setItem(row_num, 3, QTableWidgetItem(str(team[5])))  # member_count

                    # Actions
                    actions_layout = QHBoxLayout()
                    manage_members_btn = QPushButton("👥 Manage Members")
                    manage_members_btn.setProperty("class", "manage-btn")
                    edit_btn = QPushButton("Edit")
                    edit_btn.setProperty("class", "green-btn")
                    delete_btn = QPushButton("Delete")
                    delete_btn.setProperty("class", "delete-btn")

                    manage_members_btn.clicked.connect(partial(self.handle_manage_members, team[0]))
                    edit_btn.clicked.connect(partial(self.handle_edit_team, {
                        'id': team[0], 'team_name': team[1], 'teacher_id': team[3], 'points': team[2]
                    }))
                    delete_btn.clicked.connect(partial(self.handle_delete_team, team[0], team[1]))

                    actions_layout.addWidget(manage_members_btn)
                    actions_layout.addWidget(edit_btn)
                    actions_layout.addWidget(delete_btn)
                    actions_layout.setContentsMargins(0, 0, 0, 0)
                    actions_layout.setSpacing(5)

                    actions_widget = QWidget()
                    actions_widget.setLayout(actions_layout)
                    self.teams_table.setCellWidget(row_num, 4, actions_widget)

                self.tabs.setTabText(1, f"Manage Teams ({len(teams)})")
                self.teams_table.resizeColumnsToContents()

        except sqlite3.Error as e:
            self.show_message(f"Error loading teams: {e}", "error")

    def show_message(self, message, msg_type="error"):
        self.message_label.setText(message)
        self.message_label.setProperty("type", msg_type)
        self.message_label.setStyleSheet(self.styleSheet())
        self.message_label.show()

    def clear_message(self):
        self.message_label.hide()

    def handle_add_team(self):
        self.clear_message()
        team_name = self.team_name_input.text().strip()
        teacher_id = self.teacher_combo.currentData()

        if not team_name:
            self.show_message("Team name is required.", "error")
            return

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Check unique team name per school
                cursor.execute("SELECT id FROM teams WHERE team_name = ? AND school_id = ?", (team_name, self.school_id))
                if cursor.fetchone():
                    self.show_message("A team with this name already exists in the school.", "error")
                    return

                cursor.execute("INSERT INTO teams (team_name, school_id, teacher_id) VALUES (?, ?, ?)",
                               (team_name, self.school_id, teacher_id))
                conn.commit()

                self.show_message("Team added successfully!", "success")
                self.team_name_input.clear()
                self.teacher_combo.setCurrentIndex(0)
                self.load_teams()
                self.tabs.setCurrentIndex(1)

        except sqlite3.Error as e:
            self.show_message(f"Error adding team: {e}", "error")

    def handle_edit_team(self, team_data):
        self.clear_message()
        dialog = EditTeamDialog(team_data, self.teachers, self)
        if dialog.exec():
            updated = dialog.get_data()
            if not updated['team_name']:
                self.show_message("Team name cannot be empty.", "error")
                return

            try:
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("UPDATE teams SET team_name = ?, teacher_id = ? WHERE id = ?",
                                   (updated['team_name'], updated['teacher_id'], updated['id']))
                    conn.commit()

                    self.show_message("Team updated successfully!", "success")
                    self.load_teams()

            except sqlite3.Error as e:
                self.show_message(f"Error updating team: {e}", "error")

    def handle_delete_team(self, team_id, team_name):
        self.clear_message()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Are you sure you want to delete '{team_name}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM teams WHERE id = ?", (team_id,))

                    self.show_message("Team deleted successfully.", "success")
                    self.load_teams()

            except sqlite3.Error as e:
                self.show_message(f"Error deleting team: {e}", "error")

    def handle_manage_members(self, team_id):
        """Opens the Manage Members dialog for the team."""
        dialog = ManageMembersDialog(team_id, self)
        dialog.exec()
        self.load_teams()  # Refresh after changes

# ----------------------------------------------------------------------
#  View Reports Window
# ----------------------------------------------------------------------

class ViewReportsWindow(QMainWindow):
    def __init__(self, school_id, school_name, principal_name):
        super().__init__()

        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name

        self.setWindowTitle(f"View Reports - {school_name}")
        self.setMinimumSize(1000, 700)

        self.init_ui()
        self.load_reports()

    def init_ui(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #ddd; padding: 10px;")
        header_layout = QHBoxLayout(header_widget)
        header_text_layout = QVBoxLayout()

        self.school_label = QLabel(self.school_name)
        self.school_label.setObjectName("HeaderSchool")
        self.principal_label = QLabel(f"View Reports - {self.principal_name} (Principal)")
        self.principal_label.setObjectName("HeaderPrincipal")

        header_text_layout.addWidget(self.school_label)
        header_text_layout.addWidget(self.principal_label)

        nav_button_layout = QHBoxLayout()
        self.home_button = QPushButton("Home")
        self.logout_button = QPushButton("Logout")

        nav_button_layout.addStretch()
        nav_button_layout.addWidget(self.home_button)
        nav_button_layout.addWidget(self.logout_button)
        nav_button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        header_layout.addLayout(header_text_layout, 1)
        header_layout.addLayout(nav_button_layout)

        main_layout.addWidget(header_widget)

        # Message Label
        self.message_label = QLabel("")
        self.message_label.setObjectName("MessageLabel")
        self.message_label.hide()
        main_layout.addWidget(self.message_label)

        # Refresh Button
        refresh_layout = QHBoxLayout()
        refresh_layout.addStretch()
        self.refresh_btn = QPushButton("Refresh Reports")
        self.refresh_btn.clicked.connect(self.load_reports)
        refresh_layout.addWidget(self.refresh_btn)
        main_layout.addLayout(refresh_layout)

        # Tabs for different reports
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs, 1)

        # Tab 1: School Overview
        self.overview_tab = QWidget()
        self.overview_group = QGroupBox("School Overview Report")
        overview_layout = QVBoxLayout(self.overview_group)

        self.overview_table = QTableWidget()
        self.overview_table.setColumnCount(2)
        self.overview_table.setHorizontalHeaderLabels(["Metric", "Value"])
        self.overview_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.overview_table.setAlternatingRowColors(True)
        self.overview_table.horizontalHeader().setStretchLastSection(True)

        overview_layout.addWidget(self.overview_table)
        overview_tab_layout = QVBoxLayout(self.overview_tab)
        overview_tab_layout.addWidget(self.overview_group)

        # Tab 2: Teams Report
        self.teams_report_tab = QWidget()
        self.teams_report_group = QGroupBox("Teams Report")
        teams_report_layout = QVBoxLayout(self.teams_report_group)

        self.teams_report_table = QTableWidget()
        self.teams_report_table.setColumnCount(4)
        self.teams_report_table.setHorizontalHeaderLabels(["Team Name", "Assigned Teacher", "Points", "Members"])
        self.teams_report_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.teams_report_table.setAlternatingRowColors(True)
        self.teams_report_table.horizontalHeader().setStretchLastSection(True)

        teams_report_layout.addWidget(self.teams_report_table)
        teams_report_tab_layout = QVBoxLayout(self.teams_report_tab)
        teams_report_tab_layout.addWidget(self.teams_report_group)

        # Tab 3: Teachers Report
        self.teachers_report_tab = QWidget()
        self.teachers_report_group = QGroupBox("Teachers Report")
        teachers_report_layout = QVBoxLayout(self.teachers_report_group)

        self.teachers_report_table = QTableWidget()
        self.teachers_report_table.setColumnCount(3)
        self.teachers_report_table.setHorizontalHeaderLabels(["Name", "Email", "Subject"])
        self.teachers_report_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.teachers_report_table.setAlternatingRowColors(True)
        self.teachers_report_table.horizontalHeader().setStretchLastSection(True)

        teachers_report_layout.addWidget(self.teachers_report_table)
        teachers_report_tab_layout = QVBoxLayout(self.teachers_report_tab)
        teachers_report_tab_layout.addWidget(self.teachers_report_group)

        # Tab 4: Products Report
        self.products_report_tab = QWidget()
        self.products_report_group = QGroupBox("Products Report")
        products_report_layout = QVBoxLayout(self.products_report_group)

        self.products_report_table = QTableWidget()
        self.products_report_table.setColumnCount(5)
        self.products_report_table.setHorizontalHeaderLabels(["Product Name", "Status", "Uploader", "Team", "Upload Date"])
        self.products_report_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.products_report_table.setAlternatingRowColors(True)
        self.products_report_table.horizontalHeader().setStretchLastSection(True)

        products_report_layout.addWidget(self.products_report_table)
        products_report_tab_layout = QVBoxLayout(self.products_report_tab)
        products_report_tab_layout.addWidget(self.products_report_group)

        # Tab 5: Orders Report
        self.orders_report_tab = QWidget()
        self.orders_report_group = QGroupBox("Orders Report")
        orders_report_layout = QVBoxLayout(self.orders_report_group)

        self.orders_report_table = QTableWidget()
        self.orders_report_table.setColumnCount(6)
        self.orders_report_table.setHorizontalHeaderLabels(["Order ID", "Product", "Quantity", "Status", "Order Date", "Team"])
        self.orders_report_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.orders_report_table.setAlternatingRowColors(True)
        self.orders_report_table.horizontalHeader().setStretchLastSection(True)

        orders_report_layout.addWidget(self.orders_report_table)
        orders_report_tab_layout = QVBoxLayout(self.orders_report_tab)
        orders_report_tab_layout.addWidget(self.orders_report_group)

        # Tab 6: Students Report
        self.students_report_tab = QWidget()
        self.students_report_group = QGroupBox("Students Report")
        students_report_layout = QVBoxLayout(self.students_report_group)

        self.students_report_table = QTableWidget()
        self.students_report_table.setColumnCount(4)
        self.students_report_table.setHorizontalHeaderLabels(["Name", "Email", "Team", "Points"])
        self.students_report_table.setEditTriggers(QTableWidget.EditTrigger.AllEditTriggers)
        self.students_report_table.setAlternatingRowColors(True)
        self.students_report_table.horizontalHeader().setStretchLastSection(True)
        self.students_report_table.itemChanged.connect(self.update_student_points)

        students_report_layout.addWidget(self.students_report_table)
        students_report_tab_layout = QVBoxLayout(self.students_report_tab)
        students_report_tab_layout.addWidget(self.students_report_group)

        # Add Tabs
        self.tabs.addTab(self.overview_tab, "Overview")
        self.tabs.addTab(self.teams_report_tab, "Teams")
        self.tabs.addTab(self.teachers_report_tab, "Teachers")
        self.tabs.addTab(self.products_report_tab, "Products")
        self.tabs.addTab(self.orders_report_tab, "Orders")
        self.tabs.addTab(self.students_report_tab, "Students")

        self.setCentralWidget(main_widget)

    def load_reports(self):
        """Load all report data."""
        print(f"Loading reports for school_id: {self.school_id}")  # Debug print
        teachers_count = 0
        teams_count = 0
        total_points = 0
        total_students = 0
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Overview data
                cursor.execute("SELECT COUNT(*) FROM teachers WHERE school_id = ?", (self.school_id,))
                teachers_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM teams WHERE school_id = ?", (self.school_id,))
                teams_count = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT COALESCE(SUM((p.product_price * o.quantity * 200) + (o.rating * 10000)), 0)
                    FROM orders o
                    JOIN products p ON o.product_id = p.product_id
                    JOIN teams t ON o.team_id = t.id
                    WHERE t.school_id = ?
                """, (self.school_id,))
                total_points = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM users u JOIN team_members tm ON u.id = tm.user_id JOIN teams t ON tm.team_id = t.id WHERE t.school_id = ?", (self.school_id,))
                total_students = cursor.fetchone()[0]

        except sqlite3.Error as e:
            self.show_message(f"Error loading reports: {e}", "error")

        # Populate overview table
        self.overview_table.setRowCount(4)
        self.overview_table.setItem(0, 0, QTableWidgetItem("Total Teachers"))
        self.overview_table.setItem(0, 1, QTableWidgetItem(str(teachers_count)))
        self.overview_table.setItem(1, 0, QTableWidgetItem("Total Teams"))
        self.overview_table.setItem(1, 1, QTableWidgetItem(str(teams_count)))
        self.overview_table.setItem(2, 0, QTableWidgetItem("Total Team Points"))
        self.overview_table.setItem(2, 1, QTableWidgetItem(str(total_points)))
        self.overview_table.setItem(3, 0, QTableWidgetItem("Total Students"))
        self.overview_table.setItem(3, 1, QTableWidgetItem(str(total_students)))

        # Initialize empty lists for reports in case of error
        teams = []
        teachers = []
        products = []
        orders = []
        students = []

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                # Teams report
                cursor.execute("""
                    SELECT t.team_name, te.name as teacher_name,
                           COALESCE(SUM((p.product_price * o.quantity * 200) + (o.rating * 10000)), 0) as calculated_points,
                           (SELECT COUNT(*) FROM team_members tm WHERE tm.team_id = t.id) as member_count
                    FROM teams t
                    LEFT JOIN teachers te ON t.teacher_id = te.id
                    LEFT JOIN orders o ON o.team_id = t.id
                    LEFT JOIN products p ON o.product_id = p.product_id
                    WHERE t.school_id = ?
                    GROUP BY t.id, t.team_name, te.name
                    ORDER BY t.team_name
                """, (self.school_id,))
                teams = cursor.fetchall()

                # Teachers report
                cursor.execute("SELECT name, email, subject FROM teachers WHERE school_id = ? ORDER BY name", (self.school_id,))
                teachers = cursor.fetchall()

                # Products report
                cursor.execute("""
                    SELECT p.product_name, p.status, u.name as uploader_name, t.team_name, p.upload_date
                    FROM products p
                    JOIN users u ON p.uploader_id = u.id
                    JOIN teams t ON p.team_id = t.id
                    JOIN teachers te ON t.teacher_id = te.id
                    WHERE te.school_id = ?
                    ORDER BY p.upload_date DESC
                """, (self.school_id,))
                products = cursor.fetchall()

                # Orders report
                cursor.execute("""
                    SELECT o.order_id, p.product_name, o.quantity, o.status, o.order_date, t.team_name
                    FROM orders o
                    JOIN products p ON o.product_id = p.product_id
                    JOIN teams t ON o.team_id = t.id
                    JOIN teachers te ON t.teacher_id = te.id
                    WHERE te.school_id = ?
                    ORDER BY o.order_date DESC
                """, (self.school_id,))
                orders = cursor.fetchall()

                # Students report
                cursor.execute("""
                    SELECT u.name, u.email, t.team_name, u.points
                    FROM users u
                    JOIN team_members tm ON u.id = tm.user_id
                    JOIN teams t ON tm.team_id = t.id
                    WHERE t.school_id = ?
                    ORDER BY u.name
                """, (self.school_id,))
                students = cursor.fetchall()

        except sqlite3.Error as e:
            self.show_message(f"Error loading reports: {e}", "error")

        # Populate tables
        self.teams_report_table.setRowCount(len(teams))
        for row_num, team in enumerate(teams):
            self.teams_report_table.setItem(row_num, 0, QTableWidgetItem(team[0]))
            self.teams_report_table.setItem(row_num, 1, QTableWidgetItem(team[1] or 'N/A'))
            self.teams_report_table.setItem(row_num, 2, QTableWidgetItem(str(team[2])))
            self.teams_report_table.setItem(row_num, 3, QTableWidgetItem(str(team[3])))

        self.teachers_report_table.setRowCount(len(teachers))
        for row_num, teacher in enumerate(teachers):
            self.teachers_report_table.setItem(row_num, 0, QTableWidgetItem(teacher[0]))
            self.teachers_report_table.setItem(row_num, 1, QTableWidgetItem(teacher[1]))
            self.teachers_report_table.setItem(row_num, 2, QTableWidgetItem(teacher[2] or 'N/A'))

        self.products_report_table.setRowCount(len(products))
        for row_num, product in enumerate(products):
            self.products_report_table.setItem(row_num, 0, QTableWidgetItem(product[0]))
            self.products_report_table.setItem(row_num, 1, QTableWidgetItem(product[1]))
            self.products_report_table.setItem(row_num, 2, QTableWidgetItem(product[2]))
            self.products_report_table.setItem(row_num, 3, QTableWidgetItem(product[3]))
            self.products_report_table.setItem(row_num, 4, QTableWidgetItem(str(product[4])))

        self.orders_report_table.setRowCount(len(orders))
        for row_num, order in enumerate(orders):
            self.orders_report_table.setItem(row_num, 0, QTableWidgetItem(str(order[0])))
            self.orders_report_table.setItem(row_num, 1, QTableWidgetItem(order[1]))
            self.orders_report_table.setItem(row_num, 2, QTableWidgetItem(str(order[2])))
            self.orders_report_table.setItem(row_num, 3, QTableWidgetItem(order[3]))
            self.orders_report_table.setItem(row_num, 4, QTableWidgetItem(str(order[4])))
            self.orders_report_table.setItem(row_num, 5, QTableWidgetItem(order[5]))

        self.students_report_table.setRowCount(len(students))
        for row_num, student in enumerate(students):
            self.students_report_table.setItem(row_num, 0, QTableWidgetItem(student[0]))
            self.students_report_table.setItem(row_num, 1, QTableWidgetItem(student[1]))
            self.students_report_table.setItem(row_num, 2, QTableWidgetItem(student[2]))
            self.students_report_table.setItem(row_num, 3, QTableWidgetItem(str(student[3])))

        self.overview_table.resizeColumnsToContents()
        self.teams_report_table.resizeColumnsToContents()
        self.teachers_report_table.resizeColumnsToContents()
        self.products_report_table.resizeColumnsToContents()
        self.orders_report_table.resizeColumnsToContents()
        self.students_report_table.resizeColumnsToContents()

    def update_student_points(self, item):
        """Update student points in the database when edited in the table."""
        if item.column() != 3:  # Only handle Points column
            return

        row = item.row()
        email_item = self.students_report_table.item(row, 1)
        if not email_item:
            return

        email = email_item.text().strip()
        try:
            new_points = int(item.text().strip())
        except ValueError:
            self.show_message("Points must be a valid number.", "error")
            self.load_reports()  # Reload to revert invalid input
            return

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET points = ? WHERE email = ?", (new_points, email))

                # Update team points
                cursor.execute("""
                    SELECT tm.team_id FROM team_members tm
                    WHERE tm.user_id = (SELECT id FROM users WHERE email = ?)
                """, (email,))
                team_result = cursor.fetchone()
                if team_result:
                    team_id = team_result[0]
                    cursor.execute("""
                        SELECT COALESCE(SUM(u.points), 0)
                        FROM users u
                        JOIN team_members tm ON u.id = tm.user_id
                        WHERE tm.team_id = ?
                    """, (team_id,))
                    new_team_points = cursor.fetchone()[0]
                    cursor.execute("UPDATE teams SET points = ? WHERE id = ?", (new_team_points, team_id))

                conn.commit()
            self.show_message("Student points updated successfully!", "success")
        except sqlite3.Error as e:
            self.show_message(f"Error updating points: {e}", "error")
            self.load_reports()  # Reload to revert on error

    def show_message(self, message, msg_type="error"):
        self.message_label.setText(message)
        self.message_label.setProperty("type", msg_type)
        self.message_label.setStyleSheet(self.styleSheet())
        self.message_label.show()

# ----------------------------------------------------------------------
#  Update Profile Window
# ----------------------------------------------------------------------

class UpdateProfileWindow(QMainWindow):
    def __init__(self, school_id, school_name, principal_name):
        super().__init__()

        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name

        self.setWindowTitle(f"Update Profile - {school_name}")
        self.setMinimumSize(800, 600)

        self.init_ui()
        self.load_profile_data()

    def init_ui(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #ddd; padding: 10px;")
        header_layout = QHBoxLayout(header_widget)
        header_text_layout = QVBoxLayout()

        self.school_label = QLabel(self.school_name)
        self.school_label.setObjectName("HeaderSchool")
        self.principal_label = QLabel(f"Update Profile - {self.principal_name} (Principal)")
        self.principal_label.setObjectName("HeaderPrincipal")

        header_text_layout.addWidget(self.school_label)
        header_text_layout.addWidget(self.principal_label)

        nav_button_layout = QHBoxLayout()
        self.home_button = QPushButton("Home")
        self.logout_button = QPushButton("Logout")

        nav_button_layout.addStretch()
        nav_button_layout.addWidget(self.home_button)
        nav_button_layout.addWidget(self.logout_button)
        nav_button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        header_layout.addLayout(header_text_layout, 1)
        header_layout.addLayout(nav_button_layout)

        main_layout.addWidget(header_widget)

        # Message Label
        self.message_label = QLabel("")
        self.message_label.setObjectName("MessageLabel")
        self.message_label.hide()
        main_layout.addWidget(self.message_label)

        # Form
        form_widget = QWidget()
        form_layout = QFormLayout(form_widget)
        form_layout.setSpacing(15)

        # School fields
        self.district_edit = QLineEdit()
        self.school_type_combo = QComboBox()
        self.school_type_combo.addItems(["Public", "Private", "Government"])
        self.address_edit = QLineEdit()

        # Principal fields
        self.principal_name_edit = QLineEdit()
        self.principal_mobile_edit = QLineEdit()
        self.principal_email_edit = QLineEdit()
        self.principal_password_edit = QLineEdit()
        self.principal_password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form_layout.addRow(QLabel("District:"), self.district_edit)
        form_layout.addRow(QLabel("School Type:"), self.school_type_combo)
        form_layout.addRow(QLabel("Address:"), self.address_edit)
        form_layout.addRow(QLabel("Principal Name:"), self.principal_name_edit)
        form_layout.addRow(QLabel("Principal Mobile:"), self.principal_mobile_edit)
        form_layout.addRow(QLabel("Principal Email:"), self.principal_email_edit)
        form_layout.addRow(QLabel("Principal Password:"), self.principal_password_edit)

        # Buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save Changes")
        self.save_button.clicked.connect(self.save_changes)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.close)

        button_layout.addStretch()
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.cancel_button)

        form_layout.addRow("", button_layout)

        main_layout.addWidget(form_widget, 1)

        self.setCentralWidget(main_widget)

    def load_profile_data(self):
        """Load current profile data."""
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM schools WHERE id = ?", (self.school_id,))
                school_data = cursor.fetchone()

                if school_data:
                    self.district_edit.setText(school_data[6] or "")  # district
                    self.school_type_combo.setCurrentText(school_data[7] or "")  # school_type
                    self.address_edit.setText(school_data[8] or "")  # address
                    self.principal_name_edit.setText(school_data[11] or "")  # principal_name
                    self.principal_mobile_edit.setText(school_data[9] or "")  # mobile
                    self.principal_email_edit.setText(school_data[2] or "")  # email
                    self.principal_password_edit.setText(school_data[3] or "")  # password

        except sqlite3.Error as e:
            self.show_message(f"Error loading profile data: {e}", "error")

    def save_changes(self):
        """Save the updated profile data."""
        district = self.district_edit.text().strip()
        school_type = self.school_type_combo.currentText()
        address = self.address_edit.text().strip()
        principal_name = self.principal_name_edit.text().strip()
        principal_mobile = self.principal_mobile_edit.text().strip()
        principal_email = self.principal_email_edit.text().strip()
        principal_password = self.principal_password_edit.text().strip()

        if not all([district, address, principal_name, principal_mobile, principal_email, principal_password]):
            self.show_message("All fields are required.", "error")
            return

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE schools
                    SET district = ?, school_type = ?, address = ?, mobile = ?, email = ?, password = ?, principal_name = ?
                    WHERE id = ?
                """, (district, school_type, address, principal_mobile, principal_email, hash_password(principal_password), principal_name, self.school_id))
                conn.commit()

                self.show_message("Profile updated successfully!", "success")
                self.close()

        except sqlite3.Error as e:
            self.show_message(f"Error updating profile: {e}", "error")

# ----------------------------------------------------------------------
#  Manage Teachers Window
# ----------------------------------------------------------------------

class EditTeacherDialog(QDialog):
    """A modal dialog for editing an existing teacher."""
    def __init__(self, teacher_data, parent=None):
        super().__init__(parent)
        self.teacher_data = teacher_data
        self.setWindowTitle("Edit Teacher")
        self.setMinimumSize(400, 300)

        form_layout = QFormLayout()

        self.name_edit = QLineEdit(teacher_data.get('name', ''))
        self.email_edit = QLineEdit(teacher_data.get('email', ''))
        self.subject_edit = QLineEdit(teacher_data.get('subject', ''))

        form_layout.addRow("Name:", self.name_edit)
        form_layout.addRow("Email:", self.email_edit)
        form_layout.addRow("Subject:", self.subject_edit)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        main_layout = QVBoxLayout(self)
        main_layout.addLayout(form_layout)
        main_layout.addWidget(self.button_box)

    def get_data(self):
        return {
            'id': self.teacher_data.get('id'),
            'name': self.name_edit.text().strip(),
            'email': self.email_edit.text().strip(),
            'subject': self.subject_edit.text().strip(),
        }

class ManageTeachersWindow(QMainWindow):
    def __init__(self, school_id, school_name, principal_name):
        super().__init__()

        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name

        self.setWindowTitle(f"Manage Teachers - {school_name}")
        self.setMinimumSize(900, 700)

        self.init_ui()
        self.load_teachers()

    def init_ui(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #ddd; padding: 10px;")
        header_layout = QHBoxLayout(header_widget)
        header_text_layout = QVBoxLayout()

        self.school_label = QLabel(self.school_name)
        self.school_label.setObjectName("HeaderSchool")
        self.principal_label = QLabel(f"Manage Teachers - {self.principal_name} (Principal)")
        self.principal_label.setObjectName("HeaderPrincipal")

        header_text_layout.addWidget(self.school_label)
        header_text_layout.addWidget(self.principal_label)

        nav_button_layout = QHBoxLayout()
        self.home_button = QPushButton("Home")
        self.logout_button = QPushButton("Logout")

        nav_button_layout.addStretch()
        nav_button_layout.addWidget(self.home_button)
        nav_button_layout.addWidget(self.logout_button)
        nav_button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        header_layout.addLayout(header_text_layout, 1)
        header_layout.addLayout(nav_button_layout)

        main_layout.addWidget(header_widget)

        # Message Label
        self.message_label = QLabel("")
        self.message_label.setObjectName("MessageLabel")
        self.message_label.hide()
        main_layout.addWidget(self.message_label)

        # Tabs
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs, 1)

        # Tab 1: Add Teacher
        self.add_teacher_tab = QWidget()
        self.add_teacher_group = QGroupBox()
        add_form_layout = QFormLayout()
        add_form_layout.setSpacing(15)

        self.teacher_name_input = QLineEdit()
        self.teacher_name_input.setPlaceholderText("Enter teacher name")
        self.teacher_email_input = QLineEdit()
        self.teacher_email_input.setPlaceholderText("Enter teacher email")
        self.teacher_password_input = QLineEdit()
        self.teacher_password_input.setPlaceholderText("Enter password")
        self.teacher_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.teacher_subject_input = QLineEdit()
        self.teacher_subject_input.setPlaceholderText("Enter subject (optional)")

        add_form_layout.addRow(QLabel("Name: *"), self.teacher_name_input)
        add_form_layout.addRow(QLabel("Email: *"), self.teacher_email_input)
        add_form_layout.addRow(QLabel("Password: *"), self.teacher_password_input)
        add_form_layout.addRow(QLabel("Subject:"), self.teacher_subject_input)

        self.add_teacher_button = QPushButton("Add Teacher")
        self.add_teacher_button.clicked.connect(self.handle_add_teacher)
        add_form_layout.addRow("", self.add_teacher_button)

        add_tab_layout = QVBoxLayout(self.add_teacher_tab)
        self.add_teacher_group.setLayout(add_form_layout)
        add_tab_layout.addWidget(self.add_teacher_group)
        add_tab_layout.addStretch()

        # Tab 2: Manage Teachers
        self.teachers_tab = QWidget()
        self.teachers_group = QGroupBox()
        teachers_layout = QVBoxLayout(self.teachers_group)

        self.teachers_table = QTableWidget()
        self.teachers_table.setColumnCount(4)
        self.teachers_table.setHorizontalHeaderLabels(["Name", "Email", "Subject", "Actions"])
        self.teachers_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.teachers_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.teachers_table.setSortingEnabled(True)
        self.teachers_table.horizontalHeader().setStretchLastSection(True)
        self.teachers_table.setAlternatingRowColors(True)

        teachers_layout.addWidget(self.teachers_table)
        teachers_tab_layout = QVBoxLayout(self.teachers_tab)
        teachers_tab_layout.addWidget(self.teachers_group)

        # Add Tabs
        self.tabs.addTab(self.add_teacher_tab, "Add New Teacher")
        self.tabs.addTab(self.teachers_tab, "Manage Teachers (0)")

        self.setCentralWidget(main_widget)

    def load_teachers(self):
        """Load teachers into the table."""
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, email, subject FROM teachers WHERE school_id = ? ORDER BY name", (self.school_id,))
                teachers = cursor.fetchall()

                self.teachers_table.setRowCount(0)
                for row_num, teacher in enumerate(teachers):
                    self.teachers_table.insertRow(row_num)
                    self.teachers_table.setItem(row_num, 0, QTableWidgetItem(teacher[1]))  # name
                    self.teachers_table.setItem(row_num, 1, QTableWidgetItem(teacher[2]))  # email
                    self.teachers_table.setItem(row_num, 2, QTableWidgetItem(teacher[3] or 'N/A'))  # subject

                    # Actions
                    actions_layout = QHBoxLayout()
                    edit_btn = QPushButton("Edit")
                    edit_btn.setProperty("class", "green-btn")
                    delete_btn = QPushButton("Delete")
                    delete_btn.setProperty("class", "delete-btn")

                    edit_btn.clicked.connect(partial(self.handle_edit_teacher, {
                        'id': teacher[0], 'name': teacher[1], 'email': teacher[2], 'subject': teacher[3]
                    }))
                    delete_btn.clicked.connect(partial(self.handle_delete_teacher, teacher[0], teacher[1]))

                    actions_layout.addWidget(edit_btn)
                    actions_layout.addWidget(delete_btn)
                    actions_layout.setContentsMargins(0, 0, 0, 0)
                    actions_layout.setSpacing(5)

                    actions_widget = QWidget()
                    actions_widget.setLayout(actions_layout)
                    self.teachers_table.setCellWidget(row_num, 3, actions_widget)

                self.tabs.setTabText(1, f"Manage Teachers ({len(teachers)})")
                self.teachers_table.resizeColumnsToContents()

        except sqlite3.Error as e:
            self.show_message(f"Error loading teachers: {e}", "error")

    def show_message(self, message, msg_type="error"):
        self.message_label.setText(message)
        self.message_label.setProperty("type", msg_type)
        self.message_label.setStyleSheet(self.styleSheet())
        self.message_label.show()

    def clear_message(self):
        self.message_label.hide()

    def handle_add_teacher(self):
        self.clear_message()
        name = self.teacher_name_input.text().strip()
        email = self.teacher_email_input.text().strip()
        password = self.teacher_password_input.text().strip()
        subject = self.teacher_subject_input.text().strip()

        if not name or not email or not password:
            self.show_message("Name, email, and password are required.", "error")
            return

        retries = 3
        for attempt in range(retries):
            conn = get_db_connection()
            if not conn:
                continue
            try:
                cursor = conn.cursor()

                # Check unique email
                cursor.execute("SELECT id FROM teachers WHERE email = ?", (email,))
                if cursor.fetchone():
                    conn.close()
                    self.show_message("A teacher with this email already exists.", "error")
                    return

                cursor.execute("INSERT INTO teachers (name, email, password, subject, school_id) VALUES (?, ?, ?, ?, ?)",
                               (name, email, hash_password(password), subject or None, self.school_id))
                conn.commit()
                conn.close()

                self.show_message("Teacher added successfully!", "success")
                self.teacher_name_input.clear()
                self.teacher_email_input.clear()
                self.teacher_password_input.clear()
                self.teacher_subject_input.clear()
                self.load_teachers()
                self.tabs.setCurrentIndex(1)
                return

            except sqlite3.OperationalError as e:
                conn.close()
                if "locked" in str(e).lower():
                    print(f"Database locked — retrying ({attempt+1}/{retries})...")
                    time.sleep(1)  # Wait 1 second and try again
                else:
                    self.show_message(f"Error adding teacher: {e}", "error")
                    return
            except sqlite3.IntegrityError:
                conn.close()
                self.show_message("A teacher with this email already exists.", "error")
                return
            except sqlite3.Error as e:
                conn.close()
                self.show_message(f"Error adding teacher: {e}", "error")
                return
        self.show_message("Failed to add teacher after retries.", "error")

    def handle_edit_teacher(self, teacher_data):
        self.clear_message()
        dialog = EditTeacherDialog(teacher_data, self)
        if dialog.exec():
            updated = dialog.get_data()
            if not updated['name'] or not updated['email']:
                self.show_message("Name and email are required.", "error")
                return

            try:
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("UPDATE teachers SET name = ?, email = ?, subject = ? WHERE id = ?",
                                   (updated['name'], updated['email'], updated['subject'] or None, updated['id']))
                    conn.commit()

                    self.show_message("Teacher updated successfully!", "success")
                    self.load_teachers()

            except sqlite3.Error as e:
                self.show_message(f"Error updating teacher: {e}", "error")

    def handle_delete_teacher(self, teacher_id, teacher_name):
        self.clear_message()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Are you sure you want to delete '{teacher_name}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                with get_db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM teachers WHERE id = ?", (teacher_id,))
                    conn.commit()

                    self.show_message("Teacher deleted successfully.", "success")
                    self.load_teachers()

            except sqlite3.Error as e:
                self.show_message(f"Error deleting teacher: {e}", "error")

# ----------------------------------------------------------------------
#  Run Application
# ----------------------------------------------------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # --- Simulate a logged-in Principal ---
    # In a real app, this data would come from your login window
    simulated_school_id = 1
    simulated_school_name = "Springfield Public School"
    simulated_principal_name = "Principal Skinner"

    window = PrincipalDashboard(
        school_id=simulated_school_id,
        school_name=simulated_school_name,
        principal_name=simulated_principal_name
    )
    window.show()

    sys.exit(app.exec())
