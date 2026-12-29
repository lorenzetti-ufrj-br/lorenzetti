"""
JobFlags module.

Provides the base JobFlags dataclass used across Lorenzetti for unified,
typed, and serializable configuration and steering flags.
"""

from dataclasses import dataclass, fields, field, MISSING
from enum import Enum
from typing import Dict, Any, Type, TypeVar
import json

__all__ = ["JobFlags", "ConfigFlags"]

T = TypeVar("T", bound="JobFlags")


def _field_default(f) -> Any:
    """Returns the declared default value or invokes default_factory for a dataclass field."""
    if f.default is not MISSING:
        return f.default
    if f.default_factory is not MISSING:
        return f.default_factory()
    return None


def _json_safe(value: Any) -> Any:
    """Normalizes Enum and nested values for JSON serialization."""
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


class _ConfigFlagsRegistry:
    """
    Central registry holding live references to every imported JobFlags subclass.

    Because each attribute points to the actual flag class:
        ConfigFlags.CaloFlags is CaloFlags  -> True
    mutating `CaloFlags.DoCrossTalk = True` or `ConfigFlags.CaloFlags.DoCrossTalk = True`
    updates the exact same class attribute.
    """

    def __init__(self) -> None:
        self._registry: Dict[str, Type["JobFlags"]] = {}

    def register(self, cls: Type["JobFlags"]) -> None:
        """Registers a JobFlags subclass by its class name."""
        self._registry[cls.__name__] = cls

    def __getattr__(self, name: str) -> Type["JobFlags"]:
        registry = self.__dict__.get("_registry", {})
        if name in registry:
            return registry[name]
        raise AttributeError(
            f"ConfigFlags has no registered flag class '{name}'. "
            f"Registered: {sorted(registry.keys())}"
        )

    def registered(self) -> Dict[str, Type["JobFlags"]]:
        """Returns a shallow copy of the {name: cls} registry."""
        return dict(self._registry)

    def to_dict(self) -> Dict[str, Dict[str, Any]]:
        """Exports all registered flag classes as a JSON-serializable nested dict."""
        return {
            name: _json_safe(cls.to_dict())
            for name, cls in sorted(self._registry.items())
        }

    def to_json(self, indent: int = 2) -> str:
        """Serializes all registered flags to a formatted JSON string."""
        return json.dumps(self.to_dict(), indent=indent, default=str)

    def from_dict(self, data: Dict[str, Dict[str, Any]]) -> None:
        """Restores class-level attributes on registered flag classes from a nested dict."""
        for name, values in data.items():
            cls = self._registry.get(name)
            if cls is None or not isinstance(values, dict):
                continue
            valid_keys = {f.name for f in fields(cls)}
            for k, v in values.items():
                if k in valid_keys:
                    setattr(cls, k, v)

    def reset_all(self) -> None:
        """Resets all registered flag classes back to their declared defaults."""
        for cls in self._registry.values():
            cls.reset()

    def __repr__(self) -> str:
        names = ", ".join(sorted(self._registry.keys()))
        return f"ConfigFlags([{names}])"


ConfigFlags = _ConfigFlagsRegistry()


@dataclass
class JobFlags:
    """
    Base configuration dataclass for Lorenzetti steering flags.

    Features:
    - Auto-registers every subclass in the global `ConfigFlags` registry.
    - Supports class-level steering (e.g. via --pre-init "Flags.Param = value").
    - Supports explicit instance creation (e.g. flags = Flags(Param=value)).
    - Provides dictionary and JSON export/import for --job-file.
    - Provides reset() to restore default values between test/job runs.
    """

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        ConfigFlags.register(cls)

    def __init__(self, **kwargs):
        for f in fields(self):
            if f.name in kwargs:
                val = kwargs[f.name]
            elif hasattr(self.__class__, f.name):
                val = getattr(self.__class__, f.name)
            else:
                val = _field_default(f)
            setattr(self, f.name, val)

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Returns the current flag values as a dictionary."""
        return {
            f.name: getattr(cls, f.name) if hasattr(cls, f.name) else _field_default(f)
            for f in fields(cls)
        }

    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """Instantiates a flags object from a dictionary, ignoring unknown keys."""
        valid_keys = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)

    @classmethod
    def reset(cls) -> None:
        """Resets all class-level attributes to their declared dataclass defaults."""
        for f in fields(cls):
            if f.default is not MISSING or f.default_factory is not MISSING:
                setattr(cls, f.name, _field_default(f))

    @classmethod
    def to_json(cls, indent: int = 2) -> str:
        """Serializes flags to a formatted JSON string."""
        return json.dumps(cls.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, json_str: str) -> None:
        """Updates class-level attributes from a JSON string."""
        data = json.loads(json_str)
        valid_keys = {f.name for f in fields(cls)}
        for k, v in data.items():
            if k in valid_keys:
                setattr(cls, k, v)

    def __repr__(self) -> str:
        cls_name = self.__class__.__name__
        items = [f"{f.name}={getattr(self, f.name)!r}" for f in fields(self)]
        return f"{cls_name}({', '.join(items)})"
