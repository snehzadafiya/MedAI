"""Explicit local administrator bootstrap. No public role assignment."""

import asyncio
from getpass import getpass

from sqlalchemy import select

from app.core.security import hasher
from app.db.session import Session, engine
from app.models import User
from app.schemas import Register


async def main():
    name = input("Full name: ")
    email = input("Email: ")
    data = Register(
        full_name=name, email=email, password=getpass("New password (10+ characters): ")
    )
    async with Session() as s:
        if await s.scalar(select(User).where(User.email == data.email.lower())):
            raise SystemExit(
                "Account exists. Use another email or manage roles as a signed-in administrator."
            )
        s.add(
            User(
                full_name=data.full_name,
                email=data.email.lower(),
                password_hash=hasher.hash(data.password),
                role="admin",
            )
        )
        await s.commit()
    await engine.dispose()
    print("Administrator created.")


if __name__ == "__main__":
    asyncio.run(main())
