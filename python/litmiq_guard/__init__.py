"""Check the Litmiq grade of an MCP server's public repository before an agent connects to it."""
from .core import (GRADES, Grade, GuardError, LitmiqUnavailable, UnsafeServerError, arequire_grade, evaluate, get_grade,
                   grade_summary, require_grade, safe_servers)

__version__ = "1.0.0"
__all__ = ["GRADES", "Grade", "GuardError", "LitmiqUnavailable", "UnsafeServerError", "arequire_grade", "evaluate", "get_grade",
           "grade_summary", "require_grade", "safe_servers"]
