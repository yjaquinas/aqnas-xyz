"""Jinja2 template engine configuration."""

import os
import pathlib

from fastapi.templating import Jinja2Templates

BASE_DIR = pathlib.Path(__file__).resolve().parent

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

_static_dir = BASE_DIR / "static"
_style_path = _static_dir / "style.css"

if _style_path.exists():
    _style_mtime = str(int(os.path.getmtime(_style_path)))
else:
    _style_mtime = "0"

templates.env.globals["style_version"] = _style_mtime
