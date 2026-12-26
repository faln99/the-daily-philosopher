"""Static route and model wiring checks for the v0.5.0 knowledge library."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_library_routes_are_registered_and_access_controlled():
    tree = ast.parse((ROOT / "app" / "__init__.py").read_text(encoding="utf-8"))
    route_map = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        rules = []
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
                if isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == "app":
                    if decorator.args and isinstance(decorator.args[0], ast.Constant):
                        rules.append(decorator.args[0].value)
        for rule in rules:
            route_map[rule] = node
    assert "/perpustakaan" in route_map
    for rule in (
        "/api/library/overview", "/api/library/compare", "/api/library/comparisons",
        "/api/library/original-text", "/api/library/collections",
        "/api/library/admin/curation", "/api/library/admin/relationships",
        "/api/library/admin/timeline",
    ):
        assert rule in route_map

    for rule in ("/api/library/admin/curation", "/api/library/admin/relationships", "/api/library/admin/timeline"):
        decorators = route_map[rule].decorator_list
        names = {d.id for d in decorators if isinstance(d, ast.Name)}
        assert "admin_required" in names


def test_v05_models_exist_and_are_imported():
    source = (ROOT / "app" / "models.py").read_text(encoding="utf-8")
    for class_name in (
        "IntellectualRelation", "IntellectualTimelineEvent", "ComparisonStudy",
        "OriginalTextExploration", "KnowledgeCollection", "KnowledgeCollectionItem",
    ):
        assert f"class {class_name}(db.Model):" in source
    app_source = (ROOT / "app" / "__init__.py").read_text(encoding="utf-8")
    for class_name in (
        "IntellectualRelation", "IntellectualTimelineEvent", "ComparisonStudy",
        "OriginalTextExploration", "KnowledgeCollection", "KnowledgeCollectionItem",
    ):
        assert class_name in app_source.split("from .models import", 1)[1].split("from .seed import", 1)[0]


def test_library_page_and_navigation_are_wired():
    template = (ROOT / "app" / "templates" / "library.html").read_text(encoding="utf-8")
    nav = (ROOT / "app" / "templates" / "base.html").read_text(encoding="utf-8")
    script = (ROOT / "app" / "static" / "library.js").read_text(encoding="utf-8")
    for feature_id in ("knowledge-map", "comparison", "timeline", "original-text", "collections", "library-admin"):
        assert f'id="{feature_id}"' in template
    assert "knowledge_library_page" in nav
    for endpoint in (
        "/api/library/overview", "/api/library/compare", "/api/library/original-text",
        "/api/library/collections", "/api/library/admin/curation",
    ):
        assert endpoint in script
