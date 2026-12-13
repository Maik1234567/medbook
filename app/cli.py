"""Management commands:  flask --app run <command>"""
from __future__ import annotations

import click
from flask import Flask, current_app


def register_cli(app: Flask) -> None:

    @app.cli.command("init-db")
    @click.option("--reset", is_flag=True, help="Drop all tables before creating them")
    def init_db(reset: bool) -> None:
        """Create the database tables."""
        c = current_app.extensions["container"]
        if reset:
            c.db.drop_all()
        c.db.init_schema()
        click.echo(f"Database initialized: {c.db.path}")

    @app.cli.command("seed")
    @click.option("--reset/--no-reset", default=True, help="Clear the database before seeding")
    def seed_cmd(reset: bool) -> None:
        """Fill the database with demo data."""
        from app.seed import DEMO_PASSWORDS, seed
        c = current_app.extensions["container"]
        if reset:
            c.db.drop_all()
            c.db.init_schema()
        elif c.users.get_by_email("admin@medbook.ua"):
            raise click.ClickException("Demo data already exists. Run with --reset to reseed.")
        stats = seed(c)
        click.echo(f"Done: {stats}")
        click.echo("Demo accounts:")
        click.echo(f"  admin          admin@medbook.ua        / {DEMO_PASSWORDS['admin']}")
        click.echo(f"  doctor         o.kovalenko@medbook.ua  / {DEMO_PASSWORDS['doctor']}")
        click.echo(f"  patient        patient@medbook.ua      / {DEMO_PASSWORDS['patient']}")

    @app.cli.command("send-reminders")
    def send_reminders() -> None:
        """Send appointment reminders (can be run from cron)."""
        sent = current_app.extensions["container"].reminders.send_due_reminders()
        click.echo(f"Reminders sent: {sent}")

    @app.cli.command("create-admin")
    @click.argument("email")
    @click.argument("password")
    @click.option("--name", default="Administrator")
    def create_admin(email: str, password: str, name: str) -> None:
        """Create an administrator account."""
        from app.domain.entities import Admin
        c = current_app.extensions["container"]
        if c.users.email_exists(email):
            raise click.ClickException("A user with this e-mail already exists")
        c.users.add(Admin(email=email, full_name=name, password_hash=c.hasher.hash(password),
                          created_at=c.clock.now()))
        click.echo(f"Administrator {email} created")
