import sys
import sqlite3
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QPushButton, QStackedWidget,
    QFrame, QFormLayout, QMessageBox, QScrollArea, QButtonGroup,
    QTextEdit, QDialog, QFileDialog, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtNetwork import QNetworkAccessManager
from db import (create_address_table, get_user_addresses, add_address,
                update_address, delete_address, set_default_address,
                get_user_orders, get_user_team, insert_product,
                get_user_products, update_product, delete_product, is_user_in_team, get_db_connection)


# ----------------------------------------------------------------------
#  Page 1: Personal Information Widget
# ----------------------------------------------------------------------

class PersonalInfoPage(QWidget):
    def __init__(self, user_data):
        super().__init__()
        self.user_data = user_data
        self.is_submitting = False
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.alert_label = QLabel()
        self.alert_label.setObjectName("AlertLabel")
        self.alert_label.hide()
        layout.addWidget(self.alert_label)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        self.name_edit = QLineEdit(self.user_data.get('name', ''))
        self.email_edit = QLineEdit(self.user_data.get('email', ''))
        self.email_edit.setReadOnly(True) # Like the 'readonly' attribute
        self.email_edit.setToolTip("Contact administrator to update email address")
        
        self.phone_edit = QLineEdit(self.user_data.get('phone', ''))
        self.phone_edit.setPlaceholderText("10 digit phone number")
        
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["Prefer not to say", "Male", "Female", "Other"])
        gender = self.user_data.get('gender', '')
        if gender == 'male':
            self.gender_combo.setCurrentIndex(1)
        elif gender == 'female':
            self.gender_combo.setCurrentIndex(2)
        elif gender == 'other':
            self.gender_combo.setCurrentIndex(3)
        
        form_layout.addRow(QLabel("Full Name *:"), self.name_edit)
        form_layout.addRow(QLabel("Email Address:"), self.email_edit)
        form_layout.addRow(QLabel("Phone Number:"), self.phone_edit)
        form_layout.addRow(QLabel("Gender:"), self.gender_combo)

        layout.addLayout(form_layout)

        self.save_btn = QPushButton("Save Changes")
        self.save_btn.setObjectName("SaveButton")
        self.save_btn.clicked.connect(self.handle_save)
        layout.addWidget(self.save_btn, 0, Qt.AlignmentFlag.AlignCenter)
    def handle_save(self):
        if self.is_submitting:
            return

        self.alert_label.hide()

        # --- Validation ---
        name = self.name_edit.text().strip()
        if not name:
            self.show_alert("Please enter your full name.", "error")
            return

        phone = self.phone_edit.text().strip()
        if phone and (not phone.isdigit() or len(phone) != 10):
            self.show_alert("Please enter a valid 10 digit phone number.", "error")
            return

        self.is_submitting = True
        self.save_btn.setText("Saving...")
        self.save_btn.setEnabled(False)

        name = self.name_edit.text().strip()
        gender_text = self.gender_combo.currentText().lower()
        if gender_text == 'prefer not to say':
            gender_text = ''

        # Update database
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users SET name = ?, phone = ?, gender = ? WHERE id = ?
            """, (name, phone, gender_text, self.user_data['user_id']))
            conn.commit()
            conn.close()

            self.show_alert("Profile updated successfully!", "success")
            # Update local data
            self.user_data.update({
                'name': name,
                'phone': phone,
                'gender': gender_text
            })
        except Exception as e:
            self.show_alert(f"Error updating profile: {str(e)}", "error")

        self.is_submitting = False
        self.save_btn.setText("Save Changes")
        self.save_btn.setEnabled(True)

    def show_alert(self, message, status="success"):
        self.alert_label.setText(message)
        self.alert_label.setProperty("status", status)
        self.alert_label.setStyleSheet(self.styleSheet()) # Re-apply for property
        self.alert_label.show()

# ----------------------------------------------------------------------
#  Page 5: Orders Widget
# ----------------------------------------------------------------------

class OrderCard(QFrame):
    """A custom widget to display a single order card."""
    def __init__(self, order_data, user_id):
        super().__init__()
        self.order_data = order_data
        self.user_id = user_id
        self.setObjectName("OrderCard")

        self.order_id = self.order_data['id']
        self.product_id = self.order_data['product_id']

        main_layout = QVBoxLayout(self)

        title = QLabel(f"Order #{order_data['order_id']}")
        title.setObjectName("OrderTitle")
        main_layout.addWidget(title)

        main_layout.addWidget(QLabel(f"<b>Date:</b> {order_data['order_date']}"))
        main_layout.addWidget(QLabel(f"<b>Product:</b> {order_data['product_name']}"))
        main_layout.addWidget(QLabel(f"<b>Total:</b> ₹{float(order_data['total_amount']):.2f}"))
        main_layout.addWidget(QLabel(f"<b>Status:</b> {order_data['status']}"))

        if self.order_data['can_rate']:
            self.rate_section = QWidget()
            rate_layout = QVBoxLayout(self.rate_section)
            rate_layout.setContentsMargins(0, 10, 0, 0)

            self.rate_toggle_btn = QPushButton("Rate this product")
            self.rate_toggle_btn.setObjectName("RateButton")
            self.rate_toggle_btn.setCheckable(True)
            self.rate_toggle_btn.clicked.connect(self.toggle_rate_form)
            rate_layout.addWidget(self.rate_toggle_btn)

            self.rate_form = QFrame()
            self.rate_form.setObjectName("RateForm")
            form_layout = QVBoxLayout(self.rate_form)

            form_layout.addWidget(QLabel("Rating:"))
            self.rating_combo = QComboBox()
            self.rating_combo.addItems(["1", "2", "3", "4", "5"])
            self.rating_combo.setCurrentIndex(4) # Default to 5
            form_layout.addWidget(self.rating_combo)

            self.review_text = QTextEdit()
            self.review_text.setPlaceholderText("Write a short review (optional)")
            form_layout.addWidget(self.review_text)

            self.submit_rating_btn = QPushButton("Submit Rating")
            self.submit_rating_btn.setObjectName("SubmitRatingButton")
            self.submit_rating_btn.clicked.connect(self.submit_rating)
            form_layout.addWidget(self.submit_rating_btn)

            self.rate_form.hide()
            rate_layout.addWidget(self.rate_form)
            main_layout.addWidget(self.rate_section)

    def toggle_rate_form(self):
        self.rate_form.setVisible(self.rate_toggle_btn.isChecked())

    def submit_rating(self):
        rating = self.rating_combo.currentText()
        review = self.review_text.toPlainText()

        self.submit_rating_btn.setEnabled(False)
        self.submit_rating_btn.setText("Submitting...")

        # Update database
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE orders SET rating = ?, review = ?, rating_date = datetime('now'), can_rate = 0
                WHERE id = ? AND user_id = ?
            """, (rating, review, self.order_id, self.user_id))
            conn.commit()
            conn.close()

            # Success
            self.rate_section.deleteLater() # Remove the whole section
            QMessageBox.information(self, "Rating Submitted", "Thank you for your rating!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not submit rating: {str(e)}")
            self.submit_rating_btn.setEnabled(True)
            self.submit_rating_btn.setText("Submit Rating")


class OrdersPage(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(QLabel("<h2>Your Orders</h2>"))

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

        scroll_content = QWidget()
        self.orders_layout = QVBoxLayout(scroll_content)
        self.orders_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)

    def load_content(self):
        """Called by main window when this page is shown."""
        self.clear_layout()
        loading_label = QLabel("Loading orders...")
        loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.orders_layout.addWidget(loading_label)

        try:
            orders = get_user_orders(self.user_id)
            self.clear_layout()
            if not orders:
                self.orders_layout.addWidget(QLabel("No orders found."))
            else:
                for order in orders:
                    card = OrderCard(order, self.user_id)
                    self.orders_layout.addWidget(card)
        except Exception as e:
            self.clear_layout()
            self.orders_layout.addWidget(QLabel(f"Error loading orders: {str(e)}"))

    def clear_layout(self):
        while self.orders_layout.count():
            child = self.orders_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

# ----------------------------------------------------------------------
#  Page 4: Products Widget
# ----------------------------------------------------------------------

class ProductsPage(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.team_id = None
        self.team_name = None

        self.layout = QVBoxLayout(self)
        self.status_label = QLabel("Loading team information...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.status_label)

        # Header with Add Product button
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("<h2>Manage Products</h2>"))

        self.add_product_btn = QPushButton("Add Product")
        self.add_product_btn.clicked.connect(self.add_product)
        header_layout.addWidget(self.add_product_btn, 0, Qt.AlignmentFlag.AlignRight)

        self.layout.addLayout(header_layout)

        # Products table
        self.products_table = QTableWidget()
        self.products_table.setColumnCount(6)
        self.products_table.setHorizontalHeaderLabels(["Name", "Description", "Quantity", "Price", "Status", "Actions"])
        self.products_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.products_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.layout.addWidget(self.products_table)

        # Initially hide table and button
        self.products_table.hide()
        self.add_product_btn.hide()

    def load_content(self):
        self.status_label.setText("Loading team information...")
        self.status_label.setProperty("status", "loading")
        self.status_label.setStyleSheet(self.styleSheet())

        try:
            team_info = get_user_team(self.user_id)
            if team_info:
                self.team_id, self.team_name = team_info
                self.status_label.setText(f"Team: {self.team_name}")
                self.status_label.setProperty("status", "success")
            else:
                self.team_id = None
                self.team_name = None
                self.status_label.setText("No team membership - managing your own products.")
                self.status_label.setProperty("status", "info")
            self.load_products()
            self.add_product_btn.show()
        except Exception as e:
            self.status_label.setText(f"Error loading team information: {str(e)}")
            self.status_label.setProperty("status", "error")
            self.products_table.hide()
            self.add_product_btn.hide()

        self.status_label.setStyleSheet(self.styleSheet())

    def load_products(self):
        try:
            products = get_user_products(self.user_id)
            self.products_table.setRowCount(len(products))
            for row, product in enumerate(products):
                self.products_table.setItem(row, 0, QTableWidgetItem(product['product_name']))
                self.products_table.setItem(row, 1, QTableWidgetItem(product['product_description'] or ""))
                self.products_table.setItem(row, 2, QTableWidgetItem(str(product['quantity'])))
                self.products_table.setItem(row, 3, QTableWidgetItem(f"₹{product['product_price']:.2f}"))
                self.products_table.setItem(row, 4, QTableWidgetItem(product['status']))

                # Action buttons
                action_widget = QWidget()
                action_layout = QHBoxLayout(action_widget)
                action_layout.setContentsMargins(0, 0, 0, 0)

                edit_btn = QPushButton("Edit")
                edit_btn.clicked.connect(lambda _, pid=product['product_id']: self.edit_product(pid))
                action_layout.addWidget(edit_btn)

                delete_btn = QPushButton("Delete")
                delete_btn.clicked.connect(lambda _, pid=product['product_id']: self.delete_product(pid))
                action_layout.addWidget(delete_btn)

                action_layout.addStretch()
                self.products_table.setCellWidget(row, 5, action_widget)
                self.products_table.setRowHeight(row, 50)

            self.products_table.show()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not load products: {str(e)}")

    def edit_product(self, product_id):
        # Get current product data
        try:
            products = get_user_products(self.user_id)
            product = next((p for p in products if p['product_id'] == product_id), None)
            if product:
                dialog = EditProductDialog(product, self)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.load_products()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not edit product: {str(e)}")

    def delete_product(self, product_id):
        reply = QMessageBox.question(self, "Delete Product", "Are you sure you want to delete this product?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                delete_product(product_id)
                self.load_products()
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not delete product: {str(e)}")

    def add_product(self):
        dialog = AddProductDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_products()


class AddProductDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Product")
        self.setModal(True)
        self.resize(400, 350)

        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.name_edit = QLineEdit()
        form_layout.addRow("Product Name *:", self.name_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        form_layout.addRow("Description:", self.description_edit)

        self.quantity_edit = QLineEdit()
        form_layout.addRow("Quantity *:", self.quantity_edit)

        self.price_edit = QLineEdit()
        form_layout.addRow("Price (Rs) *:", self.price_edit)

        # Image Upload
        image_layout = QHBoxLayout()
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("Select product image...")
        self.image_path_edit.setReadOnly(True)
        image_layout.addWidget(self.image_path_edit)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_image)
        image_layout.addWidget(self.browse_btn)

        form_layout.addRow("Product Image:", image_layout)

        layout.addLayout(form_layout)

        # Buttons
        buttons_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_product)
        buttons_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

    def browse_image(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Product Image", "", "Images (*.png *.jpg *.jpeg *.gif *.bmp)")
        if file_name:
            self.image_path_edit.setText(file_name)

    def save_product(self):
        # Validation
        name = self.name_edit.text().strip()
        description = self.description_edit.toPlainText().strip()
        quantity_text = self.quantity_edit.text().strip()
        price_text = self.price_edit.text().strip()
        image_path = self.image_path_edit.text().strip()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Please enter a product name.")
            return

        if not quantity_text or not quantity_text.isdigit() or int(quantity_text) <= 0:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid quantity (positive integer).")
            return

        try:
            price = float(price_text)
            if price <= 0:
                raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid price (positive number).")
            return

        # Process image
        product_image = None
        product_image_type = None
        if image_path:
            try:
                with open(image_path, 'rb') as f:
                    product_image = f.read()
                # Get file extension for type
                import os
                _, ext = os.path.splitext(image_path)
                product_image_type = ext.lower().lstrip('.')
                if product_image_type not in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                    product_image_type = 'png'  # Default fallback
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not read image file: {str(e)}")
                return

        # Team membership check
        if not self.parent().team_id:
            QMessageBox.warning(self, "Error", "You must be a member of a team to add products.")
            return

        try:
            insert_product(
                product_name=name,
                product_description=description if description else None,
                quantity=int(quantity_text),
                product_price=price,
                product_image=product_image,
                product_image_type=product_image_type,
                uploader_id=self.parent().user_id,
                team_id=self.parent().team_id
            )
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not add product: {str(e)}")


class EditProductDialog(QDialog):
    def __init__(self, product, parent=None):
        super().__init__(parent)
        self.product = product
        self.setWindowTitle("Edit Product")
        self.setModal(True)
        self.resize(400, 300)

        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.name_edit = QLineEdit(product['product_name'])
        form_layout.addRow("Product Name *:", self.name_edit)

        self.description_edit = QTextEdit(product['product_description'] or "")
        self.description_edit.setMaximumHeight(80)
        form_layout.addRow("Description:", self.description_edit)

        self.quantity_edit = QLineEdit(str(product['quantity']))
        form_layout.addRow("Quantity *:", self.quantity_edit)

        self.price_edit = QLineEdit(str(product['product_price']))
        form_layout.addRow("Price (Rs) *:", self.price_edit)

        layout.addLayout(form_layout)

        # Buttons
        buttons_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_product)
        buttons_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

    def save_product(self):
        # Validation
        name = self.name_edit.text().strip()
        description = self.description_edit.toPlainText().strip()
        quantity_text = self.quantity_edit.text().strip()
        price_text = self.price_edit.text().strip()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Please enter a product name.")
            return

        if not quantity_text or not quantity_text.isdigit() or int(quantity_text) <= 0:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid quantity (positive integer).")
            return

        try:
            price = float(price_text)
            if price <= 0:
                raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid price (positive number).")
            return

        try:
            update_product(self.product['product_id'], name, description, int(quantity_text), price)
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not update product: {str(e)}")

# ----------------------------------------------------------------------
#  Address Management Classes
# ----------------------------------------------------------------------

class AddressCard(QFrame):
    def __init__(self, address_data, parent=None):
        super().__init__(parent)
        self.address_data = address_data
        self.parent = parent
        self.setObjectName("AddressCard")
        self.setFrameStyle(QFrame.Shape.Box)
        self.setLineWidth(1)

        layout = QVBoxLayout(self)

        # Address details
        address_text = self.format_address()
        address_label = QLabel(address_text)
        address_label.setWordWrap(True)
        layout.addWidget(address_label)

        # Default indicator
        if address_data['is_default']:
            default_label = QLabel("Default Address")
            default_label.setObjectName("DefaultLabel")
            layout.addWidget(default_label)

        # Buttons
        buttons_layout = QHBoxLayout()
        edit_btn = QPushButton("Edit")
        edit_btn.clicked.connect(self.edit_address)
        buttons_layout.addWidget(edit_btn)

        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self.delete_address)
        buttons_layout.addWidget(delete_btn)

        if not address_data['is_default']:
            set_default_btn = QPushButton("Set as Default")
            set_default_btn.clicked.connect(self.set_as_default)
            buttons_layout.addWidget(set_default_btn)

        layout.addLayout(buttons_layout)

    def format_address(self):
        addr = self.address_data
        parts = []
        if addr['flat_house']:
            parts.append(f"Flat/House: {addr['flat_house']}")
        if addr['building_apartment']:
            parts.append(f"Building/Apartment: {addr['building_apartment']}")
        if addr['street_road']:
            parts.append(f"Street/Road: {addr['street_road']}")
        if addr['landmark']:
            parts.append(f"Landmark: {addr['landmark']}")
        if addr['area_locality']:
            parts.append(f"Area/Locality: {addr['area_locality']}")
        if addr['pincode']:
            parts.append(f"Pincode: {addr['pincode']}")
        if addr['district']:
            parts.append(f"District: {addr['district']}")
        if addr['city']:
            parts.append(f"City: {addr['city']}")
        if addr['state']:
            parts.append(f"State: {addr['state']}")
        return "\n".join(parts)

    def edit_address(self):
        # Open edit dialog
        if self.parent:
            self.parent.edit_address(self.address_data)

    def delete_address(self):
        reply = QMessageBox.question(self, "Delete Address", "Are you sure you want to delete this address?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                delete_address(self.address_data['id'])
                if self.parent:
                    self.parent.load_addresses()
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not delete address: {str(e)}")

    def set_as_default(self):
        try:
            set_default_address(self.address_data['user_id'], self.address_data['id'])
            if self.parent:
                self.parent.load_addresses()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not set default address: {str(e)}")


class AddressDialog(QDialog):
    def __init__(self, user_id, address_data=None, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.address_data = address_data  # None for new address
        self.setWindowTitle("Add Address" if address_data is None else "Edit Address")
        self.setModal(True)
        self.resize(400, 500)

        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.flat_house_edit = QLineEdit(address_data['flat_house'] if address_data else "")
        form_layout.addRow("Flat/House No. *:", self.flat_house_edit)

        self.building_edit = QLineEdit(address_data['building_apartment'] if address_data else "")
        form_layout.addRow("Building/Apartment:", self.building_edit)

        self.street_edit = QLineEdit(address_data['street_road'] if address_data else "")
        form_layout.addRow("Street/Road *:", self.street_edit)

        self.landmark_edit = QLineEdit(address_data['landmark'] if address_data else "")
        form_layout.addRow("Landmark:", self.landmark_edit)

        self.area_edit = QLineEdit(address_data['area_locality'] if address_data else "")
        form_layout.addRow("Area/Locality *:", self.area_edit)

        self.pincode_edit = QLineEdit(address_data['pincode'] if address_data else "")
        self.pincode_edit.setPlaceholderText("6 digit pincode")
        form_layout.addRow("Pincode *:", self.pincode_edit)

        self.district_combo = QComboBox()
        self.district_combo.addItems(["Central Delhi", "East Delhi", "New Delhi", "North Delhi", "North East Delhi", "North West Delhi", "South Delhi", "South East Delhi", "South West Delhi", "West Delhi"])
        current_district = address_data['district'] if address_data and address_data['district'] else "New Delhi"
        if address_data and address_data['city'] == 'Delhi' and address_data['district']:
            current_district = address_data['district']
        index = self.district_combo.findText(current_district)
        if index >= 0:
            self.district_combo.setCurrentIndex(index)
        form_layout.addRow("District *:", self.district_combo)

        self.city_combo = QComboBox()
        self.city_combo.addItems(["Delhi"])
        current_city = address_data['city'] if address_data else "Delhi"
        index = self.city_combo.findText(current_city)
        if index >= 0:
            self.city_combo.setCurrentIndex(index)
        form_layout.addRow("City *:", self.city_combo)

        self.state_combo = QComboBox()
        self.state_combo.addItems(["Delhi (NCT)"])
        current_state = address_data['state'] if address_data else "Delhi (NCT)"
        index = self.state_combo.findText(current_state)
        if index >= 0:
            self.state_combo.setCurrentIndex(index)
        form_layout.addRow("State *:", self.state_combo)

        layout.addLayout(form_layout)

        # Buttons
        buttons_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_address)
        buttons_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

    def save_address(self):
        # Validation
        flat_house = self.flat_house_edit.text().strip()
        street = self.street_edit.text().strip()
        area = self.area_edit.text().strip()
        pincode = self.pincode_edit.text().strip()
        city = self.city_combo.currentText()
        state = self.state_combo.currentText()

        if not flat_house or not street or not area or not pincode or not city or not state:
            QMessageBox.warning(self, "Validation Error", "Please fill in all required fields marked with *.")
            return

        if len(pincode) != 6 or not pincode.isdigit():
            QMessageBox.warning(self, "Validation Error", "Please enter a valid 6-digit pincode.")
            return

        building = self.building_edit.text().strip()
        landmark = self.landmark_edit.text().strip()
        district = self.district_combo.currentText()

        try:
            if self.address_data:
                # Update existing
                update_address(
                    self.address_data['id'], flat_house, building, street, landmark, area,
                    pincode, district, city, state, self.address_data['is_default']
                )
            else:
                # Add new
                add_address(self.user_id, flat_house, building, street, landmark, area, pincode, district, city, state)
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not save address: {str(e)}")


class AddressesPage(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.init_ui()
        self.load_addresses()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Header
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("<h2>Manage Addresses</h2>"))

        add_btn = QPushButton("Add New Address")
        add_btn.clicked.connect(self.add_address)
        header_layout.addWidget(add_btn, 0, Qt.AlignmentFlag.AlignRight)

        layout.addLayout(header_layout)

        # Scroll area for addresses
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

        scroll_content = QWidget()
        self.addresses_layout = QVBoxLayout(scroll_content)
        self.addresses_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)

    def load_addresses(self):
        # Clear existing
        while self.addresses_layout.count():
            child = self.addresses_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        try:
            addresses = get_user_addresses(self.user_id)
            if not addresses:
                self.addresses_layout.addWidget(QLabel("No addresses found. Add your first address!"))
            else:
                for addr in addresses:
                    card = AddressCard(addr, self)
                    self.addresses_layout.addWidget(card)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not load addresses: {str(e)}")

    def add_address(self):
        dialog = AddressDialog(self.user_id, parent=self)
        if dialog.exec() == AddressDialog.DialogCode.Accepted:
            self.load_addresses()

    def edit_address(self, address_data):
        dialog = AddressDialog(self.user_id, address_data, parent=self)
        if dialog.exec() == AddressDialog.DialogCode.Accepted:
            self.load_addresses()

class UploadProductPage(QWidget):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.team_id = None
        self.team_name = None
        self.is_submitting = False

        self.init_ui()
        self.load_team_info()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Alert label for messages
        self.alert_label = QLabel()
        self.alert_label.setObjectName("AlertLabel")
        self.alert_label.hide()
        layout.addWidget(self.alert_label)

        # Team info label
        self.team_label = QLabel("Checking team membership...")
        self.team_label.setObjectName("TeamLabel")
        layout.addWidget(self.team_label)

        # Form container
        self.form_frame = QFrame()
        self.form_frame.setObjectName("UploadForm")
        form_layout = QFormLayout(self.form_frame)
        form_layout.setSpacing(15)

        # Product Name
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Enter product name")
        form_layout.addRow(QLabel("Product Name *:"), self.name_edit)

        # Product Description
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Enter product description (optional)")
        self.description_edit.setMaximumHeight(100)
        form_layout.addRow(QLabel("Description:"), self.description_edit)

        # Quantity
        self.quantity_edit = QLineEdit()
        self.quantity_edit.setPlaceholderText("Enter quantity (e.g., 10)")
        form_layout.addRow(QLabel("Quantity *:"), self.quantity_edit)

        # Price
        self.price_edit = QLineEdit()
        self.price_edit.setPlaceholderText("Enter price in Rs (e.g., 99.99)")
        form_layout.addRow(QLabel("Price (Rs) *:"), self.price_edit)

        # Image Upload
        image_layout = QHBoxLayout()
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("Select product image...")
        self.image_path_edit.setReadOnly(True)
        image_layout.addWidget(self.image_path_edit)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_image)
        image_layout.addWidget(self.browse_btn)

        form_layout.addRow(QLabel("Product Image:"), image_layout)

        layout.addWidget(self.form_frame)

        # Submit button
        self.submit_btn = QPushButton("Upload Product")
        self.submit_btn.setObjectName("SubmitButton")
        self.submit_btn.clicked.connect(self.submit_product)
        layout.addWidget(self.submit_btn, 0, Qt.AlignmentFlag.AlignCenter)

        # Initially disable form
        self.form_frame.setEnabled(False)

    def load_team_info(self):
        try:
            in_team = is_user_in_team(self.user_id)
            if in_team:
                team_info = get_user_team(self.user_id)
                if team_info:
                    self.team_id, self.team_name = team_info
                    self.team_label.setText(f"Team: {self.team_name}")
                    self.team_label.setProperty("status", "success")
                else:
                    self.team_id = None
                    self.team_name = None
                    self.team_label.setText("Team membership found, but team details are unavailable.")
                    self.team_label.setProperty("status", "warning")
            else:
                self.team_id = None
                self.team_name = None
                self.team_label.setText("No team membership - products will be uploaded without team association.")
                self.team_label.setProperty("status", "info")
            self.form_frame.setEnabled(True)
        except Exception as e:
            self.team_id = None
            self.team_name = None
            self.team_label.setText(f"Error loading team info: {str(e)}")
            self.team_label.setProperty("status", "error")
            self.form_frame.setEnabled(False)

        self.team_label.setStyleSheet(self.styleSheet())

    def browse_image(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Product Image", "", "Images (*.png *.jpg *.jpeg *.gif *.bmp)")
        if file_name:
            self.image_path_edit.setText(file_name)

    def submit_product(self):
        if self.is_submitting:
            return

        self.alert_label.hide()

        # Validation
        name = self.name_edit.text().strip()
        description = self.description_edit.toPlainText().strip()
        quantity_text = self.quantity_edit.text().strip()
        price_text = self.price_edit.text().strip()
        image_path = self.image_path_edit.text().strip()

        if not name:
            self.show_alert("Please enter a product name.", "error")
            return

        if not quantity_text or not quantity_text.isdigit() or int(quantity_text) <= 0:
            self.show_alert("Please enter a valid quantity (positive integer).", "error")
            return

        try:
            price = float(price_text)
            if price <= 0:
                raise ValueError()
        except ValueError:
            self.show_alert("Please enter a valid price (positive number).", "error")
            return

        # No team membership check required

        # Process image
        product_image = None
        product_image_type = None
        if image_path:
            try:
                with open(image_path, 'rb') as f:
                    product_image = f.read()
                # Get file extension for type
                import os
                _, ext = os.path.splitext(image_path)
                product_image_type = ext.lower().lstrip('.')
                if product_image_type not in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                    product_image_type = 'png'  # Default fallback
            except Exception as e:
                self.show_alert(f"Error reading image file: {str(e)}", "error")
                return

        self.is_submitting = True
        self.submit_btn.setText("Uploading...")
        self.submit_btn.setEnabled(False)

        # Insert product
        try:
            insert_product(
                product_name=name,
                product_description=description if description else None,
                quantity=int(quantity_text),
                product_price=price,
                product_image=product_image,
                product_image_type=product_image_type,
                uploader_id=self.user_id,
                team_id=self.team_id
            )

            self.show_alert("Product uploaded successfully!", "success")

            # Clear form
            self.name_edit.clear()
            self.description_edit.clear()
            self.quantity_edit.clear()
            self.price_edit.clear()
            self.image_path_edit.clear()

        except Exception as e:
            self.show_alert(f"Error uploading product: {str(e)}", "error")

        self.is_submitting = False
        self.submit_btn.setText("Upload Product")
        self.submit_btn.setEnabled(True)

    def show_alert(self, message, status="success"):
        self.alert_label.setText(message)
        self.alert_label.setProperty("status", status)
        self.alert_label.setStyleSheet(self.styleSheet())
        self.alert_label.show()

# ----------------------------------------------------------------------
#  Main Profile Window
# ----------------------------------------------------------------------

class ProfileWindow(QMainWindow):
    def __init__(self, user_data, csrf_token):
        super().__init__()
        self.user_data = user_data
        self.csrf_token = csrf_token
        
        self.network_manager = QNetworkAccessManager(self)
        # TODO: Add cookie jar if session cookies are needed
        
        self.setWindowTitle("User Profile")
        self.setGeometry(0, 0, 1920, 1080)
        
        self.init_ui()
        self.apply_styles()
        
    def init_ui(self):
        # --- Create Header ---
        header = self.create_header()
        
        # --- Main Container (Sidebar + Content) ---
        main_container = QWidget()
        main_layout = QHBoxLayout(main_container)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # --- Sidebar ---
        sidebar = self.create_sidebar()
        
        # --- Content Stack ---
        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("ContentStack")
        
        # Create pages
        self.page1_personal = PersonalInfoPage(self.user_data)
        self.page2_addresses = AddressesPage(self.user_data['user_id'])
        self.page3_upload = UploadProductPage(self.user_data['user_id'])
        self.page4_products = ProductsPage(self.user_data['user_id'])
        self.page5_orders = OrdersPage(self.user_data['user_id'])
        
        self.content_stack.addWidget(self.page1_personal)
        self.content_stack.addWidget(self.page2_addresses)
        self.content_stack.addWidget(self.page3_upload)
        self.content_stack.addWidget(self.page4_products)
        self.content_stack.addWidget(self.page5_orders)
        
        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.content_stack, 1) # Content takes stretch

        # --- Root Layout ---
        root_widget = QWidget()
        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(header)
        root_layout.addWidget(main_container, 1) # Main container takes stretch
        
        self.setCentralWidget(root_widget)

    def create_header(self):
        header_frame = QFrame()
        header_frame.setObjectName("ProfileHeader")
        header_layout = QHBoxLayout(header_frame)

        self.logo_btn = QPushButton("LOGO") # Placeholder
        self.logo_btn.setObjectName("LogoButton")
        self.logo_btn.setFlat(True)
        self.logo_btn.clicked.connect(self.on_logo_clicked)

        avatar_label = QLabel("👤") # Placeholder
        avatar_label.setObjectName("ProfileAvatar")

        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("LogoutButton")
        self.logout_btn.clicked.connect(self.handle_logout)

        header_layout.addWidget(self.logo_btn)
        header_layout.addStretch(1)
        header_layout.addWidget(avatar_label)
        header_layout.addWidget(self.logout_btn)

        return header_frame

    def create_sidebar(self):
        sidebar_frame = QFrame()
        sidebar_frame.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(sidebar_frame)
        
        title = QLabel("ACCOUNT SETTINGS")
        title.setObjectName("SidebarTitle")
        sidebar_layout.addWidget(title)
        
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        
        buttons = [
            "Personal Information", "Manage Addresses", "Upload Product",
            "Manage Products", "Orders"
        ]
        
        for i, text in enumerate(buttons):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _, index=i: self.navigate_to(index))
            sidebar_layout.addWidget(btn)
            self.button_group.addButton(btn, i)
        
        # Set default
        self.button_group.button(0).setChecked(True)
        sidebar_layout.addStretch(1)
        return sidebar_frame

    def navigate_to(self, index):
        self.content_stack.setCurrentIndex(index)
        
        # Call load_content for dynamic pages
        widget = self.content_stack.widget(index)
        if hasattr(widget, 'load_content'):
            widget.load_content()
            
    def handle_logout(self):
        reply = QMessageBox.question(self, "Logout", "Are you sure you want to logout?",QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            print("Logging out...")
            # In a real app, you'd close this window and show the login
            self.close()

    def on_logo_clicked(self):
        """Handles logo button click to redirect to shop page."""
        print("Logo clicked! Redirecting to shop page...")
        # Close the profile window and open the shop window
        self.close()
        # Simulate opening shop window (in a real app, you'd manage windows properly)
        from shop import ShopWindow
        simulated_user_name = self.user_data.get('name', 'User')
        self.shop_window = ShopWindow(user_name=simulated_user_name)
        self.shop_window.show()

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget {
                font-family: 'Arial', sans-serif;
                font-size: 14px;
                color: white;
            }
            QMainWindow {
                background-color: #666666;
            }
            
            /* --- Header --- */
            QFrame#ProfileHeader {
                background-color: #ffffff;
                border-bottom: 1px solid #ddd;
                padding: 10px 20px;
            }
            QPushButton#LogoButton {
                font-weight: bold;
                font-size: 20px;
                color: #007bff;
                border: none;
                background: transparent;
            }
            QPushButton#LogoButton:hover {
                color: #0056b3;
            }
            QLabel#ProfileAvatar {
                width: 40px;
                height: 40px;
                border-radius: 20px; /* QSS half-height for circle */
                background-color: #eee;
                font-size: 20px;
                qproperty-alignment: AlignCenter;
            }
            QPushButton#LogoutButton {
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                background-color: #ff4444;
                color: white;
            }
            QPushButton#LogoutButton:hover {
                background-color: #e03434;
            }
            
            /* --- Sidebar --- */
            QFrame#Sidebar {
                background-color: white;
                border-radius: 8px;
                border: 1px solid #ddd;
                padding: 15px;
                max-width: 250px;
            }
            QLabel#SidebarTitle {
                font-size: 16px;
                font-weight: bold;
                color: #333;
                margin-bottom: 10px;
            }
            QFrame#Sidebar QPushButton {
                padding: 10px;
                border: none;
                background-color: gray;
                text-align: left;
                border-radius: 4px;
                cursor: pointer;
            }
            QFrame#Sidebar QPushButton:hover {
                background-color: #30cccf;
            }
            QFrame#Sidebar QPushButton:checked {
                background-color: #007bff;
                color: white;
            }
            
            /* --- Content Area --- */
            QStackedWidget#ContentStack > QWidget {
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                border: 1px solid #ddd;
            }
            
            /* --- Form Styles --- */
            QFormLayout QLabel {
                font-weight: 500;
                color: #333;
                padding-top: 5px; /* Align with input */
            }
            QLineEdit, QComboBox, QTextEdit {
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 14px;
            }
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
                border-color: #007bff;
            }
            QLineEdit[readOnly="true"] {
                background-color: #e9ecef;
            }
            
            /* --- Save Button --- */
            QPushButton#SaveButton {
                padding: 10px 20px;
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 15px;
                font-weight: 500;
            }
            QPushButton#SaveButton:hover {
                background-color: #218838;
            }
            QPushButton#SaveButton:disabled {
                background-color: #6c757d;
            }
            
            /* --- Alert Label --- */
            QLabel#AlertLabel {
                padding: 15px;
                margin-bottom: 15px;
                border-radius: 4px;
                font-weight: 500;
            }
            QLabel#AlertLabel[status="success"] {
                color: #155724;
                background-color: #d4edda;
                border: 1px solid #c3e6cb;
            }
            QLabel#AlertLabel[status="error"] {
                color: #721c24;
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
            }
            
            /* --- Products Page Alert --- */
            ProductsPage QLabel[status="error"] {
                color: #721c24;
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                padding: 20px;
                border-radius: 8px;
            }
            
            /* --- Order Card --- */
            QFrame#OrderCard {
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 15px;
                margin-bottom: 10px;
            }
            QLabel#OrderTitle {
                font-size: 16px;
                font-weight: bold;
                color: #0056b3;
            }
            QPushButton#RateButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
            }
            QPushButton#RateButton:hover { background-color: #0056b3; }
            QFrame#RateForm {
                margin-top: 10px;
                padding: 10px;
                background-color: #f9f9f9;
                border-radius: 4px;
            }
            QPushButton#SubmitRatingButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                margin-top: 5px;
            }
        """)

# --- Run Application ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # --- Simulate PHP Session Data ---
    # This data is fetched by your PHP script and passed to the page.
    # In a desktop app, this would come from a login response.
    simulated_user_data = {
        'user_id': 1,
        'name': 'Test User',
        'email': 'test@example.com',
        'phone': '9876543210',
        'gender': 'male',
        'profile_photo': 'images/profilePhoto.png'
    }
    
    simulated_csrf_token = "abc123def456" # From PHP session
    
    window = ProfileWindow(simulated_user_data, simulated_csrf_token)
    window.show()
    
    # Load default content
    window.navigate_to(0)
    
    sys.exit(app.exec())