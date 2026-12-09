"""Config's versioned, demonstration-derived simulator benchmark interface."""
__version__ = "0.1.0"
from .registry import environments, register

def make(env_id, *, version='0.1.0', **kwargs):
    from .registry import resolve
    import importlib
    root,spec=resolve(env_id,version)
    module,cls=spec['runtime'].split(':')
    return getattr(importlib.import_module(module),cls)(root,spec,**kwargs)
