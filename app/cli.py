"""Команди керування:  flask --app run <команда>"""
from __future__ import annotations

import click
from flask import Flask, current_app


def register_cli(app: Flask) -> None:

    @app.cli.command("init-db")
    @click.option("--reset", is_flag=True, help="Видалити всі таблиці перед створенням")
    def init_db(reset: bool) -> None:
        """Створити таблиці бази даних."""
        c = current_app.extensions["container"]
        if reset:
            c.db.drop_all()
        c.db.init_schema()
        click.echo(f"Базу даних ініціалізовано: {c.db.path}")

    @app.cli.command("seed")
    @click.option("--reset/--no-reset", default=True, help="Очистити БД перед заповненням")
    def seed_cmd(reset: bool) -> None:
        """Заповнити БД демонстраційними даними."""
        from app.seed import DEMO_PASSWORDS, seed
        c = current_app.extensions["container"]
        if reset:
            c.db.drop_all()
            c.db.init_schema()
        elif c.users.get_by_email("admin@medbook.ua"):
            raise click.ClickException("Демо-дані вже є. Запустіть з --reset, щоб перезаповнити.")
        stats = seed(c)
        click.echo(f"Готово: {stats}")
        click.echo("Демо-акаунти:")
        click.echo(f"  адміністратор  admin@medbook.ua        / {DEMO_PASSWORDS['admin']}")
        click.echo(f"  лікар          o.kovalenko@medbook.ua  / {DEMO_PASSWORDS['doctor']}")
        click.echo(f"  пацієнт        patient@medbook.ua      / {DEMO_PASSWORDS['patient']}")

    @app.cli.command("send-reminders")
    def send_reminders() -> None:
        """Надіслати нагадування про прийоми (можна запускати з cron)."""
        sent = current_app.extensions["container"].reminders.send_due_reminders()
        click.echo(f"Надіслано нагадувань: {sent}")

    @app.cli.command("create-admin")
    @click.argument("email")
    @click.argument("password")
    @click.option("--name", default="Адміністратор")
    def create_admin(email: str, password: str, name: str) -> None:
        """Створити обліковий запис адміністратора."""
        from app.domain.entities import Admin
        c = current_app.extensions["container"]
        if c.users.email_exists(email):
            raise click.ClickException("Користувач з таким e-mail уже існує")
        c.users.add(Admin(email=email, full_name=name, password_hash=c.hasher.hash(password),
                          created_at=c.clock.now()))
        click.echo(f"Адміністратора {email} створено")
