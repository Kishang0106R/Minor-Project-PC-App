import sys
import random
import os
import smtplib
from email.message import EmailMessage
import sqlite3

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Environment variables must be set manually.")

# Twilio import is handled below in a try/except so the app can run
# even if the `twilio` package is not installed in dev environments.


try:
    from twilio.rest import Client as TwilioClient
    TWILIO_AVAILABLE = True
except Exception:
    TWILIO_AVAILABLE = False

from shop import ShopWindow
from db import (
    create_user_table,
    register_user,
    verify_user,
    hash_password,
    get_db_connection,
    rehash_password
)

# --- Try to import the Leaderboard App ---
try:
    from app import LeaderboardApp
    LEADERBOARD_AVAILABLE = True
except ImportError:
    print("Leaderboard app (app.py) not found. Link will be disabled.")
    LEADERBOARD_AVAILABLE = False

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QLineEdit, QPushButton, QStackedWidget,
    QMessageBox
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, pyqtSignal

DB_NAME = "minor.db"


# ----------------------------------------------------
# CLICKABLE LABEL
# ----------------------------------------------------
class ClickableLabel(QLabel):
    clicked = pyqtSignal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, ev):
        self.clicked.emit()


# ----------------------------------------------------
# MAIN LOGIN WINDOW
# ----------------------------------------------------
class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Create Account / Login")

        # Temporary signup memory
        self.temp_name = None
        self.temp_email = None
        self.temp_password = None
        self.temp_phone = None
        self.temp_phone_10digit = None
        self.temp_email_otp = None
        self.temp_phone_otp = None

        self.shop_window = None
        self.leaderboard_window = None

        self.init_ui()
        self.apply_styles()

    # ----------------------------------------------------
    # PHONE NORMALIZATION
    # ----------------------------------------------------
    def normalize_phone_number(self, phone: str) -> str:
        """
        Normalize a phone number to E.164 for Twilio.
        - If number already starts with '+', return as-is (after removing spaces).
        - If number is digits only and length == 10, prepend default country code (env TWILIO_DEFAULT_COUNTRY or '91').
        - If number is digits only and length > 10, prepend '+' and return.
        """
        if not phone:
            return phone
        p = phone.strip().replace(' ', '').replace('-', '')
        # Already E.164
        if p.startswith('+'):
            return p
        # If starts with 00 international prefix, convert to +
        if p.startswith('00'):
            return '+' + p[2:]
        # Only digits
        if p.isdigit():
            # 10-digit local numbers -> assume default country (default INDIA=91)
            if len(p) == 10:
                cc = os.environ.get('TWILIO_DEFAULT_COUNTRY', '91')
                return f'+{cc}{p}'
            # If looks like a country+number already (e.g. 9198...), just add +
            if 11 <= len(p) <= 15:
                return '+' + p
        # Fallback: return original cleaned string
        return p

    def get_10_digit_phone(self, phone: str) -> str:
        """
        Extract last 10 digits from phone number for database storage.
        """
        digits = phone.lstrip('+').replace(' ', '').replace('-', '')
        if digits.isdigit():
            # Return last 10 digits
            return digits[-10:]
        return digits

    # ----------------------------------------------------
    # UI
    # ----------------------------------------------------
    def init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Login container
        self.login_container = QWidget()
        self.login_container.setObjectName("LoginContainer")
        self.login_container.setFixedWidth(380)

        container_layout = QVBoxLayout(self.login_container)
        container_layout.setContentsMargins(30, 40, 30, 40)
        container_layout.setSpacing(15)

        self.form_title = QLabel("Create New Account")
        self.form_title.setObjectName("FormTitle")
        self.form_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(self.form_title)

        # error label
        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorMessage")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(self.error_label)
        self.error_label.setVisible(False)

        # Stacked pages indexes
        self.INDEX_SIGNUP = 0
        self.INDEX_LOGIN = 1
        self.INDEX_EMAIL_OTP = 2
        self.INDEX_PHONE_ENTRY = 3
        self.INDEX_PHONE_OTP = 4

        self.stacked_widget = QStackedWidget()
        self.signup_widget = self.create_signup_widget()
        self.login_widget = self.create_login_widget()
        self.email_otp_widget = self.create_otp_widget()
        self.phone_entry_widget = self.create_phone_widget()  # Added this line to define phone_entry_widget
        self.phone_otp_widget = self.create_phone_otp_widget()

        self.stacked_widget.addWidget(self.signup_widget)        # 0
        self.stacked_widget.addWidget(self.login_widget)         # 1
        self.stacked_widget.addWidget(self.email_otp_widget)     # 2
        self.stacked_widget.addWidget(self.phone_entry_widget)   # 3
        self.stacked_widget.addWidget(self.phone_otp_widget)     # 4

        container_layout.addWidget(self.stacked_widget)

        # leaderboard link
        self.leaderboard_link = ClickableLabel("🏆 View Leaderboard")
        self.leaderboard_link.setObjectName("ToggleLink")
        self.leaderboard_link.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if LEADERBOARD_AVAILABLE:
            self.leaderboard_link.clicked.connect(self.open_leaderboard)
        else:
            self.leaderboard_link.setText("🏆 Leaderboard (disabled)")
            self.leaderboard_link.setEnabled(False)

        container_layout.addWidget(self.leaderboard_link)

        # toggle link
        self.toggle_label = ClickableLabel("Already have an account? Login")
        self.toggle_label.setObjectName("ToggleLink")
        self.toggle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toggle_label.clicked.connect(self.toggle_forms)
        container_layout.addWidget(self.toggle_label)

        main_layout.addWidget(self.login_container)

    # ----------------------------------------------------
    # Signup UI
    # ----------------------------------------------------
    def create_signup_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)

        layout.addWidget(QLabel("Name"))
        self.signup_name = QLineEdit(placeholderText="Enter your name")
        layout.addWidget(self.signup_name)

        layout.addWidget(QLabel("Email"))
        self.signup_email = QLineEdit(placeholderText="Enter your email")
        layout.addWidget(self.signup_email)

        layout.addWidget(QLabel("Phone"))
        self.signup_phone = QLineEdit(placeholderText="Enter phone number")
        layout.addWidget(self.signup_phone)

        layout.addWidget(QLabel("Password"))
        self.signup_password = QLineEdit(placeholderText="Enter password")
        self.signup_password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.signup_password)

        layout.addWidget(QLabel("Re-enter Password"))
        self.signup_confirm_password = QLineEdit(placeholderText="Re-enter password")
        self.signup_confirm_password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.signup_confirm_password)

        btn = QPushButton("Sign Up")
        btn.setObjectName("ActionButton")
        btn.clicked.connect(self.handle_signup)
        layout.addWidget(btn)

        return widget

    # ----------------------------------------------------
    # Login UI
    # ----------------------------------------------------
    def create_login_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)

        layout.addWidget(QLabel("Email"))
        self.login_email = QLineEdit(placeholderText="Enter your email")
        layout.addWidget(self.login_email)

        layout.addWidget(QLabel("Password"))
        self.login_password = QLineEdit(placeholderText="Enter password")
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.login_password)

        btn = QPushButton("Login")
        btn.setObjectName("ActionButton")
        btn.clicked.connect(self.handle_login)
        layout.addWidget(btn)

        return widget

    # ----------------------------------------------------
    # EMAIL OTP UI
    # ----------------------------------------------------
    def create_otp_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.otp_info_label = QLabel("An OTP has been sent to your email.")
        self.otp_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.otp_info_label.setWordWrap(True)
        layout.addWidget(self.otp_info_label)

        self.otp_input = QLineEdit(placeholderText="Enter 6-digit OTP")
        self.otp_input.setFont(QFont("Poppins", 14))
        self.otp_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.otp_input)

        # DEV: visible OTP label for local testing (hidden in production)

        verify_btn = QPushButton("Verify & Continue")
        verify_btn.setObjectName("ActionButton")
        verify_btn.clicked.connect(self.handle_otp_verification)
        layout.addWidget(verify_btn)

        resend = ClickableLabel("Resend OTP")
        resend.setObjectName("ToggleLink")
        resend.clicked.connect(self.resend_otp)
        layout.addWidget(resend)

        return widget

    # ----------------------------------------------------
    # PHONE ENTRY WIDGET
    # ----------------------------------------------------
    def create_phone_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)

        layout.addWidget(QLabel("Phone"))
        self.phone_input = QLineEdit(placeholderText="Enter phone number")
        layout.addWidget(self.phone_input)

        send_btn = QPushButton("Send SMS OTP")
        send_btn.setObjectName("ActionButton")
        send_btn.clicked.connect(self.handle_send_phone_otp)
        layout.addWidget(send_btn)

        return widget

    # ----------------------------------------------------
    # PHONE OTP WIDGET
    # ----------------------------------------------------
    def create_phone_otp_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.phone_otp_info_label = QLabel("An OTP has been sent to your phone.")
        self.phone_otp_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.phone_otp_info_label.setWordWrap(True)
        layout.addWidget(self.phone_otp_info_label)

        # Visible fallback label for SMS (for local/testing when Twilio not configured)
        self.phone_sms_fallback = QLabel("")
        self.phone_sms_fallback.setObjectName("SMSFallback")
        self.phone_sms_fallback.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.phone_sms_fallback.setWordWrap(True)
        self.phone_sms_fallback.setVisible(False)
        layout.addWidget(self.phone_sms_fallback)

        self.phone_otp_input = QLineEdit(placeholderText="Enter 6-digit OTP")
        self.phone_otp_input.setFont(QFont("Poppins", 14))
        self.phone_otp_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.phone_otp_input)

        verify_btn = QPushButton("Verify Phone & Create Account")
        verify_btn.setObjectName("ActionButton")
        verify_btn.clicked.connect(self.handle_phone_otp_verification)
        layout.addWidget(verify_btn)

        resend = ClickableLabel("Resend OTP")
        resend.setObjectName("ToggleLink")
        resend.clicked.connect(self.resend_otp)
        layout.addWidget(resend)

        return widget

    # ----------------------------------------------------
    # SWITCH FORMS
    # ----------------------------------------------------
    def toggle_forms(self):
        if self.stacked_widget.currentIndex() == self.INDEX_SIGNUP:
            self.show_login_form()
        else:
            self.show_signup_form()
    
    # ----------------------------------------------------
    # HANDLE SEND PHONE OTP
    # ----------------------------------------------------
    def handle_send_phone_otp(self):
        phone = self.phone_input.text().strip()
        if not phone:
            self.error_label.setText("Phone number is required.")
            self.error_label.setVisible(True)
            return

        # Normalize and validate phone number
        normalized_phone = self.normalize_phone_number(phone)
        phone_digits = normalized_phone.lstrip('+').replace(' ', '')
        if not phone_digits.isdigit() or not (6 <= len(phone_digits) <= 15):
            self.error_label.setText("Enter a valid phone number.")
            self.error_label.setVisible(True)
            return

        self.temp_phone = normalized_phone
        self.temp_phone_otp = str(random.randint(100000, 999999))

        # Send OTP SMS
        self.send_otp_sms(self.temp_phone, self.temp_phone_otp)

        # Clear any previous error
        self.error_label.setVisible(False)

        # Show phone OTP form
        self.show_phone_otp_form(self.temp_phone)

    def show_login_form(self, error=None):
        self.stacked_widget.setCurrentIndex(self.INDEX_LOGIN)
        self.form_title.setText("Login to Your Account")
        self.toggle_label.setText("Don't have an account? Sign Up")

        if error:
            self.error_label.setText(error)
            self.error_label.setVisible(True)
        else:
            self.error_label.setVisible(False)

        self.toggle_label.setVisible(True)

    def show_signup_form(self, error=None):
        self.stacked_widget.setCurrentIndex(self.INDEX_SIGNUP)
        self.form_title.setText("Create New Account")
        self.toggle_label.setText("Already have an account? Login")

        if error:
            self.error_label.setText(error)
            self.error_label.setVisible(True)
        else:
            self.error_label.setVisible(False)

        self.toggle_label.setVisible(True)

    def show_otp_form(self, email, error=None):
        self.stacked_widget.setCurrentIndex(self.INDEX_EMAIL_OTP)
        self.form_title.setText("Verify Your Email")
        self.otp_info_label.setText(f"An OTP was sent to <b>{email}</b>.")

        if error:
            self.error_label.setText(error)
            self.error_label.setVisible(True)
        else:
            self.error_label.setVisible(False)

        self.toggle_label.setVisible(False)

    # ----------------------------------------------------
    # HANDLE LOGIN
    # ----------------------------------------------------
    def handle_login(self):
        email = self.login_email.text().strip()
        password = self.login_password.text()

        if not email or not password:
            self.show_login_form("Email and password are required.")
            return

        if verify_user(email, password):
            # Rehash password if it's not already bcrypt
            rehash_password(email, password)

            conn = get_db_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Use * to avoid issues if schema changes (e.g. no gender column)
            cursor.execute("SELECT * FROM users WHERE email=?", (email,))
            user = cursor.fetchone()
            conn.close()

            if user:
                user_data = dict(user)
                if "id" in user_data:
                    user_data["user_id"] = user_data.pop("id")
                self.open_profile(user_data)
            else:
                self.show_login_form("User not found.")
        else:
            self.show_login_form("Invalid email or password.")

    # ----------------------------------------------------
    # HANDLE SIGNUP
    # ----------------------------------------------------
    def handle_signup(self):
        name = self.signup_name.text().strip()
        email = self.signup_email.text().strip()
        phone = self.signup_phone.text().strip()
        password = self.signup_password.text()
        confirm = self.signup_confirm_password.text()

        if not name or not email or not phone or not password:
            self.show_signup_form("All fields required.")
            return

        if password != confirm:
            self.show_signup_form("Passwords do not match.")
            return

        # Phone validation: accept leading '+' or digits, normalize to E.164
        phone_digits = phone.lstrip('+').replace(' ', '')
        if not phone_digits.isdigit() or not (6 <= len(phone_digits) <= 15):
            self.show_signup_form("Enter a valid phone number.")
            return

        # Check email already exists
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE email=?", (email,))
        if cur.fetchone():
            conn.close()
            self.show_signup_form("Email already registered.")
            return
        conn.close()

        # Save temp data (user enters only once)
        self.temp_name = name
        self.temp_email = email
        # normalize phone for SMS (E.164) and store 10-digit version for DB
        self.temp_phone = self.normalize_phone_number(phone)
        self.temp_phone_10digit = self.get_10_digit_phone(phone)
        self.temp_password = password

        # Generate EMAIL OTP
        self.temp_email_otp = str(random.randint(100000, 999999))

        # DEV visible

        # Send OTP Email
        self.send_otp_email(email, self.temp_email_otp)

        # Move to email OTP page
        self.show_otp_form(email)

    # ----------------------------------------------------
    # EMAIL OTP VERIFICATION
    # ----------------------------------------------------
    def handle_otp_verification(self):
        otp = self.otp_input.text().strip()

        if otp != self.temp_email_otp:
            self.show_otp_form(self.temp_email, "Invalid OTP.")
            return

        # EMAIL VERIFIED → Now send SMS OTP to saved phone
        self.temp_phone_otp = str(random.randint(100000, 999999))
        self.send_otp_sms(self.temp_phone, self.temp_phone_otp)

        self.show_phone_otp_form(self.temp_phone)


    # ----------------------------------------------------
    # EMAIL OTP SENDER
    # ----------------------------------------------------
    def send_otp_email(self, email, otp):
        sender = os.environ.get("GMAIL_SENDER_EMAIL", "kishansingh337502@gmail.com")
        password = os.environ.get("GMAIL_APP_PASSWORD")

        if not password:
            QMessageBox.warning(self, "Error", "Gmail app password not configured in .env file.")
            print("Error: GMAIL_APP_PASSWORD not set in environment")
            return

        try:
            msg = EmailMessage()
            msg["Subject"] = "OTP Verification"
            msg["From"] = sender
            msg["To"] = email
            msg.set_content(f"Your OTP code is: {otp}")

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                smtp.login(sender, password)
                smtp.send_message(msg)

            QMessageBox.information(self, "OTP Sent", f"OTP sent to {email}")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to send OTP.\n{e}")

    # ----------------------------------------------------
    # SMS OTP SENDER
    # ----------------------------------------------------

    def send_otp_sms(self, phone, otp):
        """
        Send SMS OTP via Twilio if available and configured,
        otherwise show OTP in UI fallback label for development.
        """
        try:
            # Normalize phone
            phone = self.normalize_phone_number(phone)

            if not TWILIO_AVAILABLE:
                # Twilio package not installed - use UI fallback
                raise RuntimeError("Twilio package not available")

            # Try to get credentials from environment
            account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
            auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
            messaging_service = os.environ.get("TWILIO_MESSAGING_SERVICE_SID")

            if not account_sid or not auth_token or not messaging_service:
                # Credentials not configured - use UI fallback
                raise RuntimeError("Twilio credentials not configured in environment")

            # All good - send via Twilio
            client = TwilioClient(account_sid, auth_token)
            message = client.messages.create(
                messaging_service_sid=messaging_service,
                body=f"Your OTP is: {otp}",
                to=phone
            )
            print("SMS Sent:", message.sid)
            # Hide fallback label on success
            if hasattr(self, 'phone_sms_fallback'):
                self.phone_sms_fallback.setVisible(False)

        except Exception as e:
            # Fallback: silently log error, don't show OTP on UI
            print(f"SMS sending error: {e}")
            # Hide fallback label - never display OTP on UI
            if hasattr(self, 'phone_sms_fallback'):
                self.phone_sms_fallback.setVisible(False)



    def show_phone_otp_form(self, phone, error=None):
        self.stacked_widget.setCurrentIndex(self.INDEX_PHONE_OTP)
        self.form_title.setText("Verify Your Phone")
        self.phone_otp_info_label.setText(f"An OTP was sent to <b>{phone}</b>.")
        if error:
            self.error_label.setText(error)
            self.error_label.setVisible(True)
        else:
            self.error_label.setVisible(False)
        self.toggle_label.setVisible(False)

    def handle_phone_otp_verification(self):
        otp = self.phone_otp_input.text().strip()

        if otp != self.temp_phone_otp:
            self.show_phone_otp_form(self.temp_phone, "Invalid OTP.")
            return

        # CREATE ACCOUNT (email + phone verified) - store 10-digit phone in DB
        if register_user(self.temp_name, self.temp_email, self.temp_password, self.temp_phone_10digit):
            
            conn = get_db_connection()
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM users WHERE email=?", (self.temp_email,))
            user = cur.fetchone()
            conn.close()

            user_data = dict(user)
            user_data["user_id"] = user_data.pop("id")

            # clear temp
            self.temp_name = None
            self.temp_email = None
            self.temp_phone = None
            self.temp_phone_10digit = None
            self.temp_password = None
            self.temp_email_otp = None
            self.temp_phone_otp = None

            self.open_profile(user_data)
        else:
            self.show_phone_otp_form(self.temp_phone, "Failed to create account.")


    # ----------------------------------------------------
    # RESEND OTP
    # ----------------------------------------------------
    def resend_otp(self):
        cur = self.stacked_widget.currentIndex()

        # resend email OTP
        if cur == self.INDEX_EMAIL_OTP:
            self.temp_email_otp = str(random.randint(100000, 999999))
            self.send_otp_email(self.temp_email, self.temp_email_otp)
            self.show_otp_form(self.temp_email, "New email OTP sent.")

        # resend phone OTP
        elif cur == self.INDEX_PHONE_OTP:
            self.temp_phone_otp = str(random.randint(100000, 999999))
            self.send_otp_sms(self.temp_phone, self.temp_phone_otp)
            self.show_phone_otp_form(self.temp_phone, "New phone OTP sent.")


    # ----------------------------------------------------
    # OPEN SHOP / LEADERBOARD / PROFILE
    # ----------------------------------------------------
    def open_shop(self, user_name):
        self.shop_window = ShopWindow(user_name)
        self.shop_window.show()
        self.close()

    def open_profile(self, user_data):
        from profile import ProfileWindow
        self.profile_window = ProfileWindow(user_data, "csrf_token_placeholder")
        self.profile_window.show()
        self.close()

    def open_leaderboard(self):
        if LEADERBOARD_AVAILABLE:
            self.leaderboard_window = LeaderboardApp()
            self.leaderboard_window.show()
            self.close()
        else:
            self.error_label.setText("Leaderboard unavailable.")
            self.error_label.setVisible(True)

    # ----------------------------------------------------
    # STYLES
    # ----------------------------------------------------
    def apply_styles(self):
        qss = """
        QMainWindow {
            background-color: #f0f2f5;
            font-family: "Poppins";
        }
        #LoginContainer {
            background: #fff;
            padding: 40px;
            border-radius: 15px;
            border: 1px solid #ddd;
        }
        #FormTitle {
            font-size: 22px;
            font-weight: bold;
            margin-bottom: 10px;
        }
        QLabel {
            font-size: 14px;
            color: #444;
        }
        QLineEdit {
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #ccc;
        }
        QPushButton#ActionButton {
            padding: 12px;
            border-radius: 8px;
            color: white;
            background-color: #6e8efb;
            font-weight: bold;
        }
        QLabel#ToggleLink {
            color: #6e8efb;
            font-weight: 500;
        }
        QLabel#ToggleLink:hover {
            color: #a777e3;
        }
        QLabel#ErrorMessage {
            color: red;
        }
        QLabel#SMSFallback {
            color: #666;
            font-size: 13px;
            margin-top: 8px;
            background: #fff8e1;
            padding: 8px;
            border-radius: 6px;
        }
        """
        self.setStyleSheet(qss)


# ----------------------------------------------------
# STARTUP
# ----------------------------------------------------
def setup_database():
    create_user_table()


if __name__ == "__main__":
    setup_database()
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec())
