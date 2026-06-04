import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from config.env import HardwareDrawingConfig


@dataclass(frozen=True)
class HardwareDrawingPart:
    part_id: str
    item_name: str
    part_category: str
    catalog_types: list[str]
    additional_codes: list[str]
    source_file: str


class HardwareDrawingService:
    HARDWARE_DRAWING_TOTAL_DIR: ClassVar[Path] = Path(HardwareDrawingConfig.hardware_drawing_total_dir)
    QUOTATION_DB_DIR: ClassVar[Path] = HARDWARE_DRAWING_TOTAL_DIR / "报价数据库"
    MAX_RESULTS: ClassVar[int] = 20
    EXCLUDE_KEYWORDS: ClassVar[tuple[str, ...]] = ("负载图",)

    _loaded_root: ClassVar[Path | None] = None
    _parts: ClassVar[dict[str, HardwareDrawingPart]] = {}
    _catalog_index: ClassVar[dict[str, set[str]]] = {}
    _name_parts: ClassVar[list[HardwareDrawingPart]] = []

    @classmethod
    def ensure_loaded(cls) -> None:
        root = cls.QUOTATION_DB_DIR.resolve()
        if cls._loaded_root == root:
            return

        parts: dict[str, HardwareDrawingPart] = {}
        catalog_index: dict[str, set[str]] = {}
        name_parts: list[HardwareDrawingPart] = []

        if root.exists():
            for json_file in sorted(root.glob("*/output_json/*.json")):
                part = cls._load_part(json_file)
                if part is None:
                    continue
                if cls._is_excluded_part(part):
                    continue
                parts[part.part_id] = part
                name_parts.append(part)
                for catalog in part.catalog_types:
                    for key in cls._catalog_keys(catalog):
                        catalog_index.setdefault(key, set()).add(part.part_id)

        cls._loaded_root = root
        cls._parts = parts
        cls._catalog_index = catalog_index
        cls._name_parts = name_parts

    @classmethod
    def search_misumi_drawing(cls, item_name: str = "", specification: str = "") -> dict | None:
        cls.ensure_loaded()
        seen: set[str] = set()
        results: list[dict] = []

        spec = cls._normalize_text(specification)
        if spec:
            prefix = cls._extract_catalog_prefix(spec)
            exact_parts = cls._query_by_catalog_candidates(cls._build_spec_candidates(spec))
            exact_parts.sort(key=lambda part: (0 if prefix and prefix in part.item_name.upper() else 1, part.part_id))
            cls._append_results(results, seen, exact_parts)

        if len(results) < cls.MAX_RESULTS and spec:
            prefix = cls._extract_catalog_prefix(spec)
            if prefix:
                cls._append_results(results, seen, cls._query_by_catalog_candidates([prefix]))

        if len(results) < cls.MAX_RESULTS and item_name:
            name_keyword = cls._clean_item_name_for_search(item_name)
            if len(name_keyword) >= 2:
                cls._append_results(results, seen, cls._query_by_name(name_keyword))

        for result in results:
            if result.get("pdf_path"):
                return result
        return None

    @classmethod
    def resolve_misumi_drawing_file(cls, category: str, file_name: str) -> Path | None:
        safe_name = Path(file_name or "").name
        safe_category = Path(category or "").name
        if not safe_name or not safe_category or safe_name != file_name or safe_category != category:
            return None
        if cls._is_excluded_file_name(safe_name):
            return None

        root = cls.QUOTATION_DB_DIR.resolve()
        cls.ensure_loaded()
        if cls._is_excluded_resolved_file(safe_category, safe_name):
            return None
        candidates = [
            root / safe_category / "output_pdf" / safe_name,
            root / safe_category / safe_name,
        ]
        for candidate in candidates:
            file_path = candidate.resolve()
            try:
                file_path.relative_to(root)
            except ValueError:
                continue
            if file_path.is_file() and file_path.suffix.lower() == ".pdf" and not cls._is_excluded_file_name(file_path.name):
                return file_path
        return None

    @classmethod
    def _load_part(cls, json_file: Path) -> HardwareDrawingPart | None:
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            return None

        item_name = cls._normalize_text(data.get("item_name"))
        category = json_file.parents[1].name
        if not item_name or not category:
            return None

        return HardwareDrawingPart(
            part_id=f"{category}_{item_name}",
            item_name=item_name,
            part_category=category,
            catalog_types=[cls._normalize_text(item) for item in data.get("catalog_types", []) if cls._normalize_text(item)],
            additional_codes=[
                cls._normalize_text(item) for item in data.get("additional_codes", []) if cls._normalize_text(item)
            ],
            source_file=cls._normalize_text(data.get("source_file")),
        )

    @classmethod
    def _append_results(cls, results: list[dict], seen: set[str], parts: list[HardwareDrawingPart]) -> None:
        for part in parts:
            if part.part_id in seen:
                continue
            seen.add(part.part_id)
            results.append(cls._to_result(part))
            if len(results) >= cls.MAX_RESULTS:
                break

    @classmethod
    def _query_by_catalog_candidates(cls, candidates: list[str]) -> list[HardwareDrawingPart]:
        ids: set[str] = set()
        for candidate in candidates:
            for key in cls._catalog_keys(candidate):
                ids.update(cls._catalog_index.get(key, set()))
        return [cls._parts[part_id] for part_id in ids if part_id in cls._parts]

    @classmethod
    def _query_by_name(cls, keyword: str) -> list[HardwareDrawingPart]:
        normalized_keyword = cls._normalize_name_key(keyword)
        if not normalized_keyword:
            return []
        return [
            part
            for part in cls._name_parts
            if normalized_keyword in cls._normalize_name_key(part.item_name)
        ]

    @classmethod
    def _to_result(cls, part: HardwareDrawingPart) -> dict:
        pdf_path = cls._resolve_part_pdf_path(part)
        return {
            "part_id": part.part_id,
            "category": part.part_category,
            "item_name": part.item_name,
            "catalog_types": part.catalog_types,
            "source_file": part.source_file,
            "pdf_path": str(pdf_path) if pdf_path else "",
            "pdf_file_name": pdf_path.name if pdf_path else "",
        }

    @classmethod
    def _resolve_part_pdf_path(cls, part: HardwareDrawingPart) -> Path | None:
        root = cls.QUOTATION_DB_DIR.resolve()
        category_dir = root / part.part_category
        candidates = [
            category_dir / "output_pdf" / f"{part.item_name}.pdf",
        ]
        if part.source_file:
            candidates.append(category_dir / "output_pdf" / part.source_file)
        candidates.append(category_dir / f"{part.part_category}.pdf")
        if part.source_file:
            candidates.append(category_dir / part.source_file)

        for candidate in candidates:
            file_path = candidate.resolve()
            try:
                file_path.relative_to(root)
            except ValueError:
                continue
            if file_path.is_file() and not cls._is_excluded_file_name(file_path.name):
                return file_path
        return None

    @classmethod
    def _is_excluded_part(cls, part: HardwareDrawingPart) -> bool:
        values = [part.item_name, part.source_file, *part.catalog_types, *part.additional_codes]
        return any(cls._is_excluded_file_name(value) for value in values)

    @classmethod
    def _is_excluded_resolved_file(cls, category: str, file_name: str) -> bool:
        expected_names = {cls._normalize_text(file_name)}
        for part in cls._parts.values():
            if part.part_category != category:
                continue
            if f"{part.item_name}.pdf" in expected_names or part.source_file in expected_names:
                if cls._is_excluded_part(part):
                    return True
        return False

    @classmethod
    def _is_excluded_file_name(cls, value: str) -> bool:
        text = cls._normalize_text(value)
        return any(keyword in text for keyword in cls.EXCLUDE_KEYWORDS)

    @classmethod
    def _build_spec_candidates(cls, spec: str) -> list[str]:
        normalized = cls._normalize_text(spec)
        compact = re.sub(r"\s+", "", normalized)
        spaced = re.sub(r"^([A-Za-z]+)(\d)", r"\1 \2", compact)
        candidates = [normalized, compact, spaced]
        return [candidate for index, candidate in enumerate(candidates) if candidate and candidate not in candidates[:index]]

    @classmethod
    def _catalog_keys(cls, value: str) -> set[str]:
        normalized = cls._normalize_catalog_key(value)
        keys = {normalized}
        compact = normalized.replace(" ", "")
        if compact:
            keys.add(compact)
        return {key for key in keys if key}

    @classmethod
    def _normalize_catalog_key(cls, value: str) -> str:
        normalized = cls._normalize_text(value).upper()
        normalized = normalized.replace("－", "-").replace("—", "-").replace("–", "-").replace("_", "-")
        normalized = re.sub(r"\s+", " ", normalized)
        normalized = re.sub(r"\s*-\s*", "-", normalized)
        normalized = re.sub(r"^([A-Z]+)(\d)", r"\1 \2", normalized)
        return normalized.strip()

    @classmethod
    def _extract_catalog_prefix(cls, spec: str) -> str:
        match = re.match(r"\s*([A-Za-z]+)", spec or "")
        return match.group(1).upper() if match else ""

    @classmethod
    def _clean_item_name_for_search(cls, item_name: str) -> str:
        text = cls._normalize_text(item_name)
        return re.sub(r"^(黄色|红色|蓝色|绿色|棕色|黑色|白色)", "", text).strip()

    @classmethod
    def _normalize_name_key(cls, value: str) -> str:
        return re.sub(r"\s+", "", cls._normalize_text(value)).upper()

    @classmethod
    def _normalize_text(cls, value) -> str:
        return str(value or "").strip()
