import click
import functools
import threading


def get_label(label_type):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(self, message, label=None, **kwargs):
            if isinstance(label, bool):
                label_to_use = f"{self.default_label[label_type]}" if label else ""
            else:
                label_to_use = f"{label}" if label else self.default_label[label_type]
            return func(self, message=message, label=label_to_use, **kwargs)

        return wrapper

    return decorator


class Logger:
    default_label = {"error": "✗ ", "warning": "⚠ ", "info": "ℹ ", "success": "✓ "}

    def label(self, show_label, label):
        if isinstance(label, bool) and label:
            label = f"{Label}: "

    @get_label("error")
    def error(self, message, label="Error"):
        click.echo(click.style(f"{label}{message}", fg="red"))

    @get_label("warning")
    def warning(self, message, label="Warning"):
        click.echo(click.style(f"{label}{message}", fg="yellow"))

    @get_label("info")
    def info(self, message, label="Info"):
        click.echo(click.style(f"{label}{message}", fg="white"))

    @get_label("success")
    def success(self, message, label="Success"):
        click.echo(click.style(f"{label}{message}", fg="green"))


logger = Logger()

from contextlib import contextmanager
import time


@contextmanager
def loading_animation(message):
    spinner_stop_event = threading.Event()
    spinner_thread = threading.Thread(
        target=spinner_animation,
        args=(
            message,
            spinner_stop_event,
        ),
        daemon=True,
    )
    spinner_thread.start()

    try:
        yield
    finally:
        spinner_stop_event.set()
        spinner_thread.join()


def spinner_animation(message, spinner_stop_event):
    # symbols = ["⣾", "⣷", "⣯", "⣟", "⡿", "⢿", "⣻", "⣽"]
    symbols = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    # symbols = ['⠄', '⠆', '⠇', '⠋', '⠙', '⠸', '⠰', '⠠', '⠰', '⠸', '⠙', '⠋', '⠇', '⠆']
    i = 0
    while not spinner_stop_event.is_set():
        print(f"\r\033[K%s {message}" % symbols[i], end="", flush=True)
        i = (i + 1) % len(symbols)
        time.sleep(0.1)
