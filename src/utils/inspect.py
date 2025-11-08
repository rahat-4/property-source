import inspect


def accept_kwargs(func):
    if not callable(func):
        raise TypeError(f"{func} was not callable.")
    sig = inspect.signature(func)
    params = sig.parameters.values()
    return any([True for p in params if p.kind == p.VAR_KEYWORD])
