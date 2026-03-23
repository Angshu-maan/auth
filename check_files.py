import os
import sys

required_files = [
    "app/__init__.py",
    "app/main.py",
    "app/config.py",
    "app/models.py",
    "app/schemas.py",
    "app/database.py",
    "app/auth/__init__.py",
    "app/auth/jwt_handler.py",
    "app/auth/otp_handler.py",
    "app/auth/dependencies.py",
    "app/routers/__init__.py",
    "app/routers/auth.py",
    "app/routers/user.py",
    "app/utils/__init__.py",
    "app/utils/security.py",
    ".env",
]

print("Checking project files...")
missing_files = []

for file in required_files:
    if not os.path.exists(file):
        missing_files.append(file)
        print(f"❌ Missing: {file}")
    else:
        print(f"✓ Found: {file}")

if missing_files:
    print(f"\n❌ Missing {len(missing_files)} files. Please create them.")
    sys.exit(1)
else:
    print("\n✓ All required files found!")
    print("\nYou can now start the server with:")
    print("uvicorn app.main:app --reload")