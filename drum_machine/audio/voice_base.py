from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class Voice(ABC):
    @property
    @abstractmethod
    def finished(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def render(self, frames: int) -> np.ndarray:
        raise NotImplementedError
