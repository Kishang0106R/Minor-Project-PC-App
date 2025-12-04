import sqlite3
import bcrypt
import hashlib

DB_NAME = 'minor.db'

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password, hashed):
    if hashed.startswith('$2b$'):
        return bcrypt.checkpw(password.encode(), hashed.encode())
    elif len(hashed) == 32 and all(c in '0123456789abcdefABCDEF' for c in hashed):
        # MD5 hash
        return hashlib.md5(password.encode()).hexdigest() == hashed
    elif len(hashed) == 64 and all(c in '0123456789abcdefABCDEF' for c in hashed):
        # SHA-256 hash
        return hashlib.sha256(password.encode()).hexdigest() == hashed
    else:
        # Assume plain text for backward compatibility
        return password == hashed

def rehash_password(email, password, table='users'):
    """Rehash a password to bcrypt if it's not already."""
    conn = get_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    cursor.execute(f"SELECT password FROM {table} WHERE email = ?", (email,))
    result = cursor.fetchone()
    if result and not result[0].startswith('$2b$'):
        # Rehash to bcrypt
        new_hash = hash_password(password)
        cursor.execute(f"UPDATE {table} SET password = ? WHERE email = ?", (new_hash, email))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def ensure_table_exists(table_name):
    """Ensure the specified table exists; create it if not."""
    create_functions = {
        'users': create_user_table,
        'schools': create_school_table,
        'teachers': create_teacher_table,
        'orders': create_orders_table,
        'addresses': create_address_table,
        'products': create_products_table,
        'teams': create_teams_table,
        'team_members': create_team_members_table,
    }
    if table_name in create_functions:
        with sqlite3.connect(DB_NAME, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if not cursor.fetchone():
                create_functions[table_name]()

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn
    except Exception as e:
        print("DB Connection Error:", e)
        return None


def create_user_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            points INTEGER DEFAULT 0,
            phone TEXT,
            gender TEXT,
            flat_house TEXT,
            building_apartment TEXT,
            street_road TEXT,
            landmark TEXT,
            area_locality TEXT,
            pincode TEXT,
            district TEXT,
            city TEXT,
            state TEXT
        )
    """)
    conn.commit()
    conn.close()


def create_school_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            school_name TEXT,
            school_code TEXT,
            district TEXT,
            school_type TEXT,
            address TEXT,
            mobile TEXT,
            reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            principal_name TEXT,
            zone TEXT
        )
    """)
    conn.commit()
    conn.close()

def create_teacher_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            subject TEXT,
            school_id INTEGER,
            designation TEXT,
            class_assigned TEXT,
            mobile TEXT,
            reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (school_id) REFERENCES schools(id)
        )
    """)
    conn.commit()
    conn.close()


def create_orders_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            status TEXT DEFAULT 'pending',
            rating INTEGER DEFAULT NULL,
            review TEXT DEFAULT NULL,
            rating_date TIMESTAMP DEFAULT NULL,
            can_rate INTEGER DEFAULT 1,
            team_id INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (team_id) REFERENCES teams(id)
        )
    """)
    conn.commit()
    conn.close()


def create_address_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            flat_house TEXT DEFAULT NULL,
            building_apartment TEXT DEFAULT NULL,
            street_road TEXT DEFAULT NULL,
            landmark TEXT DEFAULT NULL,
            area_locality TEXT DEFAULT NULL,
            pincode TEXT DEFAULT NULL,
            district TEXT DEFAULT NULL,
            city TEXT DEFAULT 'Delhi',
            state TEXT DEFAULT 'Delhi (NCT)',
            is_default INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def create_products_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            product_description TEXT DEFAULT NULL,
            quantity INTEGER DEFAULT 0,
            product_price REAL NOT NULL,
            product_image BLOB DEFAULT NULL,
            product_image_type TEXT DEFAULT NULL,
            status TEXT DEFAULT 'active',
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            uploader_id INTEGER NOT NULL,
            team_id INTEGER,
            FOREIGN KEY (uploader_id) REFERENCES users(id),
            FOREIGN KEY (team_id) REFERENCES teams(id)
        )
    """)
    conn.commit()
    conn.close()


def create_teams_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_name TEXT NOT NULL,
            teacher_id INTEGER NOT NULL,
            school_id INTEGER NOT NULL,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            points INTEGER DEFAULT 0,
            FOREIGN KEY (teacher_id) REFERENCES teachers(id),
            FOREIGN KEY (school_id) REFERENCES schools(id)
        )
    """)
    conn.commit()
    conn.close()


def create_team_members_table():
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS team_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL UNIQUE,
            joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
            FOREIGN KEY (team_id) REFERENCES teams(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def migrate_teachers_to_school_id():
    """Migrate teachers table from school_name to school_id."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Check if school_name column exists
    cursor.execute("PRAGMA table_info(teachers)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'school_name' in columns and 'school_id' not in columns:
        # Add school_id column
        cursor.execute("ALTER TABLE teachers ADD COLUMN school_id INTEGER")
        # Populate school_id from schools table
        cursor.execute("""
            UPDATE teachers
            SET school_id = (SELECT id FROM schools WHERE schools.school_name = teachers.school_name)
            WHERE school_name IS NOT NULL
        """)
        # Drop school_name column
        cursor.execute("ALTER TABLE teachers DROP COLUMN school_name")
        # Add foreign key constraint
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("""
            CREATE TABLE teachers_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                subject TEXT,
                school_id INTEGER,
                designation TEXT,
                class_assigned TEXT,
                mobile TEXT,
                reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (school_id) REFERENCES schools(id)
            )
        """)
        cursor.execute("""
            INSERT INTO teachers_new (id, name, email, password, subject, school_id, designation, class_assigned, mobile, reg_date)
            SELECT id, name, email, password, subject, school_id, designation, class_assigned, mobile, reg_date FROM teachers
        """)
        cursor.execute("DROP TABLE teachers")
        cursor.execute("ALTER TABLE teachers_new RENAME TO teachers")
    conn.commit()
    conn.close()


def migrate_teams_to_school_id():
    """Migrate teams table to use school_id instead of school_name."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Check if school_name column exists
    cursor.execute("PRAGMA table_info(teams)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'school_name' in columns and 'school_id' not in columns:
        # Add school_id column
        cursor.execute("ALTER TABLE teams ADD COLUMN school_id INTEGER")
        # Populate school_id from teachers table
        cursor.execute("""
            UPDATE teams
            SET school_id = (SELECT school_id FROM teachers WHERE teachers.id = teams.teacher_id)
            WHERE teacher_id IS NOT NULL
        """)
        # Drop school_name column
        cursor.execute("ALTER TABLE teams DROP COLUMN school_name")
        # Add foreign key constraint
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("""
            CREATE TABLE teams_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_name TEXT NOT NULL,
                teacher_id INTEGER NOT NULL,
                school_id INTEGER NOT NULL,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                points INTEGER DEFAULT 0,
                FOREIGN KEY (teacher_id) REFERENCES teachers(id),
                FOREIGN KEY (school_id) REFERENCES schools(id)
            )
        """)
        cursor.execute("""
            INSERT INTO teams_new (id, team_name, teacher_id, school_id, created_date, points)
            SELECT id, team_name, teacher_id, school_id, created_date, points FROM teams
        """)
        cursor.execute("DROP TABLE teams")
        cursor.execute("ALTER TABLE teams_new RENAME TO teams")
    conn.commit()
    conn.close()


# ---------------- CRUD FUNCTIONS ----------------

import time

def register_user(name, email, password, phone=None, retries=3):
    """Register a new user into the database, with optional phone and retry on lock."""
    ensure_table_exists('users')
    for attempt in range(retries):
        conn = get_db_connection()
        if not conn:
            continue
        try:
            cursor = conn.cursor()
            if phone:
                cursor.execute("""
                    INSERT INTO users (name, email, password, phone)
                    VALUES (?, ?, ?, ?)
                """, (name, email, hash_password(password), phone))
            else:
                cursor.execute("""
                    INSERT INTO users (name, email, password)
                    VALUES (?, ?, ?)
                """, (name, email, hash_password(password)))
            conn.commit()
            conn.close()
            return True
        except sqlite3.OperationalError as e:
            conn.close()
            if "locked" in str(e).lower():
                print(f"Database locked — retrying ({attempt+1}/{retries})...")
                time.sleep(1)  # Wait 1 second and try again
            else:
                raise
        except sqlite3.IntegrityError:
            conn.close()
            return False
    return False



def verify_user(email, password):
    ensure_table_exists('users')
    conn = get_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE email = ?", (email,))
    result = cursor.fetchone()
    conn.close()
    if result:
        return verify_password(password, result[0])
    return False


def insert_school(name, email, password, school_name, school_code, district, school_type, address, mobile, principal_name, zone):
    ensure_table_exists('schools')
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO schools (name, email, password, school_name, school_code, district, school_type, address, mobile, principal_name, zone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, email, hash_password(password), school_name, school_code, district, school_type, address, mobile, principal_name, zone))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def enable_wal_mode():
    """Enable Write-Ahead Logging for better concurrency."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")

def migrate_products_team_id_nullable():
    """Migrate products table to make team_id nullable."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Check if team_id is NOT NULL
    cursor.execute("PRAGMA table_info(products)")
    columns = cursor.fetchall()
    team_id_not_null = any(col[1] == 'team_id' and col[3] for col in columns)  # col[3] is notnull
    if team_id_not_null:
        # Create new table with team_id nullable
        cursor.execute("""
            CREATE TABLE products_new (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                product_description TEXT DEFAULT NULL,
                quantity INTEGER DEFAULT 0,
                product_price REAL NOT NULL,
                product_image BLOB DEFAULT NULL,
                product_image_type TEXT DEFAULT NULL,
                status TEXT DEFAULT 'active',
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                uploader_id INTEGER NOT NULL,
                team_id INTEGER,
                FOREIGN KEY (uploader_id) REFERENCES users(id),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)
        # Copy all data
        cursor.execute("""
            INSERT INTO products_new (product_id, product_name, product_description, quantity, product_price, product_image, product_image_type, status, upload_date, uploader_id, team_id)
            SELECT product_id, product_name, product_description, quantity, product_price, product_image, product_image_type, status, upload_date, uploader_id, team_id FROM products
        """)
        # Drop old table and rename
        cursor.execute("DROP TABLE products")
        cursor.execute("ALTER TABLE products_new RENAME TO products")
    conn.commit()
    conn.close()

def migrate_products_team_id_not_null():
    """Migrate products table to make team_id NOT NULL, deleting products with NULL team_id."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Check if team_id is NULLable
    cursor.execute("PRAGMA table_info(products)")
    columns = cursor.fetchall()
    team_id_nullable = any(col[1] == 'team_id' and not col[3] for col in columns)  # col[3] is notnull
    if team_id_nullable:
        # Create new table with team_id NOT NULL
        cursor.execute("""
            CREATE TABLE products_new (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                product_description TEXT DEFAULT NULL,
                quantity INTEGER DEFAULT 0,
                product_price REAL NOT NULL,
                product_image BLOB DEFAULT NULL,
                product_image_type TEXT DEFAULT NULL,
                status TEXT DEFAULT 'active',
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                uploader_id INTEGER NOT NULL,
                team_id INTEGER NOT NULL,
                FOREIGN KEY (uploader_id) REFERENCES users(id),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)
        # Copy data where team_id is not NULL
        cursor.execute("""
            INSERT INTO products_new (product_id, product_name, product_description, quantity, product_price, product_image, product_image_type, status, upload_date, uploader_id, team_id)
            SELECT product_id, product_name, product_description, quantity, product_price, product_image, product_image_type, status, upload_date, uploader_id, team_id FROM products WHERE team_id IS NOT NULL
        """)
        # Drop old table and rename
        cursor.execute("DROP TABLE products")
        cursor.execute("ALTER TABLE products_new RENAME TO products")
    conn.commit()
    conn.close()

def migrate_orders_team_id_nullable():
    """Migrate orders table to make team_id nullable."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Check if team_id is NOT NULL
    cursor.execute("PRAGMA table_info(orders)")
    columns = cursor.fetchall()
    team_id_not_null = any(col[1] == 'team_id' and col[3] for col in columns)  # col[3] is notnull
    if team_id_not_null:
        # Disable foreign keys temporarily
        cursor.execute("PRAGMA foreign_keys=OFF")
        # Drop any existing orders_new table
        cursor.execute("DROP TABLE IF EXISTS orders_new")
        # Create new table with team_id nullable
        cursor.execute("""
            CREATE TABLE orders_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                status TEXT DEFAULT 'pending',
                rating INTEGER DEFAULT NULL,
                review TEXT DEFAULT NULL,
                rating_date TIMESTAMP DEFAULT NULL,
                can_rate INTEGER DEFAULT 1,
                team_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (product_id) REFERENCES products(product_id),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)
        # Copy all data
        cursor.execute("""
            INSERT INTO orders_new (id, order_id, user_id, product_id, quantity, order_date, status, rating, review, rating_date, can_rate, team_id)
            SELECT id, order_id, user_id, product_id, quantity, order_date, status, rating, review, rating_date, can_rate, team_id FROM orders
        """)
        # Drop old table and rename
        cursor.execute("DROP TABLE orders")
        cursor.execute("ALTER TABLE orders_new RENAME TO orders")
        # Re-enable foreign keys
        cursor.execute("PRAGMA foreign_keys=ON")
    conn.commit()
    conn.close()

def initialize_database():
    """Initialize the database by creating all tables."""
    create_user_table()
    create_school_table()
    create_teacher_table()
    create_teams_table()
    create_team_members_table()
    create_orders_table()
    create_address_table()
    create_products_table()
    migrate_teachers_to_school_id()
    migrate_teams_to_school_id()
    migrate_products_team_id_nullable()
    migrate_orders_team_id_nullable()

# ---------------- HELPER FUNCTIONS FOR TEACHER ADMIN ----------------

def get_students_not_in_team(team_id):
    """Get list of students (users) not in the specified team."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, email FROM users
        WHERE id NOT IN (SELECT user_id FROM team_members WHERE team_id = ?)
    """, (team_id,))
    students = cursor.fetchall()
    conn.close()
    return students

def get_team_members(team_id):
    """Get list of students in the specified team."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.id, u.name, u.email FROM users u
        JOIN team_members tm ON u.id = tm.user_id
        WHERE tm.team_id = ?
    """, (team_id,))
    members = cursor.fetchall()
    conn.close()
    return members

def get_team_member_count(team_id):
    """Get the number of members in the specified team."""
    conn = get_db_connection()
    if not conn:
        return 0
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM team_members WHERE team_id = ?", (team_id,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

def get_user_by_email(email):
    """Get user by email."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def add_student_to_team(team_id, user_id):
    """Add a student to a team. Removes from any existing team first."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Remove from any existing team
    cursor.execute("DELETE FROM team_members WHERE user_id = ?", (user_id,))
    # Add to new team
    cursor.execute("INSERT INTO team_members (team_id, user_id) VALUES (?, ?)", (team_id, user_id))
    conn.commit()
    conn.close()

def remove_student_from_team(team_id, user_id):
    """Remove a student from a team."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM team_members WHERE team_id = ? AND user_id = ?", (team_id, user_id))
    conn.commit()
    conn.close()

def get_team_products(team_id):
    """Get products uploaded by the specified team."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT product_id, product_name, product_description, product_price, status, upload_date
        FROM products WHERE team_id = ?
    """, (team_id,))
    result = cursor.fetchall()
    conn.close()
    return result

def get_products_for_school(school_id):
    """Get all products from teams in the specified school."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.product_id, p.product_name, p.product_description, p.product_price, p.upload_date, t.team_name
        FROM products p
        JOIN teams t ON p.team_id = t.id
        JOIN teachers te ON t.teacher_id = te.id
        WHERE te.school_id = ?
    """, (school_id,))
    result = cursor.fetchall()
    conn.close()
    return result

def update_product_status(product_id, status):
    """Update the status of a product (approve/reject)."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET status = ? WHERE product_id = ?", (status, product_id))
    conn.commit()
    conn.close()

def get_school_id_from_teacher(teacher_id):
    """Get school_id for a teacher."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT school_id FROM teachers WHERE id = ?", (teacher_id,))
    result = cursor.fetchone()
    school_id = result[0] if result else None
    conn.close()
    return school_id

# ---------------- HELPER FUNCTIONS FOR TEAMS ----------------

def get_teacher_teams(teacher_id):
    """Get list of teams for a teacher."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_name, created_date, points FROM teams WHERE teacher_id = ?
    """, (teacher_id,))
    teams = cursor.fetchall()
    conn.close()
    return teams

def create_team(teacher_id, team_name):
    """Create a new team for a teacher."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO teams (team_name, teacher_id) VALUES (?, ?)
    """, (team_name, teacher_id))
    conn.commit()
    team_id = cursor.lastrowid
    conn.close()
    return team_id

def delete_team(team_id):
    """Delete a team and its members."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    # Delete team members first
    cursor.execute("DELETE FROM team_members WHERE team_id = ?", (team_id,))
    # Delete the team
    cursor.execute("DELETE FROM teams WHERE id = ?", (team_id,))
    conn.commit()
    conn.close()

# ---------------- HELPER FUNCTIONS FOR ADDRESSES ----------------

def get_user_addresses(user_id):
    """Get all addresses for a user."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, created_at DESC
    """, (user_id,))
    addresses = cursor.fetchall()
    conn.close()
    return addresses

def add_address(user_id, flat_house, building_apartment, street_road, landmark, area_locality, pincode, district, city, state, is_default=False):
    """Add a new address for a user."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    if is_default:
        # Unset other defaults
        cursor.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
    cursor.execute("""
        INSERT INTO addresses (user_id, flat_house, building_apartment, street_road, landmark, area_locality, pincode, district, city, state, is_default)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, flat_house, building_apartment, street_road, landmark, area_locality, pincode, district, city, state, 1 if is_default else 0))
    conn.commit()
    address_id = cursor.lastrowid
    conn.close()
    return address_id

def update_address(address_id, flat_house, building_apartment, street_road, landmark, area_locality, pincode, district, city, state, is_default=False):
    """Update an existing address."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    user_id = cursor.execute("SELECT user_id FROM addresses WHERE id = ?", (address_id,)).fetchone()[0]
    if is_default:
        # Unset other defaults
        cursor.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
    cursor.execute("""
        UPDATE addresses SET flat_house = ?, building_apartment = ?, street_road = ?, landmark = ?, area_locality = ?, pincode = ?, district = ?, city = ?, state = ?, is_default = ?
        WHERE id = ?
    """, (flat_house, building_apartment, street_road, landmark, area_locality, pincode, district, city, state, 1 if is_default else 0, address_id))
    conn.commit()
    conn.close()

def delete_address(address_id):
    """Delete an address."""
    conn = get_db_connection()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM addresses WHERE id = ?", (address_id,))
    conn.commit()
    conn.close()

def set_default_address(user_id, address_id):
    """Set an address as default."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        cursor.execute("UPDATE addresses SET is_default = 1 WHERE id = ? AND user_id = ?", (address_id, user_id))
        conn.commit()

# ---------------- HELPER FUNCTIONS FOR ORDERS ----------------

def get_user_orders(user_id):
    """Get all orders for a user, including product details."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.id, o.order_id, o.user_id, o.product_id, o.quantity, o.order_date, o.status,
               o.rating, o.review, o.rating_date, o.can_rate, o.team_id,
               p.product_name, (o.quantity * p.product_price) as total_amount
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.user_id = ?
        ORDER BY o.order_date DESC
    """, (user_id,))
    result = cursor.fetchall()
    conn.close()
    return result

# ---------------- HELPER FUNCTIONS FOR PRODUCTS ----------------

def get_user_products(user_id):
    """Get all products uploaded by a user."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("""
        SELECT product_id, product_name, product_description, quantity, product_price,
               product_image, product_image_type, status, upload_date, uploader_id, team_id
        FROM products
        WHERE uploader_id = ?
        ORDER BY upload_date DESC
    """, (user_id,))
    products = cursor.fetchall()
    conn.close()
    return products

def get_user_team(user_id):
    """Get team info for a user."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT t.id, t.team_name FROM team_members tm JOIN teams t ON tm.team_id = t.id WHERE tm.user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def is_user_in_team(user_id):
    """Check if a user is part of any team."""
    conn = get_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM team_members WHERE user_id = ? LIMIT 1", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def insert_product(product_name, product_description, quantity, product_price, product_image, product_image_type, uploader_id, team_id, status='pending'):
    """Insert a new product into the database."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO products (product_name, product_description, quantity, product_price, product_image, product_image_type, uploader_id, team_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (product_name, product_description, quantity, product_price, product_image, product_image_type, uploader_id, team_id, status))
        conn.commit()
        return cursor.lastrowid

def update_product(product_id, product_name, product_description, quantity, product_price):
    """Update an existing product."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE products SET product_name = ?, product_description = ?, quantity = ?, product_price = ?
            WHERE product_id = ?
        """, (product_name, product_description, quantity, product_price, product_id))
        conn.commit()

def delete_product(product_id):
    """Delete a product."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
        conn.commit()

def get_product_by_id(product_id):
    """Get a single product by ID."""
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("""
        SELECT product_id, product_name, product_description, quantity, product_price,
               product_image, product_image_type, status, upload_date, uploader_id, team_id
        FROM products WHERE product_id = ?
    """, (product_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def update_product_quantity(product_id, new_quantity):
    """Update the quantity of a product."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE products SET quantity = ? WHERE product_id = ?", (new_quantity, product_id))
        conn.commit()

def get_user_id_by_name(name):
    """Get user ID by name."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE name = ?", (name,))
        result = cursor.fetchone()
        return result[0] if result else None

def place_order(order_id, user_id, product_id, quantity, team_id=None):
    """Place a new order."""
    with sqlite3.connect(DB_NAME, timeout=10) as conn:
        cursor = conn.cursor()
        # Check available quantity
        cursor.execute("SELECT quantity FROM products WHERE product_id = ?", (product_id,))
        result = cursor.fetchone()
        if not result or result[0] < quantity:
            raise ValueError("Insufficient stock for the product.")
        cursor.execute("""
            INSERT INTO orders (order_id, user_id, product_id, quantity, team_id)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, user_id, product_id, quantity, team_id))
        conn.commit()
        return cursor.lastrowid

enable_wal_mode()
initialize_database()
