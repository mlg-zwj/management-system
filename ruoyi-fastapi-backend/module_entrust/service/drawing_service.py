"""
委外加工 — 图纸服务
查找图纸 → 数据库有直接取 → 没有则找原图 → 全量拆图 → 所有子图存库 → 返回匹配结果
"""
import io
import os
import re
import shutil
import subprocess
import tempfile
import logging
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import EntrustDrawing, EntrustProject, EntrustMold

logger = logging.getLogger(__name__)

# 子图保存根目录（绝对路径，指向 RuoYi-Vue3-FastAPI/uploads/part_drawings）
PART_DRAWINGS_DIR = str(Path(__file__).resolve().parent.parent.parent.parent / 'uploads' / 'part_drawings')
# 数据库中存储的相对路径前缀
PART_DRAWINGS_REL = 'uploads/part_drawings'
# 3D 图纸保存根目录
DRAWINGS_3D_DIR = str(Path(__file__).resolve().parent.parent.parent.parent / 'uploads' / '3D')
DRAWINGS_3D_REL = 'uploads/3D'
PREVIEW_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg'}
ATTACHED_ORDER_SPLIT_MARKER = '.attached_order_split_complete'


def latest_drawing_order():
    return (
        EntrustDrawing.is_latest.desc(),
        EntrustDrawing.version.desc(),
        EntrustDrawing.id.desc(),
    )


# ==================== 拆图引擎导入 ====================

try:
    from module_entrust.utils.chaitu_engine import find_latest_dwg_path, DWGConverter, Config
    from module_entrust.utils.dxf_split import split_dxf_file_with_output, EZDXF_AVAILABLE
    import ezdxf
    CAD_AVAILABLE = EZDXF_AVAILABLE
except Exception as e:
    CAD_AVAILABLE = False
    EZDXF_AVAILABLE = False
    ezdxf = None
    find_latest_dwg_path = None
    DWGConverter = None
    Config = None
    split_dxf_file_with_output = None
    logger.warning(f'[图纸模块] 拆图引擎加载失败，拆图功能不可用: {e}')


def _get_cad_config():
    """从系统配置获取 CAD 路径（定义在 LogSettings / .env）"""
    try:
        from config.env import LogConfig
        return LogConfig.cad_search_root, LogConfig.oda_file_converter_path
    except Exception:
        return 'D:\\', r'D:\ODAFileConverter_title 21.5.0\ODAFileConverter.exe'


# ==================== 参数规范化 ====================

def normalize_mold_code(raw: str) -> str:
    """规范化模具编号: M250247.P6-WUJIN → M250247-P6"""
    mc = raw.strip()
    m = re.match(r'(M\d{6})[.\-]?(P\d+)', mc, re.IGNORECASE)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = re.match(r'(M\d{6})', mc, re.IGNORECASE)
    return m.group(1) if m else mc


def normalize_part_code(mold_code: str, raw: str) -> str:
    """去掉零件编号中的模具号前缀"""
    parts = [s.strip() for s in re.split(r'[,，]+', raw) if s.strip()]
    cleaned = []
    for p in parts:
        result = re.sub(rf'^{re.escape(mold_code)}-', '', p, flags=re.IGNORECASE)
        if result == p:
            result = re.sub(r'^M\d{6}[.\-]?P\d+[.\-]', '', p, flags=re.IGNORECASE)
        cleaned.append(result)
    return ','.join(cleaned)


def _normalize_lookup_token(value: str) -> str:
    return re.sub(r'[^A-Z0-9]+', '', str(value or '').upper())


def _is_preview_image_path(path: str | None) -> bool:
    return Path(str(path or '')).suffix.lower() in PREVIEW_IMAGE_EXTENSIONS


def _iter_attached_order_preview_candidates(cad_root: str | None, mold_code: str, part_code: str) -> list[Path]:
    if not cad_root:
        return []
    root = Path(cad_root)
    if not root.exists() or not root.is_dir():
        return []

    mold_token = _normalize_lookup_token(mold_code)
    mold_base_match = re.search(r'M\d{6}', str(mold_code or '').upper())
    mold_base_token = _normalize_lookup_token(mold_base_match.group(0)) if mold_base_match else ''
    part_token = _normalize_lookup_token(part_code)
    if not part_token:
        return []

    matches: list[Path] = []
    for path in root.rglob('*'):
        if not path.is_file() or path.suffix.lower() not in PREVIEW_IMAGE_EXTENSIONS:
            continue
        stem_token = _normalize_lookup_token(path.stem)
        parent_token = _normalize_lookup_token(str(path.parent))
        location_token = stem_token + parent_token
        if part_token not in stem_token:
            continue
        if mold_token and mold_token not in location_token and mold_base_token not in location_token:
            continue
        matches.append(path)

    def score(path: Path) -> tuple:
        stem_token = _normalize_lookup_token(path.stem)
        return (
            stem_token == part_token,
            stem_token.startswith(part_token),
            path.stat().st_mtime,
            -len(str(path)),
        )

    matches.sort(key=score, reverse=True)
    return matches


def _has_attached_order_split_marker(cad_root: str | None, mold_code: str) -> bool:
    if not cad_root:
        return False
    root = Path(cad_root)
    if not root.exists() or not root.is_dir():
        return False

    mold_token = _normalize_lookup_token(mold_code)
    mold_base_match = re.search(r'M\d{6}', str(mold_code or '').upper())
    mold_base_token = _normalize_lookup_token(mold_base_match.group(0)) if mold_base_match else ''

    for path in root.rglob(ATTACHED_ORDER_SPLIT_MARKER):
        if not path.is_file():
            continue
        location_token = _normalize_lookup_token(str(path.parent))
        if mold_token and mold_token in location_token:
            return True
        if mold_base_token and mold_base_token in location_token:
            return True
    return False


def _split_attached_order_dwg_to_preview_images(cad_root: str, mold_code: str) -> list[Path]:
    if not CAD_AVAILABLE:
        logger.warning('[drawing lookup] attached-order split skipped, CAD engine unavailable')
        return []

    try:
        source_dwg = find_latest_dwg_path(mold_code, z_root=cad_root)
    except Exception as exc:
        logger.warning('[drawing lookup] attached-order source DWG not found: %s/%s (%s)', cad_root, mold_code, exc)
        return []

    if not source_dwg or not os.path.exists(source_dwg):
        return []

    source_path = Path(source_dwg)
    output_dir = source_path.with_name(f'{source_path.stem}_preview_images')
    output_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = tempfile.mkdtemp(prefix='attached_order_split_')
    try:
        config = Config()
        _, oda_path = _get_cad_config()
        config.oda_file_converter_path = oda_path
        converter = DWGConverter(config)

        dxf_path = os.path.join(temp_dir, 'source.dxf')
        logger.info('[drawing lookup] attached-order DWG -> DXF: %s', source_dwg)
        if not converter.convert_dwg_to_dxf(source_dwg, dxf_path):
            logger.warning('[drawing lookup] attached-order DWG -> DXF failed: %s', source_dwg)
            return []

        logger.info('[drawing lookup] attached-order split to preview dir: %s', output_dir)
        exported_dir = split_dxf_file_with_output(dxf_path, str(output_dir))
        if not exported_dir or not os.path.isdir(exported_dir):
            return []

        images = [
            path
            for path in Path(exported_dir).rglob('*')
            if path.is_file() and path.suffix.lower() in PREVIEW_IMAGE_EXTENSIONS
        ]
        if images:
            try:
                (Path(exported_dir) / ATTACHED_ORDER_SPLIT_MARKER).write_text(
                    f'{mold_code}\n{source_dwg}\n',
                    encoding='utf-8',
                )
            except Exception:
                logger.debug('[drawing lookup] write attached-order split marker failed', exc_info=True)
        return images
    except Exception as exc:
        logger.warning('[drawing lookup] attached-order split failed: %s/%s (%s)', mold_code, source_dwg, exc)
        return []
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


async def _register_existing_preview_image(
    db: AsyncSession,
    mold_code: str,
    part_code: str,
    preview_path: Path,
) -> EntrustDrawing:
    resolved_path = preview_path.resolve()
    file_name = preview_path.name
    file_size_kb = int(preview_path.stat().st_size / 1024) if preview_path.exists() else 0

    existing = (await db.execute(
        select(EntrustDrawing).where(
            EntrustDrawing.mold_code == mold_code,
            EntrustDrawing.part_code == part_code,
            EntrustDrawing.status == 'available',
        ).order_by(*latest_drawing_order())
    )).scalar_one_or_none()
    if existing:
        existing.file_name = file_name
        existing.file_path = str(resolved_path)
        existing.file_size_kb = file_size_kb
        existing.source_type = 'preview_image'
        existing.updated_at = datetime.now()
        await db.flush()
        return existing

    drawing = EntrustDrawing(
        mold_code=mold_code,
        part_code=part_code,
        file_name=file_name,
        file_path=str(resolved_path),
        file_size_kb=file_size_kb,
        version=1,
        is_latest=True,
        source_type='preview_image',
        split_at=datetime.now(),
        status='available',
        remark='hardware attached-order preview image',
    )
    db.add(drawing)
    await db.flush()
    return drawing


def find_and_copy_3d_prt(mold_code: str) -> Optional[str]:
    """
    根据 mold_code 在 D 盘原始图纸目录中查找 3D PRT 文件，
    找到则复制到 uploads/3D/ 目录，返回相对路径；未找到返回 None。

    路径规则：.../4.模具图/3D/ 下找文件名包含模具号的 .prt 文件，取最新日期的。
    """
    cad_root, _ = _get_cad_config()

    try:
        from module_entrust.utils.chaitu_engine import (
            extract_model_base, pick_year_dir, pick_month_dir, pick_model_dir,
        )
        model_base = extract_model_base(mold_code)
        z_root_path = Path(cad_root)
        year_dir = pick_year_dir(z_root_path, model_base)
        month_dir = pick_month_dir(year_dir, model_base)
        model_dir = pick_model_dir(month_dir, model_base)
    except Exception as e:
        logger.warning(f'[3D图纸] 定位模具目录失败 {mold_code}: {e}')
        return None

    # 定位 3D 子目录：.../4.模具图/3D/
    dir_3d = model_dir / '4.模具图' / '3D'
    if not dir_3d.exists():
        # 兜底：找包含"模具图"的目录，再找其下的 3D
        mold_candidates = [p for p in model_dir.rglob('*模具图') if p.is_dir()]
        if mold_candidates:
            mold_candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            dir_3d = mold_candidates[0] / '3D'
        if not dir_3d.exists():
            logger.info(f'[3D图纸] 3D目录不存在: {dir_3d}')
            return None

    # 规范化模具号：M250247.P6 → M250247-P6
    normalized_mc = re.sub(r'(M\d{6})[.]([Pp]\d+)', r'\1-\2', mold_code)

    # 查找文件名包含模具号的 .prt 文件
    prt_files = [p for p in dir_3d.glob(f'*{normalized_mc}*.prt') if p.is_file()]
    if not prt_files:
        logger.info(f'[3D图纸] 未找到匹配 {normalized_mc} 的 .prt 文件 (目录: {dir_3d})')
        return None

    # 多个匹配取最新日期（与2D逻辑一致）
    def _score(p):
        from module_entrust.utils.chaitu_engine import extract_date_from_name
        d = extract_date_from_name(p.name)
        mtime = p.stat().st_mtime
        return (d is not None, d or (0, 0, 0), mtime)

    prt_files.sort(key=_score, reverse=True)
    chosen = prt_files[0]

    # 复制到 uploads/3D/
    os.makedirs(DRAWINGS_3D_DIR, exist_ok=True)
    dest_name = f'{normalized_mc}.prt'
    dest_path = os.path.join(DRAWINGS_3D_DIR, dest_name)

    if not os.path.exists(dest_path):
        shutil.copyfile(str(chosen), dest_path)
        logger.info(f'[3D图纸] 复制: {chosen} → {dest_path}')
    else:
        logger.info(f'[3D图纸] 已存在: {dest_path}')

    return f'{DRAWINGS_3D_REL}/{dest_name}'


# ==================== 核心业务 ====================

async def lookup_drawings(
    db: AsyncSession,
    mold_code: str,
    part_codes_str: str,
    cad_root: str | None = None,
) -> List[dict]:
    """
    批量查找图纸（询价时调用）
    1. 查数据库有没有
    2. 没有 → 找原图拆图
    3. 返回每个零件的查找结果
    """
    mold_code = normalize_mold_code(mold_code)
    part_codes = [p.strip() for p in part_codes_str.split(',') if p.strip()]

    results = []
    for pc in part_codes:
        pc = normalize_part_code(mold_code, pc)
        result = await _lookup_single(db, mold_code, pc, cad_root=cad_root)
        results.append(result)

    return results


async def _lookup_single(db: AsyncSession, mold_code: str, part_code: str, cad_root: str | None = None) -> dict:
    """查找单个零件的图纸"""

    # Step1: 查数据库（取最新版）
    # 用前缀匹配：part_code 以 part_no 开头即匹配（如 part_no='A08' 匹配 'A08-M250082-P2'）
    stmt = select(EntrustDrawing).where(
        EntrustDrawing.mold_code == mold_code,
        EntrustDrawing.part_code.like(f'{part_code}%'),
        EntrustDrawing.status == 'available',
    ).order_by(*latest_drawing_order()).limit(1)
    row = (await db.execute(stmt)).scalar_one_or_none()

    missing_existing_file = False
    if row and not os.path.exists(_drawing_abs_path(row)):
        logger.warning(f'[图纸查找] 数据库记录存在但文件不存在，尝试重新拆图: {row.file_path}')
        missing_existing_file = True
        row = None

    if cad_root and row and not _is_preview_image_path(row.file_path):
        logger.info('[drawing lookup] attached-order mode ignores non-preview drawing path: %s', row.file_path)
        row = None

    if row:
        # 如果该模具的图纸记录还没有关联 3D 文件，尝试查找
        if not row.file_3d:
            file_3d_rel = find_and_copy_3d_prt(mold_code)
            if file_3d_rel:
                # 更新该模具所有可用图纸记录
                all_mold = (await db.execute(
                    select(EntrustDrawing).where(
                        EntrustDrawing.mold_code == mold_code,
                        EntrustDrawing.status == 'available',
                    )
                )).scalars().all()
                for d in all_mold:
                    d.file_3d = file_3d_rel
                await db.flush()
        return {
            'part_code': part_code,
            'found': True,
            'source': 'database',
            'download_url': f'/entrust/drawing/download/{row.id}',
            'file_path': row.file_path,
            'drawing_id': row.id,
            'file_3d': row.file_3d,
        }

    # Step2: 附图订购优先复用已生成的预览图片；首次未生成时触发一次 DWG 拆图。
    preview_candidates = _iter_attached_order_preview_candidates(cad_root, mold_code, part_code)
    if cad_root and not preview_candidates and not _has_attached_order_split_marker(cad_root, mold_code):
        _split_attached_order_dwg_to_preview_images(cad_root, mold_code)
        preview_candidates = _iter_attached_order_preview_candidates(cad_root, mold_code, part_code)

    if preview_candidates:
        drawing = await _register_existing_preview_image(db, mold_code, part_code, preview_candidates[0])
        logger.info(
            '[drawing lookup] reused attached-order preview image, skipped split: %s/%s -> %s',
            mold_code,
            part_code,
            preview_candidates[0],
        )
        return {
            'part_code': part_code,
            'found': True,
            'source': 'preview_image',
            'download_url': f'/entrust/drawing/download/{drawing.id}',
            'file_path': drawing.file_path,
            'drawing_id': drawing.id,
            'file_3d': drawing.file_3d,
        }

    if cad_root:
        return {
            'part_code': part_code,
            'found': False,
            'message': f'附图订购未找到可预览图片: {part_code}',
        }

    split_count = (await db.execute(
        select(func.count()).select_from(EntrustDrawing).where(
            EntrustDrawing.mold_code == mold_code,
            EntrustDrawing.status == 'available',
        )
    )).scalar()

    logger.info(
        '[drawing lookup] mold=%s part=%s step1_row=%s missing_file=%s split_count=%s -> %s',
        mold_code, part_code, row is not None, missing_existing_file, split_count,
        'skip_split' if (split_count > 0 and not missing_existing_file) else 'will_split',
    )

    if split_count > 0 and not missing_existing_file:
        # 已经拆过了，说明原图中确实没有这个零件
        return {
            'part_code': part_code,
            'found': False,
            'message': f'原图中未找到零件: {part_code}',
        }

    # Step3: 没拆过，执行全量拆图
    if not CAD_AVAILABLE:
        return {
            'part_code': part_code,
            'found': False,
            'message': '拆图引擎不可用',
        }

    try:
        default_cad_root, oda_path = _get_cad_config()
        source_dwg = find_latest_dwg_path(mold_code, z_root=cad_root or default_cad_root)
        if not source_dwg or not os.path.exists(source_dwg):
            return {
                'part_code': part_code,
                'found': False,
                'message': f'原图未找到: {mold_code}',
            }

        # 全量拆图，保存所有子图
        drawing = await _do_full_split(db, mold_code, part_code, source_dwg)
        if drawing:
            return {
                'part_code': part_code,
                'found': True,
                'source': 'auto_split',
                'download_url': f'/entrust/drawing/download/{drawing.id}',
                'file_path': drawing.file_path,
                'drawing_id': drawing.id,
                'file_3d': drawing.file_3d,
            }
        else:
            return {
                'part_code': part_code,
                'found': False,
                'message': f'拆图完成但未找到零件: {part_code}',
            }
    except Exception as e:
        logger.error(f'[图纸查找] 拆图异常: {e}', exc_info=True)
        return {
            'part_code': part_code,
            'found': False,
            'message': f'拆图异常: {str(e)}',
        }


async def _do_full_split(
    db: AsyncSession,
    mold_code: str,
    part_code: str,
    source_dwg: str,
) -> Optional[EntrustDrawing]:
    """
    全量拆图：从原图拆出所有子图，全部保存到磁盘 + 写入数据库。
    返回目标零件的 EntrustDrawing（未匹配到则返回 None）。
    """

    temp_dir = tempfile.mkdtemp(prefix='fullsplit_')

    try:
        # Step 1: DWG → DXF
        config = Config()
        _, oda_path = _get_cad_config()
        config.oda_file_converter_path = oda_path
        converter = DWGConverter(config)

        dxf_path = os.path.join(temp_dir, 'source.dxf')
        logger.info(f'[全量拆图] DWG → DXF: {source_dwg}')
        if not converter.convert_dwg_to_dxf(source_dwg, dxf_path):
            logger.error('[全量拆图] DWG → DXF 失败')
            return None

        # Step 2: 全量拆图（DXF → 所有子图 DXF）
        splits_dir = os.path.join(temp_dir, 'splits')
        logger.info(f'[全量拆图] 开始拆图，输出目录: {splits_dir}')
        exported_dir = split_dxf_file_with_output(dxf_path, splits_dir)

        if not exported_dir or not os.path.isdir(exported_dir):
            logger.warning(f'[全量拆图] 拆图输出为空: {mold_code}')
            return None

        dxf_files = [f for f in os.listdir(exported_dir) if f.lower().endswith('.dxf')]
        if not dxf_files:
            logger.warning(f'[全量拆图] 未拆出任何子图: {mold_code}')
            return None

        logger.info(f'[全量拆图] {mold_code} 拆出 {len(dxf_files)} 个子图')

        # Step 3: 批量 DXF → DWG（ODA 一次转换整个目录）
        dwg_output_dir = os.path.join(temp_dir, 'dwg_output')
        os.makedirs(dwg_output_dir, exist_ok=True)

        if os.path.exists(oda_path):
            try:
                logger.info('[全量拆图] 批量 DXF → DWG 转换...')
                from module_entrust.utils.chaitu_engine import _run_oda_converter_hidden
                _run_oda_converter_hidden(
                    oda_path,
                    [exported_dir, dwg_output_dir, 'ACAD2004', 'DWG', '0', '1'],
                    timeout=300,
                )
                logger.info('[全量拆图] DXF → DWG 转换完成')
            except Exception as e:
                logger.warning(f'[全量拆图] DXF → DWG 批量转换失败: {e}')

        # Step 4: 保存所有子图到持久目录 + 写入数据库
        save_dir = Path(PART_DRAWINGS_DIR) / mold_code
        save_dir.mkdir(parents=True, exist_ok=True)

        matched_drawing = None

        for dxf_file in dxf_files:
            part_name = os.path.splitext(dxf_file)[0]
            dxf_full = os.path.join(exported_dir, dxf_file)

            # 优先用 DWG，没有则用 DXF
            dwg_full = os.path.join(dwg_output_dir, f'{part_name}.dwg')
            if os.path.exists(dwg_full):
                src_file = dwg_full
                final_ext = '.dwg'
            else:
                src_file = dxf_full
                final_ext = '.dxf'

            file_name = f'{part_name}{final_ext}'
            save_path = save_dir / file_name

            # 跳过磁盘上已有的（避免覆盖）
            if not save_path.exists():
                shutil.copyfile(src_file, save_path)

            # 同时保留 DXF（供合并和预览使用，避免后续反向转换）
            dxf_save_path = save_dir / f'{part_name}.dxf'
            if not dxf_save_path.exists() and os.path.exists(dxf_full):
                shutil.copyfile(dxf_full, dxf_save_path)

            png_full = os.path.join(exported_dir, f'{part_name}.png')
            png_save_path = save_dir / f'{part_name}.png'
            if not png_save_path.exists() and os.path.exists(png_full):
                shutil.copyfile(png_full, png_save_path)

            file_size_kb = int(os.path.getsize(save_path) / 1024) if save_path.exists() else 0

            # 检查数据库是否已存在该零件
            existing = (await db.execute(
                select(EntrustDrawing).where(
                    EntrustDrawing.mold_code == mold_code,
                    EntrustDrawing.part_code == part_name,
                    EntrustDrawing.status == 'available',
                ).order_by(*latest_drawing_order())
            )).scalar_one_or_none()

            if existing:
                # 前缀匹配：拆图名以目标零件编号开头即为匹配
                if part_name.upper().startswith(part_code.upper()):
                    matched_drawing = existing
                continue

            # 写入数据库
            drawing = EntrustDrawing(
                mold_code=mold_code,
                part_code=part_name,
                file_name=file_name,
                file_path=f'{PART_DRAWINGS_REL}/{mold_code}/{file_name}',
                file_size_kb=file_size_kb,
                version=1,
                is_latest=True,
                source_type='auto_split',
                split_at=datetime.now(),
                status='available',
            )
            db.add(drawing)
            await db.flush()

            logger.info(f'[全量拆图] 保存: {mold_code}/{part_name} ({file_size_kb}KB)')

            # 前缀匹配：拆图名以目标零件编号开头即为匹配
            if part_name.upper().startswith(part_code.upper()):
                matched_drawing = drawing

        logger.info(f'[全量拆图] 完成: {mold_code}, 共 {len(dxf_files)} 个子图, '
                     f'目标 {part_code} → {"找到" if matched_drawing else "未找到"}')

        # Step 5: 查找 3D PRT 文件，写入该模具的所有图纸记录
        file_3d_rel = find_and_copy_3d_prt(mold_code)
        if file_3d_rel:
            # 更新该模具所有可用图纸记录的 file_3d 字段
            all_mold_drawings = (await db.execute(
                select(EntrustDrawing).where(
                    EntrustDrawing.mold_code == mold_code,
                    EntrustDrawing.status == 'available',
                )
            )).scalars().all()
            for d in all_mold_drawings:
                d.file_3d = file_3d_rel
            await db.flush()
            logger.info(f'[全量拆图] 3D图纸已关联: {mold_code} → {file_3d_rel}')
        return matched_drawing

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


# ==================== 图纸管理 ====================

async def resolve_project_mold_codes(db: AsyncSession, project_no: str) -> list[str]:
    """根据项目编号解析该项目下所有模具号（规范化）。"""
    project_no = (project_no or '').strip()
    if not project_no:
        return []

    project = (await db.execute(
        select(EntrustProject).where(EntrustProject.project_no == project_no)
    )).scalar_one_or_none()
    if not project:
        return []

    molds = (await db.execute(
        select(EntrustMold).where(EntrustMold.project_id == project.id)
    )).scalars().all()
    return list({normalize_mold_code(m.name or '') for m in molds if m.name})


def _apply_project_mold_filter(conditions: list, mold_codes: list[str]) -> bool:
    """将项目模具范围写入查询条件；无模具时返回 False。"""
    if not mold_codes:
        return False
    conditions.append(EntrustDrawing.mold_code.in_(mold_codes))
    return True


async def list_drawings(
    db: AsyncSession,
    mold_code: Optional[str] = None,
    part_code: Optional[str] = None,
    project_no: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list, int]:
    """图纸列表"""
    from sqlalchemy import func

    conditions = [EntrustDrawing.status == 'available']
    if project_no:
        project_molds = await resolve_project_mold_codes(db, project_no)
        if not _apply_project_mold_filter(conditions, project_molds):
            return [], 0
    if mold_code:
        conditions.append(EntrustDrawing.mold_code.ilike(f'%{mold_code.strip()}%'))
    if part_code:
        conditions.append(EntrustDrawing.part_code.ilike(f'%{part_code.strip()}%'))

    count_stmt = select(func.count()).select_from(EntrustDrawing).where(*conditions)
    total = (await db.execute(count_stmt)).scalar()

    stmt = (
        select(EntrustDrawing)
        .where(*conditions)
        .order_by(*latest_drawing_order())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()

    return rows, total


async def list_mold_codes(db: AsyncSession, project_no: Optional[str] = None) -> list[str]:
    """返回图纸库中可用模具编号；可按项目编号限定范围。"""
    conditions = [
        EntrustDrawing.status == 'available',
        EntrustDrawing.mold_code.isnot(None),
        EntrustDrawing.mold_code != '',
    ]
    if project_no:
        project_molds = await resolve_project_mold_codes(db, project_no)
        if not project_molds:
            return []
        conditions.append(EntrustDrawing.mold_code.in_(project_molds))

    stmt = (
        select(EntrustDrawing.mold_code)
        .where(*conditions)
        .distinct()
        .order_by(EntrustDrawing.mold_code)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [str(r).strip() for r in rows if r and str(r).strip()]


async def list_part_codes(
    db: AsyncSession,
    mold_code: Optional[str] = None,
    project_no: Optional[str] = None,
) -> list[str]:
    """返回图纸库中的零件编号；可按模具/项目筛选。"""
    conditions = [
        EntrustDrawing.status == 'available',
        EntrustDrawing.part_code.isnot(None),
        EntrustDrawing.part_code != '',
    ]
    if project_no:
        project_molds = await resolve_project_mold_codes(db, project_no)
        if not project_molds:
            return []
        conditions.append(EntrustDrawing.mold_code.in_(project_molds))
    if mold_code:
        conditions.append(EntrustDrawing.mold_code.ilike(f'%{mold_code.strip()}%'))

    stmt = (
        select(EntrustDrawing.part_code)
        .where(*conditions)
        .distinct()
        .order_by(EntrustDrawing.part_code)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [str(r).strip() for r in rows if r and str(r).strip()]


async def list_project_options(db: AsyncSession) -> list[dict]:
    """委外项目下拉：项目编号 + 名称。"""
    stmt = select(EntrustProject).order_by(EntrustProject.id.desc())
    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            'projectNo': p.project_no,
            'projectName': p.name,
            'drawingStatus': p.drawing_status,
        }
        for p in rows
    ]


async def list_drawings_for_processor(
    db: AsyncSession,
    user_id: int,
    mold_code: Optional[str] = None,
    part_code: Optional[str] = None,
    project_no: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list, int]:
    """加工方图纸列表：未填筛选时，仅展示其收到的询价单涉及模具的图纸"""
    if mold_code or part_code or project_no:
        return await list_drawings(
            db,
            mold_code=mold_code,
            part_code=part_code,
            project_no=project_no,
            page=page,
            page_size=page_size,
        )

    from module_entrust.entity.do.entrust_do import EntrustInvitation, EntrustOutsourceRequest
    from module_entrust.service.supplier_service import SupplierService

    supplier = await SupplierService.resolve_supplier_for_user(db, user_id)
    if not supplier:
        return [], 0

    scope_rows = (await db.execute(
        select(EntrustOutsourceRequest.scope_json)
        .join(EntrustInvitation, EntrustInvitation.request_id == EntrustOutsourceRequest.id)
        .where(EntrustInvitation.supplier_id == supplier.id)
    )).all()

    mold_codes: set[str] = set()
    for (scope_json,) in scope_rows:
        for item in (scope_json or []):
            if not isinstance(item, dict):
                continue
            mc = item.get('mold_code')
            if mc:
                mold_codes.add(normalize_mold_code(str(mc)))

    if not mold_codes:
        return [], 0

    conditions = [
        EntrustDrawing.status == 'available',
        EntrustDrawing.mold_code.in_(list(mold_codes)),
    ]
    if part_code:
        conditions.append(EntrustDrawing.part_code.ilike(f'%{part_code}%'))

    count_stmt = select(func.count()).select_from(EntrustDrawing).where(*conditions)
    total = (await db.execute(count_stmt)).scalar()

    stmt = (
        select(EntrustDrawing)
        .where(*conditions)
        .order_by(EntrustDrawing.mold_code, EntrustDrawing.part_code, *latest_drawing_order())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return rows, total


async def get_drawing_by_id(db: AsyncSession, drawing_id: int) -> Optional[EntrustDrawing]:
    """根据ID获取图纸"""
    stmt = select(EntrustDrawing).where(EntrustDrawing.id == drawing_id)
    return (await db.execute(stmt)).scalar_one_or_none()


def _drawing_abs_path(drawing: EntrustDrawing) -> str:
    """解析图纸在磁盘上的绝对路径"""
    rel_path = drawing.file_path or ''
    if os.path.isabs(rel_path):
        return rel_path
    if rel_path.startswith(PART_DRAWINGS_REL):
        rel_path = rel_path[len(PART_DRAWINGS_REL) + 1:]
    return os.path.join(PART_DRAWINGS_DIR, rel_path)


def _resolve_existing_drawing_file(drawing: EntrustDrawing) -> Optional[str]:
    """查找磁盘上已存在的图纸文件，兼容 dxf/dwg 互换"""
    candidates = []
    abs_path = _drawing_abs_path(drawing)
    candidates.append(abs_path)
    base, ext = os.path.splitext(abs_path)
    if ext.lower() == '.dxf':
        candidates.append(base + '.dwg')
    elif ext.lower() == '.dwg':
        candidates.append(base + '.dxf')
    else:
        candidates.extend([base + '.dxf', base + '.dwg'])

    seen: set[str] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        if os.path.isfile(path):
            return path
    return None


def _is_merged_drawing(drawing: EntrustDrawing) -> bool:
    return (drawing.part_code or '').strip().lower() == 'merged'


async def _regenerate_merged_drawing_file(db: AsyncSession, drawing: EntrustDrawing) -> Optional[str]:
    """合并图文件缺失时，按模具下全部最新子图重新生成"""
    mold_code = normalize_mold_code(drawing.mold_code or '')
    if not mold_code:
        return None

    stmt = (
        select(EntrustDrawing)
        .where(
            EntrustDrawing.mold_code == mold_code,
            EntrustDrawing.status == 'available',
            EntrustDrawing.is_latest.is_(True),
            func.lower(EntrustDrawing.part_code) != 'merged',
        )
        .order_by(EntrustDrawing.part_code)
    )
    sub_drawings = (await db.execute(stmt)).scalars().all()

    abs_paths: list[str] = []
    for sub in sub_drawings:
        if (sub.source_type or '').lower() == 'merged':
            continue
        path = _resolve_existing_drawing_file(sub)
        if path:
            abs_paths.append(path)

    if len(abs_paths) < 2:
        logger.warning('[合并图纸] %s 可合并子图不足 (%d)，无法重建', mold_code, len(abs_paths))
        return None

    _, oda_path = _get_cad_config()
    work_dir = tempfile.mkdtemp(prefix='merge_regen_')
    try:
        dxf_paths = _prepare_dxf_paths(abs_paths, oda_path, work_dir)
        if len(dxf_paths) < 2:
            logger.warning('[合并图纸] %s 可用 DXF 不足 (%d)，无法重建', mold_code, len(dxf_paths))
            return None

        merged_dir = os.path.join(PART_DRAWINGS_DIR, mold_code, 'merged')
        os.makedirs(merged_dir, exist_ok=True)
        merged_dxf = os.path.join(merged_dir, f'{mold_code}_merged.dxf')

        import asyncio
        result_path = await asyncio.to_thread(_merge_one_group, dxf_paths, merged_dxf)
        if not result_path or not os.path.isfile(result_path):
            return None

        rel_path = f'{PART_DRAWINGS_REL}/{mold_code}/merged/{mold_code}_merged.dxf'
        drawing.file_name = f'{mold_code}_merged.dxf'
        drawing.file_path = rel_path
        drawing.file_size_kb = int(os.path.getsize(result_path) / 1024)
        await db.flush()
        logger.info('[合并图纸] 已重建 %s → %s', mold_code, result_path)
        return result_path
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


async def ensure_drawing_file(db: AsyncSession, drawing: EntrustDrawing) -> tuple[Optional[str], str]:
    """确保图纸文件存在；合并图缺失时尝试自动重建"""
    path = _resolve_existing_drawing_file(drawing)
    if path:
        return path, ''

    if _is_merged_drawing(drawing):
        path = await _regenerate_merged_drawing_file(db, drawing)
        if path:
            return path, ''

    return None, '图纸文件不存在'


def _dxf_has_content(path: str) -> bool:
    """判断 DXF 是否非空且可被解析（ASCII 或二进制）"""
    try:
        size = os.path.getsize(path)
        if size < 64:
            return False
        with open(path, 'rb') as f:
            head = f.read(64)
        if head.startswith(b'AutoCAD Binary DXF'):
            return True
        sample = head.decode('utf-8', errors='ignore')
        return 'SECTION' in sample
    except OSError:
        return False


def _normalize_dxf_for_web_preview(src_path: str) -> tuple[Optional[str], str]:
    """
    将 DXF 规范为浏览器 dxf-viewer 可读的 ASCII 格式。
    按 SHX 类型映射 TTF 并烘焙字宽补偿，减轻公差表等文字错位。
    """
    from module_entrust.utils.dxf_preview_fonts import apply_preview_font_normalization, preview_cache_path

    if not _dxf_has_content(src_path):
        return None, 'DXF 文件为空或损坏'

    web_path = preview_cache_path(src_path)
    try:
        with open(src_path, 'rb') as f:
            head = f.read(32)
        is_binary = head.startswith(b'AutoCAD Binary DXF')
        with open(src_path, 'r', encoding='utf-8', errors='ignore') as f:
            ascii_sample = f.read(4096)
        needs_format_convert = is_binary or 'SECTION' not in ascii_sample

        # 如果已经是 ASCII 格式且已有预览缓存，直接返回
        if not needs_format_convert and os.path.isfile(web_path) and _dxf_has_content(web_path):
            try:
                if os.path.getmtime(web_path) >= os.path.getmtime(src_path):
                    return web_path, ''
            except OSError:
                pass

        if not EZDXF_AVAILABLE:
            if not needs_format_convert:
                return src_path, ''
            return None, 'DXF 为二进制格式，服务端缺少 ezdxf，无法转为可预览格式'

        import ezdxf
        doc = ezdxf.readfile(src_path)
        apply_preview_font_normalization(doc)
        doc.saveas(web_path)
        if not _dxf_has_content(web_path):
            return None, 'DXF 转为预览格式后仍无效'
        return web_path, ''
    except Exception as e:
        logger.exception('[图纸预览] DXF 规范化失败: %s', e)
        return None, f'DXF 处理失败: {e}'


def _remove_if_exists(path: str) -> None:
    try:
        if path and os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def resolve_preview_dxf_path(drawing: EntrustDrawing, abs_path: Optional[str] = None) -> tuple[Optional[str], str]:
    """
    解析用于浏览器预览的 DXF 文件路径。
    DWG 会按需转换为同目录下的 .dxf 并缓存，再规范为 ASCII。
    返回 (绝对路径, 错误信息)
    """
    if abs_path is None:
        abs_path = _resolve_existing_drawing_file(drawing)
    if not abs_path or not os.path.isfile(abs_path):
        return None, '图纸文件不存在'

    ext = os.path.splitext(abs_path)[1].lower()
    if ext == '.dxf':
        return _normalize_dxf_for_web_preview(abs_path)

    if ext != '.dwg':
        return None, f'暂不支持预览该格式（{ext or "未知"}），请下载后本地查看'

    dxf_path = os.path.splitext(abs_path)[0] + '.dxf'
    from module_entrust.utils.dxf_preview_fonts import preview_cache_path

    preview_path = preview_cache_path(abs_path)

    def _use_cached() -> tuple[Optional[str], str]:
        if os.path.isfile(preview_path) and _dxf_has_content(preview_path):
            try:
                if os.path.getmtime(preview_path) >= os.path.getmtime(abs_path):
                    return preview_path, ''
            except OSError:
                return preview_path, ''
        if os.path.isfile(dxf_path) and _dxf_has_content(dxf_path):
            try:
                if os.path.getmtime(dxf_path) >= os.path.getmtime(abs_path):
                    return _normalize_dxf_for_web_preview(dxf_path)
            except OSError:
                return _normalize_dxf_for_web_preview(dxf_path)
        return None, ''

    cached, cache_err = _use_cached()
    if cached:
        return cached, cache_err

    _remove_if_exists(dxf_path)
    _remove_if_exists(preview_path)

    if not CAD_AVAILABLE or DWGConverter is None:
        return None, '服务器未配置 DWG 转 DXF，无法在线预览，请下载后查看'

    try:
        config = Config()
        _, oda_path = _get_cad_config()
        if oda_path:
            config.oda_file_converter_path = oda_path
        converter = DWGConverter(config)
        if not os.path.isfile(config.oda_file_converter_path):
            return None, '未找到 ODA File Converter，无法将 DWG 转为 DXF 预览'
        result = converter.convert_dwg_to_dxf(abs_path, dxf_path)
        if not result or not os.path.isfile(dxf_path) or not _dxf_has_content(dxf_path):
            _remove_if_exists(dxf_path)
            return None, 'DWG 转 DXF 失败，请确认 ODA File Converter 已正确安装并配置'
        return _normalize_dxf_for_web_preview(dxf_path)
    except Exception as e:
        logger.exception('[图纸预览] DWG→DXF 转换异常: %s', e)
        return None, f'DWG 转 DXF 失败: {e}'


async def build_drawings_zip(
    db: AsyncSession,
    drawing_ids: list[int],
    zip_basename: str = 'drawings',
) -> tuple[Optional[bytes], str, str]:
    """将多张图纸打包为 zip，返回 (内容, 建议文件名, 错误信息)"""
    if not drawing_ids:
        return None, '', '无图纸可导出'

    stmt = select(EntrustDrawing).where(
        EntrustDrawing.id.in_(drawing_ids),
        EntrustDrawing.status == 'available',
    )
    drawings = (await db.execute(stmt)).scalars().all()
    if not drawings:
        return None, '', '图纸不存在或不可用'

    buffer = io.BytesIO()
    used_names: set[str] = set()
    added = 0
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for d in drawings:
            abs_path = _drawing_abs_path(d)
            if not os.path.isfile(abs_path):
                logger.warning('[图纸打包] 文件不存在: %s', abs_path)
                continue
            fname = d.file_name or f'{d.mold_code}_{d.part_code}.dwg'
            final = fname
            if final in used_names:
                base, ext = os.path.splitext(fname)
                n = 1
                while final in used_names:
                    final = f'{base}_{n}{ext}'
                    n += 1
            used_names.add(final)
            zf.write(abs_path, final)
            added += 1

    if added == 0:
        return None, '', '没有可下载的图纸文件'

    safe_base = re.sub(r'[\\/:*?"<>|]+', '_', (zip_basename or 'drawings').strip())[:80] or 'drawings'
    buffer.seek(0)
    return buffer.getvalue(), f'{safe_base}_图纸.zip', ''


async def delete_drawing(db: AsyncSession, drawing_id: int) -> bool:
    """删除图纸（软删除）"""
    stmt = select(EntrustDrawing).where(EntrustDrawing.id == drawing_id)
    drawing = (await db.execute(stmt)).scalar_one_or_none()
    if not drawing:
        return False

    drawing.status = 'unavailable'
    await db.flush()
    return True


async def manual_split(
    db: AsyncSession,
    mold_code: str,
    part_codes_str: str,
) -> List[dict]:
    """手动触发全量拆图"""
    if not CAD_AVAILABLE:
        raise ValueError('拆图引擎不可用，请检查 ODA 和 ezdxf 是否安装')

    mold_code = normalize_mold_code(mold_code)
    part_codes = [normalize_part_code(mold_code, p) for p in part_codes_str.split(',') if p.strip()]

    cad_root, _ = _get_cad_config()
    source_dwg = find_latest_dwg_path(mold_code, z_root=cad_root)

    if not source_dwg or not os.path.exists(source_dwg):
        raise FileNotFoundError(f'原图未找到: {mold_code}')

    # 全量拆图一次（不指定目标，拆出所有）
    # 用第一个零件编号触发全量拆图
    trigger_part = part_codes[0] if part_codes else ''
    try:
        await _do_full_split(db, mold_code, trigger_part, source_dwg)
    except Exception as e:
        logger.error(f'[手动拆图] 全量拆图异常: {e}', exc_info=True)
        raise

    # 拆图完成后，从数据库查询每个零件的结果
    results = []
    for pc in part_codes:
        row = (await db.execute(
            select(EntrustDrawing).where(
                EntrustDrawing.mold_code == mold_code,
                EntrustDrawing.part_code == pc,
                EntrustDrawing.status == 'available',
            ).order_by(*latest_drawing_order()).limit(1)
        )).scalar_one_or_none()
        results.append({
            'part_code': pc,
            'success': row is not None,
            'drawing_id': row.id if row else None,
        })

    return results


async def ensure_project_drawings(db: AsyncSession, project_id: int) -> dict:
    """
    决策时调用：为项目的所有模具号执行全量拆图（仅拆还没拆过的模具）。
    返回 {mold_code: {split_count, parts_found}} 汇总。
    """
    from module_entrust.entity.do.entrust_do import EntrustMold, EntrustPart

    # 查项目下所有零件（含有关联 mold_id 的和没有的）
    parts_stmt = select(EntrustPart).where(EntrustPart.project_id == project_id)
    all_parts = (await db.execute(parts_stmt)).scalars().all()

    if not all_parts:
        return {'message': '项目无零件', 'details': {}}

    # 查项目下所有模具
    molds_stmt = select(EntrustMold).where(EntrustMold.project_id == project_id)
    all_molds = (await db.execute(molds_stmt)).scalars().all()
    mold_map = {m.id: m for m in all_molds}  # mold_id → mold
    # 项目名本身也可能是模具号（如项目名 "M250191"）
    project_mold_codes = list({normalize_mold_code(m.name or '') for m in all_molds if m.name})

    # 按 mold_code 分组零件
    mold_parts = {}
    for part in all_parts:
        mc = None
        # 优先从 mold_id 获取模具号
        if part.mold_id and part.mold_id in mold_map:
            mc = normalize_mold_code(mold_map[part.mold_id].name or '')
        # 没有 mold_id，用项目下的模具号兜底
        if not mc and project_mold_codes:
            mc = project_mold_codes[0]
        if not mc:
            continue
        if mc not in mold_parts:
            mold_parts[mc] = []
        if part.part_no:
            mold_parts[mc].append(part.part_no)

    if not mold_parts:
        return {'message': '无有效模具号', 'details': {}}

    details = {}
    for mold_code, part_nos in mold_parts.items():
        # 检查该模具是否已拆过
        split_count = (await db.execute(
            select(func.count()).select_from(EntrustDrawing).where(
                EntrustDrawing.mold_code == mold_code,
                EntrustDrawing.status == 'available',
            )
        )).scalar()

        logger.info(
            '[ensure_project_drawings] mold=%s split_count=%s part_nos=%s -> %s',
            mold_code, split_count, part_nos,
            'already_split' if split_count > 0 else 'will_split',
        )

        if split_count > 0:
            # 已拆过，统计能匹配到几个零件
            # 用前缀匹配：part_code 以 part_no 开头即匹配
            from sqlalchemy import or_
            like_conditions = [EntrustDrawing.part_code.like(f'{pn}%') for pn in part_nos]
            found = (await db.execute(
                select(func.count()).select_from(EntrustDrawing).where(
                    EntrustDrawing.mold_code == mold_code,
                    or_(*like_conditions),
                    EntrustDrawing.status == 'available',
                )
            )).scalar()
            details[mold_code] = {'status': 'already_split', 'split_count': split_count, 'parts_found': found}
            logger.info(f'[决策拆图] {mold_code} 已拆过({split_count}个子图)，匹配 {found}/{len(part_nos)} 个零件')
            continue

        # 未拆过，执行全量拆图
        if not CAD_AVAILABLE:
            details[mold_code] = {'status': 'engine_unavailable'}
            continue

        try:
            cad_root, _ = _get_cad_config()
            source_dwg = find_latest_dwg_path(mold_code, z_root=cad_root)
            if not source_dwg or not os.path.exists(source_dwg):
                details[mold_code] = {'status': 'source_not_found'}
                logger.warning(f'[决策拆图] 原图未找到: {mold_code}')
                continue

            # 用第一个零件编号触发（实际会全量拆出所有子图）
            trigger_part = normalize_part_code(mold_code, part_nos[0]) if part_nos else ''
            await _do_full_split(db, mold_code, trigger_part, source_dwg)

            # 统计结果
            new_count = (await db.execute(
                select(func.count()).select_from(EntrustDrawing).where(
                    EntrustDrawing.mold_code == mold_code,
                    EntrustDrawing.status == 'available',
                )
            )).scalar()
            from sqlalchemy import or_
            like_conditions = [EntrustDrawing.part_code.like(f'{pn}%') for pn in part_nos]
            found = (await db.execute(
                select(func.count()).select_from(EntrustDrawing).where(
                    EntrustDrawing.mold_code == mold_code,
                    or_(*like_conditions),
                    EntrustDrawing.status == 'available',
                )
            )).scalar()
            details[mold_code] = {'status': 'split_done', 'split_count': new_count, 'parts_found': found}
            logger.info(f'[决策拆图] {mold_code} 拆图完成: {new_count}个子图，匹配 {found}/{len(part_nos)} 个零件')

        except Exception as e:
            details[mold_code] = {'status': 'error', 'message': str(e)}
            logger.error(f'[决策拆图] {mold_code} 异常: {e}', exc_info=True)

    return {'message': '拆图完成', 'details': details}


async def preview_assembly(mold_code: str) -> dict:
    """预览原图中有哪些可拆的零件编号"""
    if not CAD_AVAILABLE:
        return {'success': False, 'message': '拆图引擎不可用'}

    mold_code = normalize_mold_code(mold_code)

    try:
        cad_root, _ = _get_cad_config()
        source_dwg = find_latest_dwg_path(mold_code, z_root=cad_root)
        if not source_dwg or not os.path.exists(source_dwg):
            return {'success': False, 'message': f'原图未找到: {mold_code}'}

        # 使用拆图引擎预览
        from module_entrust.utils.chaitu_engine import DWGConverter, Config, preview_sub_drawings
        config = Config()
        _, oda_path = _get_cad_config()
        config.oda_file_converter_path = oda_path

        temp_dir = tempfile.mkdtemp(prefix='preview_')
        dxf_path = os.path.join(temp_dir, 'preview.dxf')

        try:
            converter = DWGConverter(config)
            result = converter.convert_dwg_to_dxf(source_dwg, dxf_path)
            if not result or not os.path.exists(dxf_path):
                return {'success': False, 'message': 'DWG转DXF失败'}

            names = preview_sub_drawings(dxf_path)

            return {
                'success': True,
                'mold_code': mold_code,
                'source_dwg': source_dwg,
                'sub_drawings': names,
                'total': len(names),
            }
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    except Exception as e:
        logger.error(f'[预览] 异常: {e}', exc_info=True)
        return {'success': False, 'message': str(e)}


# ==================== 合并图纸（询价发送后调用）====================

def _prepare_dxf_paths(abs_paths: list, oda_path: str, work_dir: str) -> list[str]:
    """
    准备合并用的 DXF 文件路径列表。
    - 已经是 DXF 的直接用
    - DWG 文件通过 ODA 批量转换为 DXF 到 work_dir 临时目录
    """
    dxf_paths = []
    dwg_paths = []

    for p in abs_paths:
        if not p or not os.path.exists(p):
            continue
        if p.lower().endswith('.dxf'):
            dxf_paths.append(p)
        elif p.lower().endswith('.dwg'):
            # 同目录下有同名 DXF 则直接用
            dxf = p[:-4] + '.dxf'
            if os.path.exists(dxf):
                dxf_paths.append(dxf)
            else:
                dwg_paths.append(p)

    if dwg_paths and os.path.exists(oda_path):
        input_dir = os.path.join(work_dir, 'dwg_in')
        output_dir = os.path.join(work_dir, 'dxf_out')
        os.makedirs(input_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)

        for dwg in dwg_paths:
            shutil.copyfile(dwg, os.path.join(input_dir, os.path.basename(dwg)))

        try:
            from module_entrust.utils.chaitu_engine import _run_oda_converter_hidden
            _run_oda_converter_hidden(
                oda_path,
                [input_dir, output_dir, 'ACAD2004', 'DXF', '0', '1'],
                timeout=300,
            )
        except Exception as e:
            logger.warning(f'[合并图纸] ODA 批量 DWG→DXF 失败: {e}')

        for dwg in dwg_paths:
            name = os.path.splitext(os.path.basename(dwg))[0] + '.dxf'
            dxf_out = os.path.join(output_dir, name)
            if os.path.exists(dxf_out):
                dxf_paths.append(dxf_out)
            else:
                logger.warning(f'[合并图纸] DWG→DXF 转换缺失: {os.path.basename(dwg)}')

    logger.info(f'[合并图纸] DXF 文件准备完成: {len(dxf_paths)} 个（含 ODA 转换 {len(dwg_paths)} 个 DWG）')
    return dxf_paths


def _copy_styles_and_blocks(src_doc, dst_doc, src_idx: int = 0) -> dict:
    """
    复制源文档的图层、文字样式、块定义（含块内实体）到目标文档。
    匿名块（*D、*U 等）加 src_idx 前缀避免不同子图之间的重名冲突。
    返回 rename_map: {原始块名 → 目标块名}。
    """
    for layer in src_doc.layers:
        name = layer.dxf.name
        if name not in dst_doc.layers:
            try:
                dst_doc.layers.new(name, dxfattribs={
                    'color': layer.dxf.color,
                    'linetype': layer.dxf.linetype,
                })
            except Exception:
                pass
    for style in src_doc.styles:
        name = style.dxf.name
        if name not in dst_doc.styles:
            try:
                dst_doc.styles.new(name, dxfattribs={
                    'font': getattr(style.dxf, 'font', ''),
                })
            except Exception:
                pass

    rename_map: dict[str, str] = {}
    prefix = f'_S{src_idx}_'

    for block in src_doc.blocks:
        bname = block.dxf.name
        if bname in ('*Model_Space', '*Paper_Space', '*Paper_Space0'):
            continue

        # 命名块：来自同一原图，内容相同，不重命名
        if not bname.startswith('*'):
            rename_map[bname] = bname
            if bname not in dst_doc.blocks:
                try:
                    new_block = dst_doc.blocks.new(name=bname)
                    for be in block:
                        try:
                            new_block.add_entity(be.copy())
                        except Exception:
                            pass
                except Exception:
                    pass
            continue

        # 匿名块（*D、*U 等）：加前缀避免冲突，去掉 * 字符（ezdxf 不允许块名含 *）
        target = f'{prefix}{bname.replace("*", "_")}'
        rename_map[bname] = target

        if target not in dst_doc.blocks:
            try:
                new_block = dst_doc.blocks.new(name=target)
                for be in block:
                    try:
                        new_be = be.copy()
                        # 块内实体可能引用其他匿名块，更新引用
                        if new_be.dxftype() == 'INSERT':
                            ref = new_be.dxf.name
                            if ref in rename_map:
                                new_be.dxf.name = rename_map[ref]
                        new_block.add_entity(new_be)
                    except Exception:
                        pass
            except Exception:
                pass

    return rename_map


def _get_entity_bbox(entity):
    """计算单个 DXF 实体的 bounding box → (min_x, min_y, max_x, max_y) 或 None。"""
    try:
        etype = entity.dxftype()
        if etype == 'LINE':
            s, e = entity.dxf.start, entity.dxf.end
            return (min(s.x, e.x), min(s.y, e.y), max(s.x, e.x), max(s.y, e.y))
        elif etype == 'CIRCLE':
            c = entity.dxf.center
            r = entity.dxf.radius
            return (c.x - r, c.y - r, c.x + r, c.y + r)
        elif etype == 'ARC':
            from math import cos, sin, radians as _rad
            c = entity.dxf.center
            r = entity.dxf.radius
            sa = _rad(entity.dxf.start_angle)
            ea = _rad(entity.dxf.end_angle)
            import numpy as np
            pts = [(c.x + r * cos(a), c.y + r * sin(a)) for a in np.linspace(sa, ea, 36)]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            return (min(xs), min(ys), max(xs), max(ys))
        elif etype == 'LWPOLYLINE':
            with entity.get_points('xy') as pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
            return (min(xs), min(ys), max(xs), max(ys))
        elif etype in ('TEXT', 'MTEXT'):
            p = entity.dxf.insert
            return (p.x, p.y, p.x, p.y)
        elif etype == 'INSERT':
            p = entity.dxf.insert
            # 尝试计算块定义内所有实体的真实边界
            try:
                block = entity.doc.blocks.get(entity.dxf.name)
                if block is not None:
                    sx = getattr(entity.dxf, 'xscale', 1.0) or 1.0
                    sy = getattr(entity.dxf, 'yscale', 1.0) or 1.0
                    child_bboxes = []
                    for be in block:
                        bb = _get_entity_bbox(be)
                        if bb:
                            child_bboxes.append(bb)
                    if child_bboxes:
                        bx0 = min(b[0] for b in child_bboxes) * sx + p.x
                        by0 = min(b[1] for b in child_bboxes) * sy + p.y
                        bx1 = max(b[2] for b in child_bboxes) * sx + p.x
                        by1 = max(b[3] for b in child_bboxes) * sy + p.y
                        return (min(bx0, bx1), min(by0, by1), max(bx0, bx1), max(by0, by1))
            except Exception:
                pass
            return (p.x, p.y, p.x, p.y)
        elif etype == 'ELLIPSE':
            c = entity.dxf.center
            return (c.x, c.y, c.x, c.y)
    except Exception:
        pass
    return None


def _merge_one_group(dxf_paths: list, output_path: str) -> Optional[str]:
    """
    将同一模具的多个子图 DXF 合并为一个 DXF（网格排列 4 列 × N 行，间距 20mm）。
    使用 entity.copy() + translate()，简单可靠。
    返回输出路径，失败返回 None。
    """
    if not EZDXF_AVAILABLE:
        logger.error('[合并图纸] ezdxf 不可用')
        return None

    valid = []
    for p in dxf_paths:
        if not p or not os.path.exists(p) or not p.lower().endswith('.dxf'):
            continue
        try:
            doc = ezdxf.readfile(p)
            msp = doc.modelspace()
            entities = list(msp)
            if not entities:
                continue
            bboxes = [_get_entity_bbox(e) for e in entities]
            bboxes = [b for b in bboxes if b is not None]
            if not bboxes:
                continue
            min_x = min(b[0] for b in bboxes)
            min_y = min(b[1] for b in bboxes)
            max_x = max(b[2] for b in bboxes)
            max_y = max(b[3] for b in bboxes)
            w, h = max_x - min_x, max_y - min_y
            if w < 1 or h < 1:
                continue
            valid.append((p, doc, entities, min_x, min_y, w, h))
        except Exception as e:
            logger.warning(f'[合并图纸] 读取 {p} 失败: {e}')
            continue

    if not valid:
        logger.info('[合并图纸] 没有有效的子图')
        return None

    logger.info(f'[合并图纸] 准备合并 {len(valid)} 个子图')

    merged_doc = ezdxf.new(dxfversion='AC1015')
    merged_msp = merged_doc.modelspace()

    # 先复制所有源文档的图层、样式、块定义（含块内实体）
    # 收集每个子图的匿名块重命名映射
    all_rename_maps: list[dict] = []
    for src_idx, (_, doc, _, _, _, _, _) in enumerate(valid):
        rename_map = _copy_styles_and_blocks(doc, merged_doc, src_idx)
        all_rename_maps.append(rename_map)

    # ---- 流式布局：每个子图占自身尺寸 + 独立边距，按行排列放不下就换行 ----
    max_dim = max(max(w, h) for _, _, _, _, _, w, h in valid)
    # 每个子图周围的最小间距：自身最大尺寸的 20%，至少 100mm
    def _margin(ww, hh):
        return max(max(ww, hh) * 0.2, 100.0)

    # 每行最多放 COLS 个子图，均匀分布
    COLS = min(len(valid), 4)
    if COLS < 1:
        COLS = 1

    # 按行分组
    rows: list[list[tuple]] = []
    current_row: list[tuple] = []
    for i, (p, doc, entities, min_x, min_y, w, h) in enumerate(valid):
        m = _margin(w, h)
        if len(current_row) >= COLS:
            rows.append(current_row)
            current_row = []
        current_row.append((i, p, doc, entities, min_x, min_y, w, h, m))
    if current_row:
        rows.append(current_row)

    # 逐行逐个放置
    current_y = 0.0
    for row_items in rows:
        row_max_h = max(h for _, _, _, _, _, _, w, h, m in row_items)
        current_x = 0.0
        for src_idx, p, doc, entities, min_x, min_y, w, h, m in row_items:
            offset_x = current_x - min_x
            offset_y = current_y - min_y
            rename_map = all_rename_maps[src_idx]

            for e in entities:
                try:
                    new_e = e.copy()
                    etype = new_e.dxftype()
                    # 更新 INSERT 实体的匿名块引用
                    if etype == 'INSERT':
                        ref = new_e.dxf.name
                        if ref in rename_map:
                            new_e.dxf.name = rename_map[ref]
                    # 更新 DIMENSION 实体的匿名块引用
                    elif etype == 'DIMENSION':
                        # DIMENSION 通过 geometry 属性引用 *D 块
                        pass  # ezdxf 会在渲染时自动处理
                    if hasattr(new_e, 'translate'):
                        new_e.translate(offset_x, offset_y, 0)
                    merged_msp.add_entity(new_e)
                except Exception:
                    pass

            current_x += w + m
        current_y += row_max_h + max(m for _, _, _, _, _, _, w, h, m in row_items)

    # 保存
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    merged_doc.saveas(output_path)
    size_kb = int(os.path.getsize(output_path) / 1024)
    logger.info(f'[合并图纸] 合并完成: {output_path}（{len(valid)} 个子图，{size_kb}KB）')
    return output_path


async def _background_dxf_to_dwg(oda_path: str, dxf_path: str):
    """后台异步将合并的 DXF 转为 DWG（同一目录下）。"""
    if not os.path.exists(oda_path) or not os.path.exists(dxf_path):
        return

    import asyncio
    dwg_path = os.path.splitext(dxf_path)[0] + '.dwg'

    def _do_convert():
        try:
            tmp_dir = tempfile.mkdtemp(prefix='merged_dwg_')
            try:
                from module_entrust.utils.chaitu_engine import _run_oda_converter_hidden
                input_dir = os.path.dirname(dxf_path)
                input_name = os.path.basename(dxf_path)
                _run_oda_converter_hidden(
                    oda_path,
                    [input_dir, tmp_dir, 'ACAD2004', 'DWG', '0', '1', input_name],
                    timeout=300,
                )
                tmp_dwg = os.path.join(tmp_dir, os.path.splitext(input_name)[0] + '.dwg')
                if os.path.exists(tmp_dwg):
                    shutil.move(tmp_dwg, dwg_path)
                    logger.info(f'[合并图纸] DXF → DWG 转换成功: {dwg_path}')
                else:
                    logger.warning('[合并图纸] DXF → DWG 转换后文件不存在')
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception as e:
            logger.warning(f'[合并图纸] DXF → DWG 转换失败: {e}')

    await asyncio.to_thread(_do_convert)


async def merge_scope_drawings(db: AsyncSession, scope_json: list, inquiry_id: int = 0) -> list[dict]:
    """
    发送询价后调用：按 mold_code 分组，将本次询价关联的零件子图合并为一张图纸。
    复用逻辑：同一 mold_code + 相同零件集合（part_no）→ 直接复用已有合并图纸，不重复合并。
    零件集合不同时才重新合并。零件指纹存储在 remark 字段（格式 "parts:P1,P2,P3"）。
    合并结果存为 EntrustDrawing 记录（part_code='merged', source_type='merged'）。
    返回 [{mold_code, drawing_id, file_path}]。
    """
    if not scope_json or not isinstance(scope_json, list):
        return []

    # 收集所有有 drawing_id 的条目
    items_with_drawing = [item for item in scope_json if item.get('drawing_id')]
    if len(items_with_drawing) < 2:
        logger.info('[合并图纸] 关联图纸不足 2 个，跳过合并')
        return []

    # 按 mold_code 分组，同时收集 part_no 列表
    # groups: {mold_code: {'drawing_ids': [...], 'part_nos': [...]}}
    groups: dict[str, dict] = {}
    for item in items_with_drawing:
        mc = normalize_mold_code(item.get('mold_code', ''))
        did = item['drawing_id']
        pn = (item.get('part_no') or item.get('part_code') or '').strip().upper()
        if mc not in groups:
            groups[mc] = {'drawing_ids': [], 'part_nos': set()}
        groups[mc]['drawing_ids'].append(did)
        if pn:
            groups[mc]['part_nos'].add(pn)

    results = []
    _, oda_path = _get_cad_config()

    for mold_code, group_info in groups.items():
        drawing_ids = group_info['drawing_ids']
        current_parts = group_info['part_nos']

        if len(drawing_ids) < 2:
            continue

        # 当前零件集合的指纹（排序后逗号连接）
        current_fingerprint = ','.join(sorted(current_parts))

        # ---- 复用检查：同一 mold_code + 相同零件集合 → 直接复用 ----
        exist_stmt = select(EntrustDrawing).where(
            EntrustDrawing.mold_code == mold_code,
            EntrustDrawing.part_code == 'merged',
            EntrustDrawing.status == 'available',
        ).order_by(EntrustDrawing.id.desc())
        existing_rows = (await db.execute(exist_stmt)).scalars().all()

        reused = None
        for ex in existing_rows:
            # 从 remark 解析零件指纹：格式 "parts:P1,P2,P3"
            remark = getattr(ex, 'remark', '') or ''
            if not remark.startswith('parts:'):
                continue
            stored_fingerprint = remark[6:]  # 去掉 "parts:" 前缀
            if stored_fingerprint == current_fingerprint:
                reused = ex
                break

        if reused:
            logger.info(f'[合并图纸] {mold_code} 零件集合匹配，复用已有合并图纸 (id={reused.id})')
            results.append({
                'mold_code': mold_code,
                'drawing_id': reused.id,
                'file_path': reused.file_path,
            })
            continue

        # ---- 零件集合不匹配或首次合并 ----
        # 查询图纸记录
        stmt = select(EntrustDrawing).where(
            EntrustDrawing.id.in_(drawing_ids),
            EntrustDrawing.status == 'available',
        )
        drawings = (await db.execute(stmt)).scalars().all()

        # 收集绝对路径（DWG 或 DXF）
        abs_paths = []
        for d in drawings:
            p = _drawing_abs_path(d)
            if p and os.path.exists(p):
                abs_paths.append(p)

        if len(abs_paths) < 2:
            logger.info(f'[合并图纸] {mold_code} 仅 {len(abs_paths)} 个文件存在，跳过')
            continue

        # 临时目录：用于 DWG→DXF 转换
        work_dir = tempfile.mkdtemp(prefix='merge_prep_')
        try:
            # 准备 DXF 文件（DWG 通过 ODA 转换）
            dxf_paths = _prepare_dxf_paths(abs_paths, oda_path, work_dir)

            if len(dxf_paths) < 2:
                logger.info(f'[合并图纸] {mold_code} 仅 {len(dxf_paths)} 个 DXF 可用，跳过')
                continue

            # 输出路径
            merged_dir = os.path.join(PART_DRAWINGS_DIR, mold_code, 'merged')
            os.makedirs(merged_dir, exist_ok=True)
            merged_dxf = os.path.join(merged_dir, f'{mold_code}_merged.dxf')

            # 在线程池中执行 CPU 密集的合并操作
            import asyncio
            result_path = await asyncio.to_thread(_merge_one_group, dxf_paths, merged_dxf)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

        if not result_path:
            continue

        # 新建合并图纸记录，remark 存零件指纹用于后续比对
        file_size_kb = int(os.path.getsize(result_path) / 1024)
        merged_drawing = EntrustDrawing(
            mold_code=mold_code,
            part_code='merged',
            file_name=f'{mold_code}_merged.dxf',
            file_path=f'{PART_DRAWINGS_REL}/{mold_code}/merged/{mold_code}_merged.dxf',
            file_size_kb=file_size_kb,
            version=1,
            is_latest=True,
            source_type='merged',
            split_at=datetime.now(),
            status='available',
            remark=f'parts:{current_fingerprint}',
        )
        db.add(merged_drawing)
        await db.flush()
        results.append({
            'mold_code': mold_code,
            'drawing_id': merged_drawing.id,
            'file_path': merged_drawing.file_path,
        })

        # 后台 DXF → DWG 转换
        if os.path.exists(oda_path):
            await _background_dxf_to_dwg(oda_path, merged_dxf)

    await db.commit()
    logger.info(f'[合并图纸] 全部完成: {len(results)} 组合并 (inquiry_id={inquiry_id})')
    return results
