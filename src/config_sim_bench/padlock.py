"""Runtime entry point retained for published LGE padlock bundle manifests."""
from .environments.lge_demo_padlock import PadlockEnv, score

__all__ = ["PadlockEnv", "score"]
