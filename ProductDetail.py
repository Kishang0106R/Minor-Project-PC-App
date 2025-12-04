import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSpinBox, QComboBox, QMessageBox, QScrollArea, QFrame
)
from PyQt6.QtGui import QPixmap, QFont
from PyQt6.QtCore import Qt
import random
import time

from db import get_product_by_id, get_user_addresses, place_order, update_product_quantity, get_user_team, get_db_connection

class ProductDetailWindow(QMainWindow):
    def __init__(self, product_id, user_id):
        super().__init__()
        self.product_id = product_id
        self.user_id = user_id
        self.product_data = None

        self.setWindowTitle("Product Details - Rawspark")
        self.setGeometry(200, 200, 800, 600)

        self.init_ui()
        self.load_product_details()
        self.load_user_addresses()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Product Image
        self.image_label = QLabel()
        self.image_label.setFixedSize(300, 300)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("border: 1px solid #ddd; background-color: #f9f9f9;")
        main_layout.addWidget(self.image_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Product Name
        self.name_label = QLabel()
        self.name_label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.name_label)

        # Product Price
        self.price_label = QLabel()
        self.price_label.setFont(QFont("Arial", 16))
        self.price_label.setStyleSheet("color: #007BFF;")
        self.price_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.price_label)

        # Product Description
        desc_frame = QFrame()
        desc_frame.setStyleSheet("border: 1px solid #ddd; padding: 10px; background-color: #f9f9f9;")
        desc_layout = QVBoxLayout(desc_frame)
        desc_title = QLabel("Description:")
        desc_title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        desc_layout.addWidget(desc_title)
        self.desc_label = QLabel()
        self.desc_label.setWordWrap(True)
        desc_layout.addWidget(self.desc_label)
        main_layout.addWidget(desc_frame)

        # Quantity Available
        self.quantity_label = QLabel()
        self.quantity_label.setFont(QFont("Arial", 12))
        main_layout.addWidget(self.quantity_label)

        # Quantity Selector
        qty_layout = QHBoxLayout()
        qty_layout.addWidget(QLabel("Quantity:"))
        self.qty_spinbox = QSpinBox()
        self.qty_spinbox.setMinimum(1)
        self.qty_spinbox.setMaximum(100)  # Will be updated after loading product
        qty_layout.addWidget(self.qty_spinbox)
        qty_layout.addStretch()
        main_layout.addLayout(qty_layout)

        # Address Selector
        addr_layout = QHBoxLayout()
        addr_layout.addWidget(QLabel("Delivery Address:"))
        self.address_combo = QComboBox()
        self.address_combo.setMinimumWidth(400)
        addr_layout.addWidget(self.address_combo)
        addr_layout.addStretch()
        main_layout.addLayout(addr_layout)

        # Purchase Button
        self.purchase_btn = QPushButton("Purchase")
        self.purchase_btn.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.purchase_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.purchase_btn.clicked.connect(self.on_purchase_clicked)
        main_layout.addWidget(self.purchase_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        main_layout.addStretch()

    def load_product_details(self):
        self.product_data = get_product_by_id(self.product_id)
        if not self.product_data:
            QMessageBox.critical(self, "Error", "Product not found.")
            self.close()
            return

        # Load image
        if self.product_data['product_image']:
            pixmap = QPixmap()
            pixmap.loadFromData(self.product_data['product_image'])
            scaled_pixmap = pixmap.scaled(300, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.image_label.setPixmap(scaled_pixmap)
        else:
            self.image_label.setText("No Image Available")

        # Set labels
        self.name_label.setText(self.product_data['product_name'])
        self.price_label.setText(f"₹{self.product_data['product_price']:.2f}")
        self.desc_label.setText(self.product_data['product_description'] or "No description available.")
        self.quantity_label.setText(f"Available Quantity: {self.product_data['quantity']}")

        # Update spinbox max
        max_qty = self.product_data['quantity']
        self.qty_spinbox.setMaximum(max_qty if max_qty > 0 else 1)
        if max_qty == 0:
            self.purchase_btn.setEnabled(False)
            self.purchase_btn.setText("Out of Stock")

    def load_user_addresses(self):
        addresses = get_user_addresses(self.user_id)
        self.address_combo.clear()
        if not addresses:
            self.address_combo.addItem("No addresses available", None)
            self.purchase_btn.setEnabled(False)
            return

        for addr in addresses:
            addr_text = f"{addr['flat_house'] or ''}, {addr['building_apartment'] or ''}, {addr['street_road'] or ''}, {addr['area_locality'] or ''}, {addr['city']}, {addr['state']} - {addr['pincode']}"
            if addr['is_default']:
                addr_text += " (Default)"
            self.address_combo.addItem(addr_text, addr['id'])

        # Set default address as current
        for i in range(self.address_combo.count()):
            if "(Default)" in self.address_combo.itemText(i):
                self.address_combo.setCurrentIndex(i)
                break

    def on_purchase_clicked(self):
        if not self.product_data:
            return

        # Check if user has complete profile information
        conn = get_db_connection()
        if not conn:
            QMessageBox.critical(self, "Error", "Database connection failed.")
            return
        cursor = conn.cursor()
        cursor.execute("SELECT name, email, phone FROM users WHERE id = ?", (self.user_id,))
        user = cursor.fetchone()
        conn.close()

        if not user or not user['name'] or not user['email'] or not user['phone']:
            QMessageBox.warning(self, "Incomplete Profile", "Please complete your profile information (name, email, phone) before purchasing.")
            return

        quantity = self.qty_spinbox.value()
        address_id = self.address_combo.currentData()

        if not address_id:
            QMessageBox.warning(self, "Warning", "Please select a delivery address.")
            return

        if quantity > self.product_data['quantity']:
            QMessageBox.warning(self, "Warning", "Selected quantity exceeds available stock.")
            return

        # Get user's team (optional)
        user_team = get_user_team(self.user_id)
        team_id = user_team['id'] if user_team else None

        # Generate order ID (simple random for now)
        order_id = int(time.time() * 1000) + random.randint(1000, 9999)

        # Place order
        try:
            place_order(order_id, self.user_id, self.product_id, quantity, team_id)
            # Update product quantity
            new_qty = self.product_data['quantity'] - quantity
            update_product_quantity(self.product_id, new_qty)

            QMessageBox.information(self, "Success", f"Order placed successfully!\nOrder ID: {order_id}\nTotal: ₹{quantity * self.product_data['product_price']:.2f}")
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to place order: {str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Example usage
    window = ProductDetailWindow(product_id=1, user_id=1)
    window.show()
    sys.exit(app.exec())
