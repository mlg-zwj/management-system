"""生产进度：状态与百分比一致性规则"""


def normalize_part_progress(status: str | None, progress_pct: int | None) -> tuple[str, int]:
    s = status or 'pending'
    p = max(0, min(100, int(progress_pct or 0)))

    if s == 'pending':
        if p >= 100:
            return 'completed', 100
        if p > 0:
            return 'in_progress', p
        return 'pending', 0
    if s == 'completed':
        return 'completed', 100
    if p >= 100:
        return 'completed', 100
    if p <= 0:
        return 'in_progress', 1
    return 'in_progress', p
