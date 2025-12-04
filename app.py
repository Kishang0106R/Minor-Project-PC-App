import sys
import sqlite3
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QPushButton,
    QSizePolicy
)
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtCore import Qt

from db import get_db_connection

# --- Try to import other app windows ---
# --- These files must be in the same directory ---
try:
    from UserLogin import LoginWindow
    STUDENT_LOGIN_AVAILABLE = True
except ImportError:
    print("Student Login app (UserLogin.py) not found. Link will be disabled.")
    STUDENT_LOGIN_AVAILABLE = False

try:
    from TeacherLogin import TeacherLoginWindow
    TEACHER_LOGIN_AVAILABLE = True
except ImportError:
    print("Teacher Login app (TeacherLogin.py) not found. Link will be disabled.")
    TEACHER_LOGIN_AVAILABLE = False

try:
    from PrincipalLogin import PrincipalLoginWindow
    PRINCIPAL_LOGIN_AVAILABLE = True
except ImportError:
    print("Principal Login app (PrincipalLogin.py) not found. Link will be disabled.")
    PRINCIPAL_LOGIN_AVAILABLE = False

# --- DATABASE CONFIGURATION ---
# SQLite database file
DB_FILE = 'minor.db'

# Import database connection function
from db import get_db_connection
# ------------------------------

class LeaderboardApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Raw Spark - Leaderboard")

        # Main central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.init_ui()
        self.load_data()
        self.apply_styles()
        self.showMaximized()

        self.user_login_window = None

    def init_ui(self):
        # --- Header ---
        header_widget = QWidget()
        header_widget.setObjectName("Header")
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(30, 30, 30, 30)

        title_label = QLabel("🏆 Leaderboard")
        title_label.setObjectName("HeaderTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(title_label)

        subtitle_label = QLabel("Top Performing Schools and Teams")
        subtitle_label.setObjectName("HeaderSubtitle")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(subtitle_label)

        self.main_layout.addWidget(header_widget)

        # --- Content Area ---
        content_widget = QWidget()
        content_widget.setObjectName("ContentArea")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 30, 20, 30)
        self.main_layout.addWidget(content_widget, 1) # Add stretch

        # --- Top Schools Section ---
        schools_section = QWidget()
        schools_section.setObjectName("LeaderboardSection")
        schools_layout = QVBoxLayout(schools_section)

        schools_title = QLabel("🏫 Top 10 Schools")
        schools_title.setObjectName("SectionTitle")
        schools_layout.addWidget(schools_title)

        self.schools_table = QTableWidget()
        self.schools_table.setColumnCount(4)
        self.schools_table.setHorizontalHeaderLabels(["Rank", "School Name", "Average Points", "Teams Count"])
        self.setup_table_style(self.schools_table)
        schools_layout.addWidget(self.schools_table)

        content_layout.addWidget(schools_section)

        # --- Top Teams Section ---
        teams_section = QWidget()
        teams_section.setObjectName("LeaderboardSection")
        teams_layout = QVBoxLayout(teams_section)

        teams_title = QLabel("👥 Top 10 Teams")
        teams_title.setObjectName("SectionTitle")
        teams_layout.addWidget(teams_title)

        self.teams_table = QTableWidget()
        self.teams_table.setColumnCount(5)
        self.teams_table.setHorizontalHeaderLabels(["Rank", "Team Name", "School", "Team Leader", "Points"])
        self.setup_table_style(self.teams_table)
        teams_layout.addWidget(self.teams_table)

        content_layout.addWidget(teams_section)

        # --- Nav Links ---
        nav_widget = QWidget()
        nav_layout = QHBoxLayout(nav_widget)
        nav_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_layout.setSpacing(10)
        nav_layout.setContentsMargins(0, 20, 0, 0) # Add top margin

        btn_student = QPushButton("Student Login")
        btn_teacher = QPushButton("Teacher Login")
        btn_principal = QPushButton("Principal Login")

        for btn in [btn_student, btn_teacher, btn_principal]:
            btn.setObjectName("NavButton")
            nav_layout.addWidget(btn)

        if STUDENT_LOGIN_AVAILABLE:
            btn_student.clicked.connect(self.on_student_login)
        else:
            btn_student.setText("Student Login (disabled)")
            btn_student.setEnabled(False)

        if TEACHER_LOGIN_AVAILABLE:
            btn_teacher.clicked.connect(self.on_teacher_login)
        else:
            btn_teacher.setText("Teacher Login (disabled)")
            btn_teacher.setEnabled(False)

        if PRINCIPAL_LOGIN_AVAILABLE:
            btn_principal.clicked.connect(self.on_principal_login)
        else:
            btn_principal.setText("Principal Login (disabled)")
            btn_principal.setEnabled(False)

        content_layout.addWidget(nav_widget)

    def on_student_login(self):
        if STUDENT_LOGIN_AVAILABLE:
            self.user_login_window = LoginWindow()
            self.user_login_window.show()
            self.close()

    def on_teacher_login(self):
        if TEACHER_LOGIN_AVAILABLE:
            self.user_login_window = TeacherLoginWindow()
            self.user_login_window.show()
            self.close()

    def on_principal_login(self):
        if PRINCIPAL_LOGIN_AVAILABLE:
            self.user_login_window = PrincipalLoginWindow()
            self.user_login_window.show()
            self.close()

    def setup_table_style(self, table):
        """Applies common styling to a QTableWidget."""
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        table.setSortingEnabled(False) # Sorting is done by SQL
        table.setMinimumHeight(350) # Give tables some default space
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)


    def load_data(self):
        """Fetches data from DB or mock data and populates tables."""
        top_schools, top_teams, error = self.fetch_data_from_db()

        if error:
            self.statusBar().showMessage(f"Connection Error: {error}. Loaded mock data.", 10000)
        else:
            self.statusBar().showMessage("Successfully loaded data from database.", 5000)

        self.populate_schools_table(top_schools)
        self.populate_teams_table(top_teams)

    def fetch_data_from_db(self):
        """Tries to connect to SQLite DB and run queries."""

        # --- Top 10 Schools Query ---
        schools_query = """
            SELECT
                s.school_name,
                (SUM(team_points) / COUNT(*)) as average_points,
                COUNT(*) as team_count
            FROM (
                SELECT
                    t.school_id,
                    t.id,
                    COALESCE(SUM(u.points), 0) as team_points
                FROM teams t
                LEFT JOIN team_members tm ON t.id = tm.team_id
                LEFT JOIN users u ON tm.user_id = u.id
                GROUP BY t.id, t.school_id
            ) sub
            JOIN schools s ON sub.school_id = s.id
            GROUP BY sub.school_id, s.school_name
            ORDER BY average_points DESC
            LIMIT 10
        """

        # --- Top 10 Teams Query (Optimized with JOIN) ---
        teams_query = """
            SELECT
                t.team_name,
                s.school_name,
                COALESCE(SUM(u.points), 0) as points,
                COALESCE(tc.name, 'Unknown') as teacher_name
            FROM teams t
            LEFT JOIN schools s ON t.school_id = s.id
            LEFT JOIN team_members tm ON t.id = tm.team_id
            LEFT JOIN users u ON tm.user_id = u.id
            LEFT JOIN teachers tc ON t.teacher_id = tc.id
            GROUP BY t.id, t.team_name, s.school_name, tc.name
            ORDER BY points DESC
            LIMIT 10
        """

        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(schools_query)
                schools_rows = cursor.fetchall()
                top_schools = [{'school_name': row[0], 'average_points': row[1], 'team_count': row[2]} for row in schools_rows]

                cursor.execute(teams_query)
                teams_rows = cursor.fetchall()
                top_teams = [{'team_name': row[0], 'school_name': row[1], 'points': row[2], 'teacher_name': row[3]} for row in teams_rows]

            return top_schools, top_teams, None

        except sqlite3.Error as err:
            print(f"Database Error: {err}")
            print("--- USING MOCK DATA ---")
            mock_schools, mock_teams = self.get_mock_data()
            return mock_schools, mock_teams, str(err)

    def get_mock_data(self):
        """Returns mock data if DB connection fails."""
        mock_schools = [
            {'school_name': 'Quantum High', 'average_points': 950.75, 'team_count': 4},
            {'school_name': 'Nebula Academy', 'average_points': 920.10, 'team_count': 5},
            {'school_name': 'Starlight Secondary', 'average_points': 880.00, 'team_count': 3},
            {'school_name': 'Titan Institute', 'average_points': 850.50, 'team_count': 6},
            {'school_name': 'Galaxy Prep', 'average_points': 810.20, 'team_count': 5},
            {'school_name': 'Orion International', 'average_points': 790.00, 'team_count': 4},
            {'school_name': 'Pulsar High', 'average_points': 760.80, 'team_count': 3},
            {'school_name': 'Meteor Magnet', 'average_points': 730.00, 'team_count': 7},
            {'school_name': 'Comet Collegiate', 'average_points': 710.10, 'team_count': 5},
            {'school_name': 'Astro Academy', 'average_points': 690.40, 'team_count': 6}
        ]

        mock_teams = [
            {'team_name': 'The Alphas', 'school_name': 'Quantum High', 'points': 2100, 'teacher_name': 'Mr. Edison'},
            {'team_name': 'Code Breakers', 'school_name': 'Nebula Academy', 'points': 1950, 'teacher_name': 'Ms. Turing'},
            {'team_name': 'Logic Lords', 'school_name': 'Quantum High', 'points': 1800, 'teacher_name': 'Mr. Edison'},
            {'team_name': 'Byte Knights', 'school_name': 'Starlight Secondary', 'points': 1750, 'teacher_name': 'Ms. Lovelace'},
            {'team_name': 'Data Dragons', 'school_name': 'Titan Institute', 'points': 1700, 'teacher_name': 'Mr. Hawking'},
            {'team_name': 'Circuit Surfers', 'school_name': 'Nebula Academy', 'points': 1650, 'teacher_name': 'Ms. Turing'},
            {'team_name': 'Pixel Pioneers', 'school_name': 'Galaxy Prep', 'points': 1600, 'teacher_name': 'Dr. Fermi'},
            {'team_name': 'Syntax Savvy', 'school_name': 'Titan Institute', 'points': 1550, 'teacher_name': 'Mr. Hawking'},
            {'team_name': 'Kernel Crew', 'school_name': 'Orion International', 'points': 1500, 'teacher_name': 'Ms. Curie'},
            {'team_name': 'The Innovators', 'school_name': 'Pulsar High', 'points': 1450, 'teacher_name': 'Mr. Newton'}
        ]
        return mock_schools, mock_teams

    def populate_schools_table(self, data):
        """Fills the schools table with data."""
        self.schools_table.setRowCount(len(data))
        bold_font = QFont()
        bold_font.setBold(True)

        red_color = QColor("#c60000")

        for index, school in enumerate(data):
            # 1. Rank
            rank_item = self.create_rank_item(index)
            self.schools_table.setItem(index, 0, rank_item)

            # 2. School Name
            name_item = QTableWidgetItem(school['school_name'])
            self.schools_table.setItem(index, 1, name_item)

            # 3. Average Points
            points_val = float(school.get('average_points', 0))
            points_item = QTableWidgetItem(f"{points_val:.2f}")
            points_item.setFont(bold_font)
            points_item.setForeground(red_color)
            points_item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.schools_table.setItem(index, 2, points_item)

            # 4. Teams Count
            count_item = QTableWidgetItem(f"{school.get('team_count', 0)} teams")
            self.schools_table.setItem(index, 3, count_item)

        self.schools_table.resizeColumnToContents(0)
        self.schools_table.resizeColumnToContents(1)


    def populate_teams_table(self, data):
        """Fills the teams table with data."""
        self.teams_table.setRowCount(len(data))
        bold_font = QFont()
        bold_font.setBold(True)

        red_color = QColor("#c60000")

        for index, team in enumerate(data):
            # 1. Rank
            rank_item = self.create_rank_item(index)
            self.teams_table.setItem(index, 0, rank_item)

            # 2. Team Name
            self.teams_table.setItem(index, 1, QTableWidgetItem(team['team_name']))

            # 3. School
            self.teams_table.setItem(index, 2, QTableWidgetItem(team['school_name']))

            # 4. Team Leader
            self.teams_table.setItem(index, 3, QTableWidgetItem(team['teacher_name']))

            # 5. Points
            points_val = int(team.get('points', 0))
            points_item = QTableWidgetItem(f"{points_val:,}") # Add comma separator
            points_item.setFont(bold_font)
            points_item.setForeground(red_color)
            points_item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.teams_table.setItem(index, 4, points_item)

        self.teams_table.resizeColumnToContents(0)
        self.teams_table.resizeColumnToContents(1)
        self.teams_table.resizeColumnToContents(2)
        self.teams_table.resizeColumnToContents(3)

    def create_rank_item(self, index):
        """Creates a styled QTableWidgetItem for the rank."""
        rank = index + 1
        rank_item = QTableWidgetItem(str(rank))
        rank_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

        font = QFont()
        font.setBold(True)
        rank_item.setFont(font)

        if index == 0:
            rank_item.setBackground(QColor("#ffd700")) # Gold
            rank_item.setForeground(QColor("#333333"))
        elif index == 1:
            rank_item.setBackground(QColor("#c0c0c0")) # Silver
            rank_item.setForeground(QColor("#333333"))
        elif index == 2:
            rank_item.setBackground(QColor("#cd7f32")) # Bronze
            rank_item.setForeground(QColor("#333333"))
        else:
            rank_item.setBackground(QColor("#c60000")) # Red
            rank_item.setForeground(QColor("#ffffff"))

        return rank_item

    def apply_styles(self):
        """Applies the QSS stylesheet to the application."""
        qss = """
        QMainWindow {
            font-family: Arial, sans-serif;
            background: #f4f4f4;
            color: #333;
        }

        #Header {
            background: #c60000;
            color: white;
        }

        #HeaderTitle {
            font-size: 32px;
            font-weight: bold;
            color: white;
            margin-bottom: 10px;
        }

        #HeaderSubtitle {
            font-size: 16px;
            color: white;
            opacity: 0.9;
        }

        #ContentArea {
            background-color: #f4f4f4;
        }

        #LeaderboardSection {
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            /* A drop shadow is complex in QSS, using a border instead */
            border: 1px solid #ddd;
        }

        #SectionTitle {
            color: #c60000;
            font-size: 20px;
            font-weight: bold;
            margin-bottom: 20px;
            text-align: center;
            border-bottom: 2px solid #c60000;
            padding-bottom: 10px;
        }

        QTableWidget {
            width: 100%;
            border: none;
            gridline-color: #ddd;
            font-size: 14px;
        }

        QHeaderView::section {
            background: #f8f9fa;
            color: #333;
            font-weight: bold;
            text-transform: uppercase;
            font-size: 13px;
            padding: 12px;
            border: none;
            border-bottom: 1px solid #ddd;
        }

        QTableWidget::item {
            padding: 15px;
            border-bottom: 1px solid #ddd;
            border-right: 1px solid #eee;
        }

        QTableWidget::item:selected {
            background-color: #e9ecef;
            color: #333;
        }

        QTableWidget::alternating-row-color {
            background-color: #f9f9f9;
        }

        QPushButton#NavButton {
            background: #c60000;
            color: white;
            padding: 12px 25px;
            text-decoration: none;
            border-radius: 5px;
            border: none;
            margin: 0 10px;
            font-size: 14px;
            font-weight: bold;
        }

        QPushButton#NavButton:hover {
            background: #a50000;
        }

        QStatusBar {
            background: #333;
            color: white;
            font-size: 12px;
        }
        """
        self.setStyleSheet(qss)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = LeaderboardApp()
    window.show()
    sys.exit(app.exec())
