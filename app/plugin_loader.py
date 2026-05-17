"""Dynamic plugin loader for modular monolith."""
import importlib
import pkgutil
from pathlib import Path
from fastapi import FastAPI
from app.logger import get_logger
from app.shared.constants import ModuleNames

logger = get_logger("plugin_loader")

MODULES_DIR = Path(__file__).parent / "modules"


def discover_modules() -> list[str]:
    """Return list of module package names under app/modules."""
    modules = []
    for _, name, ispkg in pkgutil.iter_modules([str(MODULES_DIR)]):
        if ispkg and name in {m.value for m in ModuleNames}:
            modules.append(name)
    logger.info(f"Discovered modules: {modules}")
    return modules


def load_module_fastapi(module_name: str, app: FastAPI) -> bool:
    """Load a module and register its FastAPI router."""
    try:
        mod = importlib.import_module(f"app.modules.{module_name}.plugin")
        if hasattr(mod, "register"):
            mod.register(app)
            logger.info(f"Registered FastAPI plugin: {module_name}")
            return True
    except Exception as exc:
        logger.warning(f"Failed to load FastAPI plugin {module_name}: {exc}")
    return False


def load_module_mcp(module_name: str, mcp) -> bool:
    """Load a module and register its MCP tools/resources/prompts."""
    try:
        mod = importlib.import_module(f"app.modules.{module_name}.plugin")
        if hasattr(mod, "register_mcp"):
            mod.register_mcp(mcp)
            logger.info(f"Registered MCP plugin: {module_name}")
            return True
    except Exception as exc:
        logger.warning(f"Failed to load MCP plugin {module_name}: {exc}")
    return False


def load_all_fastapi(app: FastAPI) -> list[str]:
    loaded = []
    for name in discover_modules():
        if load_module_fastapi(name, app):
            loaded.append(name)
    return loaded


def load_all_mcp(mcp) -> list[str]:
    loaded = []
    for name in discover_modules():
        if load_module_mcp(name, mcp):
            loaded.append(name)
    return loaded
