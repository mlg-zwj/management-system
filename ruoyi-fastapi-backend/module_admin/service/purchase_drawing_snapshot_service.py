class PurchaseDrawingSnapshotService:
    """Parse design-upload drawing metadata stored on purchase detail remarks."""

    EMPTY_TOKENS = {'', '-', '无', '无图', '否', 'false', '0', 'none', 'no_drawing'}
    HAS_DRAWING_TOKENS = {'有图', 'true', '1', 'has_drawing', 'hasdrawing', 'has drawing'}

    @classmethod
    def build_snapshot(cls, source: object | dict | None) -> dict:
        if isinstance(source, dict):
            remark = source.get('detail_remark') or source.get('remark')
        else:
            remark = getattr(source, 'remark', None)
        return cls.parse_remark(remark)

    @classmethod
    def parse_remark(cls, remark: str | None) -> dict:
        raw_remark = str(remark or '').strip()
        drawing_flag = None
        drawing_source = None
        drawing_preview_url = None
        drawing_download_url = None
        drawing_file_name = None
        for item in cls._split_parts(raw_remark):
            key, value = cls._split_kv(item)
            if key in {'图纸', 'drawing', 'drawing_flag', 'drawingflag'}:
                drawing_flag = value
            elif key in {'图纸来源', 'drawing_source', 'drawingsource'}:
                drawing_source = value
            elif key in {'图纸预览', 'drawing_preview_url', 'drawingpreviewurl'}:
                drawing_preview_url = value
            elif key in {'图纸下载', 'drawing_download_url', 'drawingdownloadurl'}:
                drawing_download_url = value
            elif key in {'图纸文件', 'drawing_file_name', 'drawingfilename'}:
                drawing_file_name = value

        status, label = cls._status_from_flag(drawing_flag)
        return {
            'drawing_status': status,
            'drawing_status_label': label,
            'drawing_source': drawing_source,
            'drawing_preview_url': drawing_preview_url,
            'drawing_download_url': drawing_download_url,
            'drawing_file_name': drawing_file_name,
        }

    @classmethod
    def enrich_row(cls, row: dict, remark: str | None = None) -> dict:
        return {**row, **cls.parse_remark(remark if remark is not None else row.get('detail_remark') or row.get('remark'))}

    @classmethod
    def snapshot_map_by_request_detail_id(cls, source_details: dict[int, object]) -> dict[int, dict]:
        return {
            int(detail_id): cls.build_snapshot(detail)
            for detail_id, detail in source_details.items()
            if detail_id is not None
        }

    @staticmethod
    def _split_parts(value: str) -> list[str]:
        return [item.strip() for item in value.split('|') if item.strip()]

    @staticmethod
    def _split_kv(value: str) -> tuple[str, str | None]:
        for separator in (':', '：'):
            if separator in value:
                key, raw_value = value.split(separator, 1)
                return key.strip().lower(), raw_value.strip() or None
        return value.strip().lower(), None

    @classmethod
    def _status_from_flag(cls, flag: str | None) -> tuple[str, str]:
        normalized = str(flag or '').strip()
        lowered = normalized.lower()
        if lowered in cls.EMPTY_TOKENS:
            return 'no_drawing', '无图'
        if lowered in cls.HAS_DRAWING_TOKENS:
            return 'has_drawing', '有图'
        if normalized:
            return 'has_drawing', normalized
        return 'unknown', '未标记'
