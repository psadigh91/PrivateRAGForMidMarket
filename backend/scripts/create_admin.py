"""Script to create an initial admin user."""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.user import User


async def create_admin_user(email: str, password: str, first_name: str = "Admin", last_name: str = "User"):
    """Create an admin user."""
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()

        if existing_user:
            print(f"User with email {email} already exists!")
            return

        # Create admin user
        admin = User(
            email=email,
            hashed_password=get_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            is_active=True,
            is_superuser=True,
        )

        session.add(admin)
        await session.commit()
        await session.refresh(admin)

        print(f"✅ Admin user created successfully!")
        print(f"   Email: {admin.email}")
        print(f"   ID: {admin.id}")
        print(f"   Superuser: {admin.is_superuser}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create an admin user")
    parser.add_argument("--email", required=True, help="Admin email")
    parser.add_argument("--password", required=True, help="Admin password")
    parser.add_argument("--first-name", default="Admin", help="First name")
    parser.add_argument("--last-name", default="User", help="Last name")

    args = parser.parse_args()

    asyncio.run(create_admin_user(
        email=args.email,
        password=args.password,
        first_name=args.first_name,
        last_name=args.last_name,
    ))
