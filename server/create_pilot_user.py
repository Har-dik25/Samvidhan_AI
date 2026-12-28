"""Interactive administrator tool for private deployments with registration closed."""
from getpass import getpass

import auth_db


def main():
    auth_db.init_db()
    name = input("New username: ").strip()
    if not 1 <= len(name) <= 254:
        raise SystemExit("Enter a username up to 254 characters.")
    password = getpass("New password: ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords differ.")
    if not auth_db.create_user(name, password):
        raise SystemExit("Username unavailable or password does not meet requirements.")
    print("Account created.")


if __name__ == "__main__":
    main()
