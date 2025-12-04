import sys
import sqlite3
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QScrollArea, QGridLayout, QFrame, QProgressBar, QMessageBox
)
from PyQt6.QtGui import QPixmap, QCursor
from PyQt6.QtCore import Qt, pyqtSignal
from profile import ProfileWindow

from db import get_db_connection

# ----------------------------------------------------------------------
#  Custom Product Card Widget (Replicates the JS-generated card)
# ----------------------------------------------------------------------

class ProductCard(QFrame):
    """
    A custom, clickable widget that displays a single product.
    It loads image from BLOB data in database.
    """
    # Signal that emits the product ID when clicked
    clicked = pyqtSignal(int)

    def __init__(self, product_data):
        super().__init__()
        self.product_data = product_data

        self.product_id = int(self.product_data['product_id'])

        self.init_ui()
        self.load_image()

    def init_ui(self):
        self.setObjectName("ProductCard")
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 1. Image Container
        self.image_label = QLabel()
        self.image_label.setObjectName("ProductImage")
        self.image_label.setFixedSize(200, 180)  # Fixed size for consistent display
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setText("No Image Available") # Default text
        layout.addWidget(self.image_label)

        # 2. Product Name
        name_label = QLabel(self.product_data['product_name'])
        name_label.setObjectName("ProductName")
        name_label.setWordWrap(True)
        layout.addWidget(name_label)

        # 3. Product Price
        price_label = QLabel(f"{self.product_data['product_price']} Rs")
        price_label.setObjectName("ProductPrice")
        layout.addWidget(price_label, 0, Qt.AlignmentFlag.AlignLeft)

        layout.addStretch() # Pushes content up

    def load_image(self):
        if not self.product_data['product_image']:
            return # Leave "No Image Available" text

        image_data = self.product_data['product_image']
        pixmap = QPixmap()
        pixmap.loadFromData(image_data)

        # Scale pixmap to fixed dimensions to ensure proper display
        self.image_label.setPixmap(pixmap.scaled(
            200, 180,  # Fixed width and height for consistent display
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))
        self.image_label.setText("") # Clear "No Image" text

    def mouseReleaseEvent(self, event):
        """Emits the clicked signal when the card is clicked."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.product_id)
        super().mouseReleaseEvent(event)

# ----------------------------------------------------------------------
#  Main Shop Window (Replicates shop.php)
# ----------------------------------------------------------------------

class ShopWindow(QMainWindow):

    def __init__(self, user_name):
        super().__init__()
        self.user_name = user_name
        self.all_products = []  # Store all products for filtering

        self.setWindowTitle("Rawspark - Products")
        self.showMaximized()  # Always open in full screen

        # --- Central Widget & Main Layout ---
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0) # Full width header
        main_layout.setSpacing(0)

        # 1. Create Header
        header_widget = self.create_header()
        main_layout.addWidget(header_widget)

        # 2. Create Main Content Area
        content_widget = self.create_main_content()
        main_layout.addWidget(content_widget)

        # Connect signals
        self.connect_signals()

        # Start loading products
        self.load_products()

    def create_header(self):
        """Creates the top header widget."""
        header_frame = QFrame()
        header_frame.setObjectName("Header")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(20, 10, 20, 10)

        # --- Left Side ---
        left_layout = QHBoxLayout()
        logo_label = QLabel()
        # You would load your logo image here
        # pixmap = QPixmap("images/weblogo.jpg")
        # logo_label.setPixmap(pixmap.scaled(48, 48))
        logo_label.setText("LOGO") # Placeholder
        logo_label.setFixedSize(48, 48)
        logo_label.setObjectName("Logo")

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search products...")
        self.search_bar.setObjectName("SearchBar")

        left_layout.addWidget(logo_label)
        left_layout.addWidget(self.search_bar)

        # --- Right Side (Profile) ---
        right_layout = QHBoxLayout()
        self.profile_btn = QPushButton("👤") # Placeholder
        self.profile_btn.setFixedSize(32, 32)
        self.profile_btn.setObjectName("ProfileButton")
        self.profile_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        welcome_label = QLabel(f"Welcome, {self.user_name}")
        welcome_label.setObjectName("WelcomeText")

        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("LogoutButton")
        self.logout_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        right_layout.addWidget(self.profile_btn)
        right_layout.addWidget(welcome_label)
        right_layout.addWidget(self.logout_btn)

        # --- Assemble Header Layout ---
        header_layout.addLayout(left_layout)
        header_layout.addStretch(1)
        header_layout.addLayout(right_layout)

        return header_frame

    def create_main_content(self):
        """Creates the scrolling product grid area."""
        content_frame = QFrame()
        content_frame.setObjectName("MainContent")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(40, 30, 40, 30) # Padding
        
        title = QLabel("Available Products")
        title.setObjectName("SectionTitle")
        content_layout.addWidget(title)
        
        # Scroll Area for products
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setObjectName("ProductScrollArea")
        
        # Widget to hold the grid
        grid_container = QWidget()
        
        # The Product Grid
        self.product_grid_layout = QGridLayout(grid_container)
        self.product_grid_layout.setSpacing(20)
        self.product_grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        scroll_area.setWidget(grid_container)
        content_layout.addWidget(scroll_area)
        
        return content_frame

    def load_products(self):
        """Fetches the product list from the database."""
        print("Fetching products from database...")
        conn = get_db_connection()
        if not conn:
            self.show_error_message("Database connection failed.")
            return

        cursor = conn.cursor()
        cursor.execute("SELECT product_id, product_name, product_price, product_image, status FROM products WHERE status = 'active' AND quantity > 0")
        products = cursor.fetchall()
        conn.close()

        if products:
            self.all_products = []
            for product in products:
                product_dict = {
                    'product_id': product['product_id'],
                    'product_name': product['product_name'],
                    'product_price': product['product_price'],
                    'product_image': product['product_image'],
                    'status': product['status']
                }
                self.all_products.append(product_dict)
            print(f"Loaded {len(self.all_products)} products.")
            self.display_products(self.all_products)
        else:
            self.show_error_message("No products available.")

    def display_products(self, products):
        """Clears and populates the grid with ProductCard widgets."""
        # Clear existing widgets from the grid
        while self.product_grid_layout.count():
            child = self.product_grid_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not products:
            self.show_error_message("No products available.")
            return

        # Fixed number of columns for consistent layout
        max_cols = 4

        # Populate grid
        for i, product_data in enumerate(products):
            row = i // max_cols
            col = i % max_cols

            card = ProductCard(product_data)
            card.clicked.connect(self.on_product_clicked)  # Connect signal

            self.product_grid_layout.addWidget(card, row, col)

    def connect_signals(self):
        """Connects all UI signals to their slots."""
        self.search_bar.textChanged.connect(self.on_search_text_changed)
        self.logout_btn.clicked.connect(self.on_logout_clicked)
        self.profile_btn.clicked.connect(self.on_profile_clicked)

    def on_search_text_changed(self, text):
        """Filters products based on search text."""
        if not self.all_products:
            return

        query = text.lower().strip()
        if not query:
            filtered_products = self.all_products
        else:
            filtered_products = [
                product for product in self.all_products
                if query in product['product_name'].lower()
            ]

        self.display_products(filtered_products)

    def on_logout_clicked(self):
        """Handles logout button click."""
        print("Logout clicked!")
        # In a real app, clear session and return to login
        self.close()

    def on_product_clicked(self, product_id):
        """Handles the click event from a ProductCard."""
        print(f"Product clicked! ID: {product_id}")
        # Fetch user_id from database using user_name
        from db import get_user_id_by_name
        user_id = get_user_id_by_name(self.user_name)
        if not user_id:
            QMessageBox.warning(self, "Error", "User not found in database.")
            return

        # Open product detail window
        from ProductDetail import ProductDetailWindow
        self.product_detail_window = ProductDetailWindow(product_id, user_id)
        self.product_detail_window.show()

    def on_profile_clicked(self):
        """Handles profile button click."""
        print("Profile button clicked!")
        # Fetch actual user data from database using user_name
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT id, name, email, phone, gender FROM users WHERE name=?", (self.user_name,))
        user = cursor.fetchone()
        conn.close()

        if user:
            user_data = dict(user)
            user_data['user_id'] = user_data.pop('id')  # Rename 'id' to 'user_id'
            simulated_csrf_token = "abc123def456"  # From PHP session

            self.profile_window = ProfileWindow(user_data, simulated_csrf_token)
            self.profile_window.show()
            self.close()
        else:
            QMessageBox.warning(self, "Error", "User not found in database.")

    def show_error_message(self, message):
        """Displays an error message in the grid area."""
        # Clear grid
        while self.product_grid_layout.count():
            child = self.product_grid_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        # Show error
        error_label = QLabel(message)
        error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_label.setObjectName("ErrorMessage")
        self.product_grid_layout.addWidget(error_label, 0, 0)


# ----------------------------------------------------------------------
#  Application Stylesheet (QSS)
# ----------------------------------------------------------------------

STYLESHEET = """
/* --- General --- */
QWidget {
    font-family: 'Poppins', 'Segoe UI', sans-serif;
    color: #333;
    font-size: 14px;
}
QMainWindow {
    background-color: #F8F9FA; /* Light background */
}

/* --- Header --- */
QFrame#Header {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E0E0E0;
}
QLabel#Logo {
    background-color: #EEE;
    border-radius: 24px;
    color: #888;
    qproperty-alignment: AlignCenter;
}
QLineEdit#SearchBar {
    padding: 8px 12px;
    border: 1px solid #CCC;
    border-radius: 18px;
    font-size: 14px;
    min-width: 300px;
}
QLineEdit#SearchBar:focus {
    border-color: #007BFF;
    outline: none;
}
QLabel#ProfilePhoto {
    background-color: #DDD;
    border-radius: 16px;
    color: #555;
    qproperty-alignment: AlignCenter;
}
QLabel#WelcomeText {
    font-weight: 500;
    margin: 0 10px;
}
QPushButton#LogoutButton {
    background-color: #F8F9FA;
    color: #D9534F;
    border: 1px solid #D9534F;
    padding: 8px 16px;
    border-radius: 6px;
    font-weight: 600;
}
QPushButton#LogoutButton:hover {
    background-color: #D9534F;
    color: #FFFFFF;
}
QPushButton#ProfileButton {
    background-color: #F8F9FA;
    color: #007BFF;
    border: 1px solid #007BFF;
    border-radius: 16px;
    font-size: 16px;
}
QPushButton#ProfileButton:hover {
    background-color: #007BFF;
    color: #FFFFFF;
}

/* --- Main Content --- */
QFrame#MainContent {
    background-color: transparent;
}
QLabel#SectionTitle {
    font-size: 24px;
    font-weight: 700;
    color: #222;
    margin-bottom: 20px;
}
QScrollArea#ProductScrollArea {
    border: none;
    background-color: transparent;
}

/* --- Product Card --- */
QFrame#ProductCard {
    background-color: #FFFFFF;
    border-radius: 10px;
    border: 1px solid #E5E5E5;
    min-height: 300px;
    max-width: 250px;
}
QFrame#ProductCard:hover {
    border-color: #007BFF; /* Highlight on hover */
}
QLabel#ProductImage {
    background-color: #F9F9F9;
    border-radius: 6px;
    color: #999;
    font-style: italic;
    font-size: 13px;
}
QLabel#ProductName {
    font-size: 16px;
    font-weight: 600;
    color: #333;
}
QLabel#ProductPrice {
    font-size: 15px;
    font-weight: 500;
    color: #007BFF;
}

/* --- Error Message --- */
QLabel#ErrorMessage {
    font-size: 18px;
    color: #666;
    font-style: italic;
}

"""

# ----------------------------------------------------------------------
#  Run Application
# ----------------------------------------------------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # --- Simulate a logged-in user ---
    # In a real app, you'd get this from a login window
    # The PHP code checks for $_SESSION['user_name']
    SESSION_USER_NAME = "TestUser" 
    
    window = ShopWindow(user_name=SESSION_USER_NAME)
    window.setStyleSheet(STYLESHEET) # Apply all styles
    window.showMaximized()
    
    sys.exit(app.exec())