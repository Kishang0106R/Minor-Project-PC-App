import sys
import sqlite3
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QGroupBox, QFormLayout, QLineEdit,
    QMessageBox
)
from PyQt6.QtCore import Qt


class SettingsWindow(QMainWindow):
    def __init__(self, school_id, school_name, principal_name):
        super().__init__()

        self.school_id = school_id
        self.school_name = school_name
        self.principal_name = principal_name
        self.DB_FILE = 'minor.db'

        self.setWindowTitle(f"Settings - {school_name}")
        self.setMinimumSize(600, 400)

        self.init_ui()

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
        self.principal_label = QLabel(f"Settings - {self.principal_name} (Principal)")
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

        self.current_password_edit = QLineEdit()
        self.current_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_password_edit = QLineEdit()
        self.new_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_edit = QLineEdit()
        self.confirm_password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form_layout.addRow(QLabel("Current Password:"), self.current_password_edit)
        form_layout.addRow(QLabel("New Password:"), self.new_password_edit)
        form_layout.addRow(QLabel("Confirm New Password:"), self.confirm_password_edit)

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

    def save_changes(self):
        """Save the new password."""
        current_password = self.current_password_edit.text().strip()
        new_password = self.new_password_edit.text().strip()
        confirm_password = self.confirm_password_edit.text().strip()

        if not all([current_password, new_password, confirm_password]):
            self.show_message("All fields are required.", "error")
            return

        if new_password != confirm_password:
            self.show_message("New password and confirmation do not match.", "error")
            return

        try:
            conn = sqlite3.connect(self.DB_FILE)
            cursor = conn.cursor()
            cursor.execute("SELECT password FROM schools WHERE id = ?", (self.school_id,))
            stored_password = cursor.fetchone()
            if not stored_password:
                self.show_message("School data not found.", "error")
                conn.close()
                return
            from db import verify_password, hash_password
            if not verify_password(current_password, stored_password[0]):
                self.show_message("Current password is incorrect.", "error")
                conn.close()
                return

            cursor.execute("UPDATE schools SET password = ? WHERE id = ?",
                           (hash_password(new_password), self.school_id))
            conn.commit()
            conn.close()

            self.show_message("Password updated successfully!", "success")
            self.current_password_edit.clear()
            self.new_password_edit.clear()
            self.confirm_password_edit.clear()

        except sqlite3.Error as e:
            self.show_message(f"Error updating password: {e}", "error")

    def show_message(self, message, msg_type="error"):
        self.message_label.setText(message)
        self.message_label.setProperty("type", msg_type)
        self.message_label.setStyleSheet(self.styleSheet())
        self.message_label.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Simulate
    window = SettingsWindow(1, "Springfield Public School", "Principal Skinner")
    window.show()

    sys.exit(app.exec())
