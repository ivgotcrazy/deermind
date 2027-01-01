"""离线重放同一份教材的原件、图序和内容树裁决，不调用模型或写入数据库。"""

from hashlib import sha256
from pathlib import Path
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.bootstrap import book_operation as book
from deermind.bootstrap.prompts import configure_prompts
from deermind.infrastructure.ai.agent import Purpose
from deermind.infrastructure.files.originals import (
    page_detail_views,
    render_original_page,
    with_page_rulers,
)
from deermind.infrastructure.files.page_ink import (
    figure_contact_sheet,
    numbered_sheets,
    page_ink_boxes,
)
from deermind.product.materials.edition_proposals import PageOutline, assemble, join_outline_pages
from deermind.product.materials.page_reading import PageProof, PageReading, reconcile_page_readings
from deermind.product.materials.source_checks import (
    CropReadings,
    PageComparison,
    PageInventory,
    compare_page,
)
from deermind.product.public.material_editions import Edition, SourceCheck

from .extraction import Step


class OriginalStep(Step):
    refs: list[Ref]
    images: list[str]


class OriginalSnapshot(FactModel):
    identity: UUID
    source: Edition
    checksum: str
    steps: list[OriginalStep]
    previous_checks: bool = False


def sheets(outline: PageOutline, image: bytes) -> list[bytes]:
    return numbered_sheets(image, [(n.key, n.source_box) for n in outline.nodes if n.source_box])


def original_files(original: Path, expected: Edition) -> list[Path]:
    if original.is_file():
        return [original]
    paths = [original / page.name for page in expected.pages]
    if not paths or any(
        not path.is_file()
        or path.resolve().parent != original.resolve()
        or path.suffix.lower() not in {".jpg", ".jpeg"}
        for path in paths
    ):
        raise ValueError("缺少教材原件或图片路径无效")
    return paths


def checksum(paths: list[Path]) -> str:
    if len(paths) == 1:
        return sha256(paths[0].read_bytes()).hexdigest()
    return sha256(
        canonical_json(
            [(path.name, sha256(path.read_bytes()).hexdigest()) for path in paths]
        ).encode()
    ).hexdigest()


def verify(source: Path, original: Path) -> int:
    snapshot = OriginalSnapshot.model_validate_json(source.read_bytes())
    expected = snapshot.source
    identity = snapshot.identity
    if identity != expected.edition_id or expected.kind != "tree" or not expected.pages:
        raise ValueError("快照必须来自同一次原件解析的自动原稿")
    paths = original_files(original, expected)
    if checksum(paths) != snapshot.checksum:
        raise ValueError("原件内容与快照不一致")
    prompts = configure_prompts()
    rows = iter(snapshot.steps)
    outlines: list[PageOutline] = []
    checks: list[SourceCheck] = []
    unit = None
    for i, page in enumerate(expected.pages, 1):
        where = f"原页 {i}"
        if original.is_dir():
            if page.index != 1:
                raise ValueError(f"{where} 图片页号错误")
            with paths[i - 1].open("rb") as f:
                image = render_original_page(f, "image/jpeg", 1)
        else:
            if page.file_id != expected.pages[0].file_id or page.index != i:
                raise ValueError(f"{where} 非单份顺序 PDF")
            with original.open("rb") as f:
                image = render_original_page(f, "application/pdf", i)
        ink = page_ink_boxes(image)
        base = [with_page_rulers(image), *page_detail_views(image)]
        figures = figure_contact_sheet(image, ink)

        def take(
            purpose: Purpose, images: list[bytes], page_id: UUID = page.page_id, where: str = where
        ) -> OriginalStep:
            row = next(rows, None)
            label = f"{where} {purpose.name}"
            if not row or row.purpose != purpose.name:
                raise ValueError(f"{label} 缺少同序响应")
            if (
                len(row.refs) != 1
                or row.refs[0].type != "material_page"
                or row.refs[0].id != str(page_id)
            ):
                raise ValueError(f"{label} 来源引用变化")
            ref = purpose.prompt_ref
            if snapshot.previous_checks and purpose in (book.SOURCE_COMPARE, book.SOURCE_CROPS):
                ref = ref.model_copy(update={"version": 6 if purpose == book.SOURCE_COMPARE else 3})
            if prompts.read(ref, ["instructions"]) != row.instructions:
                raise ValueError(f"{label} 指令变化")
            if row.images != [sha256(data).hexdigest() for data in images]:
                raise ValueError(f"{label} 缺图、图序或裁图不一致")
            return row

        inv = take(book.SOURCE_INVENTORY, base)
        draft = take(book.OUTLINE, base)
        review = take(book.PAGE_REVIEW, base + ([figures] if figures else []))
        if canonical_json(draft.response) not in review.prompt:
            raise ValueError(f"{where} 初识候选与复读输入不一致")
        outline = reconcile_page_readings(
            PageReading.model_validate(review.response).outline(i, ink, unit),
            PageOutline.model_validate(draft.response),
        )
        proof = take(book.PAGE_PROOF, base + sheets(outline, image))
        if outline.model_dump_json(exclude_none=True) not in proof.prompt:
            raise ValueError(f"{where} 校样未使用实际节点")
        unresolved: dict[str, str] = {}
        outline = book.correct_crops(
            PageProof.model_validate(proof.response).apply(outline, ink, unresolved), image
        )
        checks.extend(book.unresolved_checks(identity, i, page.page_id, outline, unresolved))
        crops = sheets(outline, image)
        readings = take(book.SOURCE_CROPS, crops) if crops else None
        comparison = take(book.SOURCE_COMPARE, base + crops)
        if (
            outline.model_dump_json(exclude_none=True) not in comparison.prompt
            or canonical_json(inv.response) not in comparison.prompt
            or (readings and canonical_json(readings.response) not in comparison.prompt)
        ):
            raise ValueError(f"{where} 最终对读的节点、清单或裁图读数有变化")
        checks.extend(
            compare_page(
                identity,
                i,
                page.page_id,
                outline,
                PageInventory.model_validate(inv.response),
                PageComparison.model_validate(comparison.response),
                CropReadings.model_validate(readings.response) if readings else None,
            )
        )
        outlines.append(outline)
        unit = next((n.text for n in reversed(outline.nodes) if n.kind == "unit"), unit)
    if next(rows, None):
        raise ValueError("存在未消费的原页响应")
    nodes, pages = assemble(identity, expected.pages, join_outline_pages(outlines), None)
    if pages != expected.pages:
        raise ValueError("页序或印刷页码变化")
    if sorted(nodes, key=lambda n: n.node_id) != sorted(expected.nodes, key=lambda n: n.node_id):
        saved = {n.node_id: n for n in expected.nodes}
        mismatch = next((n for n in nodes if n != saved.get(n.node_id)), None)
        raise ValueError(
            f"节点、归属或选区变化，首处 {mismatch.node_id if mismatch else '数量不符'}"
        )
    if sorted(book.locate_checks(checks, nodes), key=lambda c: c.key) != sorted(
        expected.source_checks or [], key=lambda c: c.key
    ):
        raise ValueError("核对项或出处变化")
    print(
        f"{len(pages)} 页，{len(snapshot.steps)} 组响应，"
        f"{len(nodes)} 个节点，{len(checks)} 个原页核对项一致。"
    )
    return 0
