"""预生成病例缩略图（写入 data/thumbnail_cache，避免首次浏览逐例解压 NIfTI）

用法:
    python scripts/prewarm_thumbnails.py                # 预生成测试集前 50 例
    python scripts/prewarm_thumbnails.py --limit 0      # 全量
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models.case import Case  # noqa: E402
from app.services.thumbnail_service import build_thumbnail  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="预生成病例缩略图缓存")
    parser.add_argument("--split", default="test", help="数据集划分，默认 test")
    parser.add_argument("--limit", type=int, default=50, help="最多生成数量，0 表示全量")
    parser.add_argument("--modality", default="t1c", help="MRI 模态，默认 t1c")
    parser.add_argument("--size", type=int, default=96, help="缩略图边长，默认 96")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        query = db.query(Case).filter(Case.split == args.split).order_by(Case.id)
        if args.limit > 0:
            query = query.limit(args.limit)
        cases = query.all()
    finally:
        db.close()

    if not cases:
        print(f"[WARN] split={args.split} 无病例")
        return 1

    print(f"开始生成 {len(cases)} 例缩略图（modality={args.modality} size={args.size}）")
    ok = failed = 0
    t0 = time.time()
    for i, case in enumerate(cases, 1):
        started = time.time()
        result = build_thumbnail(case.case_id, modality=args.modality, size=args.size)
        elapsed = time.time() - started
        if result is None:
            failed += 1
            print(f"[{i}/{len(cases)}] {case.case_id}  SKIP  {elapsed:.2f}s")
        else:
            ok += 1
            print(f"[{i}/{len(cases)}] {case.case_id}  {len(result[0]) / 1024:.1f}KB  {elapsed:.2f}s")

    print(f"完成：成功 {ok}，跳过 {failed}，总耗时 {time.time() - t0:.1f}s")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
