import asyncio
import weakref
from src.utils.inspect import accept_kwargs


class Signal:
    def __init__(self):
        self.receivers = weakref.WeakSet()

    def connect(self, receiver_func):
        if receiver_func not in self.receivers:
            self.receivers.add(receiver_func)

    def disconnect(self, receiver_func):
        self.receivers.remove(receiver_func)

    async def send(self, data, **kwargs):
        for receiver_func in self.receivers:
            result = await receiver_func(data=data, **kwargs)
        return


class SignalManager:
    def __init__(self, event):
        self.signals = {}
        self.event = event

    def get_signal(self, signal_name):
        if signal_name not in self.signals:
            self.signals[signal_name] = Signal()
        return self.signals[signal_name]

    async def send(self, sender, **kwargs):
        sid = f"{hex(id(self.event))}_{hex(id(sender))}"
        signal = self.get_signal(sid)
        return await signal.send(**kwargs)


def receiver(event, sender, context=None):
    sid = f"{hex(id(event.event))}_{hex(id(sender))}"

    def decorator(func):
        if not accept_kwargs(func):
            raise TypeError("Receiver function must accept kwargs.")
        if not asyncio.iscoroutinefunction(func):
            raise TypeError("Receiver function must be an async function.")

        async def wrapper(**kwargs):
            result = await func(sender=sender, **kwargs)
            return result

        signal = event.get_signal(sid)
        signal.connect(wrapper)
        return wrapper

    return decorator


# PRE_INIT = SignalManager()
# POST_INIT = SignalManager()
# PRE_SAVE = SignalManager()
# POST_SAVE = SignalManager()

PRE_CREATE = SignalManager("pre_create")
POST_CREATE = SignalManager("post_create")
PRE_UPDATE = SignalManager("pre_update")
POST_UPDATE = SignalManager("post_update")
PRE_DELETE = SignalManager("pre_delete")
POST_DELETE = SignalManager("post_delete")
