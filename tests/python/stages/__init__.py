"""Import all stage modules to populate lzt_tests.registry.STAGES in pipeline order."""

from lzt_tests.stages import generators  # noqa: F401
from lzt_tests.stages import simulation  # noqa: F401
from lzt_tests.stages import digitization  # noqa: F401
from lzt_tests.stages import reconstruction  # noqa: F401
from lzt_tests.stages import persistence  # noqa: F401
