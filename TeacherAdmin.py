import sys
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QGroupBox, QDialog, QListWidget, QListWidgetItem
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, pyqtSignal
from db import (
    get_team_members, add_student_to_team, remove_student_from_team,
    get_products_for_school, get_school_id_from_teacher,
    get_teacher_teams, create_team, delete_team, get_user_by_email,
    update_product_status
)

# ----------------------------------------------------------------------
#  Custom Widget for the "Actions" column
# ----------------------------------------------------------------------

class ActionButtonsWidget(QWidget):
    """
    A widget containing the two action buttons for a table row.
    Emits a signal when a button is clicked.
    """
    # Signals emit the team_id
    manage_members_clicked = pyqtSignal(int)
    delete_clicked = pyqtSignal(int)

    def __init__(self, team_id):
        super().__init__()
        self.team_id = team_id

        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 0, 5, 0) # Tighter layout
        layout.setSpacing(6)

        self.manage_members_btn = QPushButton("👥 Manage Members")
        self.manage_members_btn.setObjectName("ManageMembersButton")
        self.manage_members_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setObjectName("DeleteButton")
        self.delete_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        layout.addWidget(self.manage_members_btn)
        layout.addWidget(self.delete_btn)

        # Connect internal clicks to emit external signals
        self.manage_members_btn.clicked.connect(lambda: self.manage_members_clicked.emit(self.team_id))
        self.delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self.team_id))

# ----------------------------------------------------------------------
#  Main Teacher Admin Panel Window
# ----------------------------------------------------------------------

class TeacherAdminPanel(QMainWindow):
    def __init__(self, teacher_id, teacher_name, school_name):
        super().__init__()

        # Store "session" data
        self.teacher_id = teacher_id
        self.teacher_name = teacher_name
        self.school_name = school_name

        self.setWindowTitle(f"{teacher_name} - Teacher Admin Panel")
        self.setGeometry(100, 100, 1150, 750)

        self.init_ui()
        self.apply_styles()

        # Load data on startup
        self.load_teams()

    def init_ui(self):
        root_widget = QWidget()
        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- 1. Header ---
        header_frame = self.create_header()
        root_layout.addWidget(header_frame)

        # --- 2. Main Content Container ---
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(30, 30, 30, 30)
        container_layout.setSpacing(25)

        # --- Message Label ---
        self.message_label = QLabel("This is a message")
        self.message_label.setObjectName("MessageLabel")
        self.message_label.hide()
        container_layout.addWidget(self.message_label)

        # --- Create Team Form ---
        create_team_group = QGroupBox("Create New Team")
        create_team_group.setObjectName("FormSection")
        form_layout = QHBoxLayout(create_team_group)

        self.team_name_input = QLineEdit()
        self.team_name_input.setPlaceholderText("Team Name")
        self.team_name_input.setFixedHeight(40)

        self.create_team_btn = QPushButton("Create Team")
        self.create_team_btn.setObjectName("CreateButton")
        self.create_team_btn.setFixedHeight(40)
        self.create_team_btn.clicked.connect(self.handle_create_team)

        form_layout.addWidget(self.team_name_input, 1) # Stretch
        form_layout.addWidget(self.create_team_btn)
        container_layout.addWidget(create_team_group)

        # --- Teams List ---
        teams_group = QGroupBox("My Teams")
        teams_group.setObjectName("TeamsSection")
        teams_layout = QVBoxLayout(teams_group)

        self.teams_table = QTableWidget()
        self.teams_table.setColumnCount(4)
        self.teams_table.setHorizontalHeaderLabels(["Team Name", "Created Date", "Points", "Actions"])
        self.teams_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.teams_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.teams_table.setColumnWidth(3, 250) # Fixed size for actions
        self.teams_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        teams_layout.addWidget(self.teams_table)
        container_layout.addWidget(teams_group, 1) # Stretch

        root_layout.addWidget(container, 1)
        self.setCentralWidget(root_widget)

    def create_header(self):
        header_frame = QFrame()
        header_frame.setObjectName("Header")

        header_layout = QHBoxLayout(header_frame)

        school_label = QLabel(self.school_name)
        school_label.setObjectName("HeaderTitle")
        welcome_label = QLabel(f"Welcome, {self.teacher_name} (Teacher)")
        welcome_label.setObjectName("HeaderSubtitle")

        title_layout = QVBoxLayout()
        title_layout.addWidget(school_label)
        title_layout.addWidget(welcome_label)

        self.approve_btn = QPushButton("Approve Products")
        self.approve_btn.setObjectName("NavButton")
        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("LogoutButton")

        header_layout.addLayout(title_layout, 1) # Title stretches
        header_layout.addWidget(self.approve_btn)
        header_layout.addWidget(self.logout_btn)

        # Connect approve button
        self.approve_btn.clicked.connect(self.open_approve_products)
        # Connect logout button
        self.logout_btn.clicked.connect(self.handle_logout)

        return header_frame

    def show_message(self, text, status="success"):
        """Shows the message bar with a status (success or error)."""
        self.message_label.setText(text)
        self.message_label.setProperty("status", status)
        self.message_label.setStyleSheet(self.styleSheet()) # Re-apply for prop
        self.message_label.show()

    # --- Data Handling ---

    def load_teams(self):
        """Fetches the list of teams from the local database."""
        self.teams_table.setRowCount(0) # Clear table
        self.teams_table.setDisabled(True)
        print("Loading teams...")

        try:
            teams = get_teacher_teams(self.teacher_id)
            self.populate_table(teams)
        except Exception as e:
            self.show_message(f"Failed to load teams: {str(e)}", "error")
        finally:
            self.teams_table.setDisabled(False)

    def populate_table(self, teams):
        """Fills the QTableWidget with team data."""
        if not teams:
            self.teams_table.setRowCount(1)
            item = QTableWidgetItem("No teams created yet.")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.teams_table.setItem(0, 0, item)
            self.teams_table.setSpan(0, 0, 1, 4)
            return

        self.teams_table.setRowCount(len(teams))

        for row, team in enumerate(teams):
            # Parse date
            try:
                date_obj = datetime.strptime(team['created_date'], '%Y-%m-%d %H:%M:%S')
                date_str = date_obj.strftime('%d %b %Y')
            except ValueError:
                date_str = team['created_date'] # Fallback

            # Create action buttons widget
            action_widget = ActionButtonsWidget(int(team['id']))

            # Connect signals
            action_widget.delete_clicked.connect(self.prompt_delete_team)
            action_widget.manage_members_clicked.connect(self.open_manage_members)

            # Populate cells
            self.teams_table.setItem(row, 0, QTableWidgetItem(team['team_name']))
            self.teams_table.setItem(row, 1, QTableWidgetItem(date_str))
            self.teams_table.setItem(row, 2, QTableWidgetItem(str(team['points'])))
            self.teams_table.setCellWidget(row, 3, action_widget)
            self.teams_table.setRowHeight(row, 50) # Taller rows

    # --- Action Handlers ---

    def handle_create_team(self):
        team_name = self.team_name_input.text().strip()
        if not team_name:
            self.show_message("Team name cannot be empty.", "error")
            return

        self.create_team_btn.setEnabled(False)
        self.create_team_btn.setText("Creating...")

        try:
            create_team(self.teacher_id, team_name)
            self.show_message("Team created successfully.", "success")
            self.team_name_input.clear()
            self.load_teams()  # Refresh the list
        except Exception as e:
            self.show_message(f"Failed to create team: {str(e)}", "error")
        finally:
            self.create_team_btn.setEnabled(True)
            self.create_team_btn.setText("Create Team")

    def prompt_delete_team(self, team_id):
        """Shows confirmation dialog before deleting."""
        reply = QMessageBox.question(self, "Delete Team",
                                     "Are you sure you want to delete this team? This action cannot be undone.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            self.delete_team(team_id)

    def delete_team(self, team_id):
        """Deletes the team from the local database."""
        print(f"Deleting team {team_id}...")

        try:
            delete_team(team_id)
            self.show_message("Team deleted successfully.", "success")
            self.load_teams()  # Refresh the list
        except Exception as e:
            self.show_message(f"Failed to delete team: {str(e)}", "error")

    # --- New Dialogs ---

    def open_manage_members(self, team_id):
        """Open the manage members dialog for the team."""
        dialog = ManageMembersDialog(team_id, self)
        dialog.exec()

    def open_approve_products(self):
        """Open the approve products window for the school."""
        school_id = get_school_id_from_teacher(self.teacher_id)
        if school_id:
            window = ApproveProductsWindow(school_id, self)
            window.show()
        else:
            self.show_message("Unable to retrieve school information.", "error")

    def handle_logout(self):
        """Handle logout by closing the window."""
        self.close()

    # --- Stylesheet ---

    def apply_styles(self):
        self.setStyleSheet("""
        /* Base */
        QMainWindow {
            background-color: #f5f5f5; /* Light gray background */
        }
        QWidget {
            font-family: "Segoe UI", Arial, sans-serif;
            color: #333;
            font-size: 15px;
        }

        /* Header */
        QFrame#Header {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #c60000, stop:1 #900000);
            color: white;
            padding: 20px 25px;
            border-bottom: 4px solid #900000;
        }
        QLabel#HeaderTitle {
            font-size: 28px;
            font-weight: 600;
            color: white;
        }
        QLabel#HeaderSubtitle {
            font-size: 18px;
            color: white;
            opacity: 0.9;
        }

        /* Header Buttons */
        QPushButton#NavButton, QPushButton#LogoutButton {
            background: rgba(255, 255, 255, 0.15);
            color: white;
            border: none;
            padding: 10px 18px;
            border-radius: 4px;
            font-size: 15px;
            margin-left: 10px;
        }
        QPushButton#NavButton:hover, QPushButton#LogoutButton:hover {
            background: rgba(255, 255, 255, 0.3);
        }
        QPushButton#LogoutButton {
            background: #c60000; /* More prominent */
        }
        QPushButton#LogoutButton:hover {
            background: #a00000;
        }

        /* Container & Sections */
        QGroupBox {
            background: white;
            border-radius: 8px;
            border: 1px solid #ddd;
            padding: 20px;
        }
        QGroupBox::title {
            color: #c60000;
            font-size: 22px;
            font-weight: 600;
            margin-bottom: 10px;
            padding-top: 10px;
        }

        /* Form */
        QLineEdit {
            padding: 1px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 15px;
            background: #fafafa;
        }
        QLineEdit:focus {
            border-color: #c60000;
        }

        /* Generic Button */
        QPushButton {
            background: #c60000;
            color: white;
            border: none;
            padding: 10px 18px;
            border-radius: 4px;
            font-size: 15px;
            font-weight: 500;
        }
        QPushButton:hover {
            background: #a00000;
        }

        /* Specific Action Buttons */
        QPushButton#ManageMembersButton {
            background: #28a745;
            padding: 8px 14px;
        }
        QPushButton#ManageMembersButton:hover {
            background: #218838;
        }
        QPushButton#DeleteButton {
            background: #dc3545;
            padding: 8px 14px;
        }
        QPushButton#DeleteButton:hover {
            background: #c82333;
        }

        /* Messages */
        QLabel#MessageLabel {
            padding: 12px;
            border-radius: 4px;
            font-size: 14px;
        }
        QLabel#MessageLabel[status="success"] {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        QLabel#MessageLabel[status="error"] {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }

        /* Table */
        QTableWidget {
            border: none;
            gridline-color: #ddd;
        }
        QHeaderView::section {
            background: #f8f9fa;
            color: #333;
            padding: 12px;
            font-size: 14px;
            font-weight: 600;
            border: none;
            border-bottom: 1px solid #ddd;
        }
        QTableWidget::item {
            padding: 12px;
            vertical-align: middle;
            background: white;
        }
        QTableWidget::item:selected {
            background-color: #f0f0f0;
            color: #333;
        }
        """)

# ----------------------------------------------------------------------
#  Manage Members Dialog
# ----------------------------------------------------------------------

class ManageMembersDialog(QDialog):
    def __init__(self, team_id, parent=None):
        super().__init__(parent)
        self.team_id = team_id
        self.setWindowTitle("Manage Team Members")
        self.setGeometry(200, 200, 600, 500)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Current Members
        members_group = QGroupBox("Current Members")
        members_layout = QVBoxLayout(members_group)
        self.members_list = QListWidget()
        members_layout.addWidget(self.members_list)

        # Add Member by Email
        add_group = QGroupBox("Add Member by Email")
        add_layout = QHBoxLayout(add_group)
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Enter student email")
        self.add_email_btn = QPushButton("Add by Email")
        self.add_email_btn.clicked.connect(self.add_member_by_email)
        add_layout.addWidget(self.email_input)
        add_layout.addWidget(self.add_email_btn)

        # Buttons
        btn_layout = QHBoxLayout()
        self.remove_btn = QPushButton("Remove Selected Member")
        self.remove_btn.clicked.connect(self.remove_member)
        btn_layout.addWidget(self.remove_btn)

        layout.addWidget(members_group)
        layout.addWidget(add_group)
        layout.addLayout(btn_layout)

    def load_data(self):
        # Load current members
        members = get_team_members(self.team_id)
        self.members_list.clear()
        for member in members:
            item = QListWidgetItem(f"{member['name']} ({member['email']})")
            item.setData(Qt.ItemDataRole.UserRole, member['id'])
            self.members_list.addItem(item)



    def add_member_by_email(self):
        email = self.email_input.text().strip()
        if not email:
            QMessageBox.warning(self, "Input Error", "Please enter an email address.")
            return

        try:
            # Check if user exists
            user = get_user_by_email(email)
            if not user:
                QMessageBox.warning(self, "User Not Found", "No user found with this email address.")
                return

            user_id = user['id']

            # Check if already in team
            members = get_team_members(self.team_id)
            if any(member['id'] == user_id for member in members):
                QMessageBox.warning(self, "Already in Team", "This student is already a member of the team.")
                return

            # Check team size limit
            if len(members) >= 10:
                QMessageBox.warning(self, "Team Full", "Teams can have a maximum of 10 members.")
                return

            # Add to team
            add_student_to_team(self.team_id, user_id)
            self.email_input.clear()
            self.load_data()
            QMessageBox.information(self, "Success", f"Added {user['name']} to the team.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to add member by email: {str(e)}")

    def remove_member(self):
        selected = self.members_list.currentItem()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Please select a member to remove.")
            return

        try:
            user_id = selected.data(Qt.ItemDataRole.UserRole)
            remove_student_from_team(self.team_id, user_id)
            self.load_data()
            QMessageBox.information(self, "Success", "Member removed from the team.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to remove member: {str(e)}")

# ----------------------------------------------------------------------
#  Approve Products Window
# ----------------------------------------------------------------------

class ApproveProductsWindow(QMainWindow):
    def __init__(self, school_id, parent=None):
        super().__init__(parent)
        self.school_id = school_id
        self.setWindowTitle("Approve Products")
        self.setGeometry(200, 200, 900, 600)
        self.init_ui()
        self.load_products()

    def init_ui(self):
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)

        self.products_table = QTableWidget()
        self.products_table.setColumnCount(6)
        self.products_table.setHorizontalHeaderLabels(["Name", "Description", "Price", "Upload Date", "Team", "Actions"])
        self.products_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.products_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        layout.addWidget(self.products_table)
        self.setCentralWidget(central_widget)

    def load_products(self):
        products = get_products_for_school(self.school_id)
        self.products_table.setRowCount(len(products))
        for row, product in enumerate(products):
            self.products_table.setItem(row, 0, QTableWidgetItem(product['product_name']))
            self.products_table.setItem(row, 1, QTableWidgetItem(product['product_description'] or ""))
            self.products_table.setItem(row, 2, QTableWidgetItem(f"₹{product['product_price']}"))
            self.products_table.setItem(row, 3, QTableWidgetItem(product['upload_date']))
            self.products_table.setItem(row, 4, QTableWidgetItem(product['team_name']))

            # Action buttons
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)

            approve_btn = QPushButton("Approve")
            approve_btn.clicked.connect(lambda _, pid=product['product_id']: self.approve_product(pid))
            reject_btn = QPushButton("Reject")
            reject_btn.clicked.connect(lambda _, pid=product['product_id']: self.reject_product(pid))

            action_layout.addWidget(approve_btn)
            action_layout.addWidget(reject_btn)
            action_layout.addStretch()

            self.products_table.setCellWidget(row, 5, action_widget)

    def approve_product(self, product_id):
        try:
            update_product_status(product_id, 'active')
            self.load_products()
            QMessageBox.information(self, "Success", "Product approved.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to approve product: {str(e)}")

    def reject_product(self, product_id):
        try:
            update_product_status(product_id, 'rejected')
            self.load_products()
            QMessageBox.information(self, "Success", "Product rejected.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to reject product: {str(e)}")

# ----------------------------------------------------------------------
#  Run Application
# ----------------------------------------------------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # --- Simulate a logged-in teacher ---
    # In a real app, this data would come from your login window
    simulated_teacher_id = 1
    simulated_teacher_name = "Dr. Anita Sharma"
    simulated_school_name = "Springfield Public School"

    window = TeacherAdminPanel(
        teacher_id=simulated_teacher_id,
        teacher_name=simulated_teacher_name,
        school_name=simulated_school_name
    )
    window.show()

    sys.exit(app.exec())
