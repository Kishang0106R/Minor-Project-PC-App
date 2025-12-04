# Raw Spark - School Management System

A comprehensive desktop application for managing school operations, including student leaderboards, user authentication, teacher administration, and product purchases. Built with Python and PyQt6.

## Project Overview

Raw Spark is a multi-user school management system with role-based access for students, teachers, and administrators. The application features a leaderboard system, user authentication with secure password management, and a shop for product purchases.

## Features

- **User Authentication**: Secure login system for students, teachers, and principals
- **Leaderboard System**: Real-time leaderboard displaying student rankings
- **User Profiles**: Manage user information and settings
- **School Registration**: Register schools and manage institutional data
- **Teacher Administration**: Tools for teachers to manage classes and records
- **Principal Dashboard**: Administrative controls for school management
- **Shop System**: Purchase products and manage transactions
- **Product Details**: View detailed information about available products
- **Secure Database**: SQLite with bcrypt password hashing and support for multiple hash algorithms

## Project Structure

```
Minor-Project-PC-App/
├── app.py                    # Main application entry point with leaderboard
├── db.py                     # Database management and user operations
├── UserLogin.py              # Student/User login interface
├── TeacherLogin.py           # Teacher login and dashboard
├── PrincipalLogin.py         # Principal login and management
├── PrincipalAdmin.py         # Principal administrative tools
├── TeacherAdmin.py           # Teacher administrative tools
├── SchoolRegistration.py     # School registration module
├── shop.py                   # Shop interface and product purchases
├── ProductDetail.py          # Product details and information
├── profile.py                # User profile management
├── SettingsWindow.py         # Application settings
├── minor.db                  # SQLite database (auto-created)
└── README.md                 # This file
```

## Requirements

- Python 3.8 or higher
- PyQt6 - GUI framework
- sqlite3 - Database (included with Python)
- bcrypt - Password hashing
- python-dotenv - Environment variable management (optional)
- twilio - SMS notifications (optional)

## Installation

1. **Clone or download the repository**
   ```bash
   cd Minor-Project-PC-App
   ```

2. **Install dependencies**
   ```bash
   pip install PyQt6 bcrypt python-dotenv twilio
   ```

3. **Set up environment variables (optional)**
   
   Create a `.env` file in the project root for optional features:
   ```
   TWILIO_ACCOUNT_SID=your_account_sid
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_PHONE_NUMBER=your_phone_number
   ```

## Running the Application

Start the main application:
```bash
python app.py
```

This will launch the main leaderboard window with navigation to other modules.

## Main Components

### Authentication System
- User registration and login
- Password hashing with bcrypt
- Support for multiple hash algorithms (bcrypt, MD5, SHA-256)
- Email and SMS verification (optional)
- Role-based access control (Student, Teacher, Principal)

### Database
- SQLite database with automatic table creation
- Tables for users, teachers, principals, schools, and products
- Secure password storage with automatic rehashing

### GUI Components
- Modern PyQt6 interface
- Responsive leaderboard with sortable columns
- Modal dialogs for user interactions
- Styled buttons and layouts

## Security Features

- Passwords hashed with bcrypt
- Support for legacy password formats with automatic rehashing
- Environment variable support for sensitive data
- Role-based access control
- Email/SMS verification options

## Usage Notes

- The database file `minor.db` is created automatically on first run
- Ensure all Python files are in the same directory for imports to work
- Environment variables are loaded from `.env` file if available
- The application gracefully handles missing optional dependencies (Twilio, python-dotenv)

## Troubleshooting

**ImportError for optional modules**: If you see warnings about missing modules like python-dotenv or twilio, you can still run the app. Install them only if you need those features.

**Database Issues**: Delete `minor.db` to reset the database and recreate tables on next run.

**GUI Issues**: Ensure you have a compatible display and PyQt6 is properly installed.

## Future Enhancements

- Cloud database support
- Mobile app integration
- Advanced reporting and analytics
- Payment gateway integration
- Real-time notifications

## License

This project is part of a school management system initiative.

## Support

For issues or questions, please check the code comments or review individual module documentation.
