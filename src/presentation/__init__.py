"""
Presentation Layer Package.
Exposes the CLI entry point while keeping UI decoupled from SQL/Persistence.
"""
from .main_menu import ConsoleApplication, start_application

__all__ = ["ConsoleApplication", "start_application"]
