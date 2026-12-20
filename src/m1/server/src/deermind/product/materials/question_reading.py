"""将模型看到的原题与学生实际收到的材料分离，复核结果仍须人工核验。"""

import re
from typing import Annotated, Literal

from deermind.abstractions.events import FactModel
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    ItemPicture,
    TextbookOrigin,
    WorkedSolution,
)
from deermind.spaces.domain.public import NonBlank
from pydantic import Field


class ReadingUnit(FactModel):
    prompt: NonBlank
    depends_on: list[int]
    draw: bool
    needs_picture: bool
    answer: NonBlank
    basis: NonBlank
    solutions: list[NonBlank] = Field(min_length=1)
    from_book: bool


class ReadingPicture(FactModel):
    page: int
    unit: int
    box: list[Annotated[int, Field(ge=0, le=1000)]] = Field(min_length=4, max_length=4)
    usage: Literal["required", "optional", "canvas"]
    description: NonBlank


class QuestionReading(FactModel):
    stem: str
    units: list[ReadingUnit] = Field(min_length=1, max_length=40)
    pictures: list[ReadingPicture] = Field(max_length=16)
    issues: list[NonBlank]


def normalized(reading: QuestionReading) -> QuestionReading:
    """公共指令不应重复设问。两项纯作答动作共同服务于同一个求解目标。"""
    stem = reading.stem.strip()
    units = reading.units
    for u in units:
        if u.prompt.strip() in stem:
            stem = stem.replace(u.prompt.strip(), "").strip()
    if (
        len(units) == 2
        and units[0].draw
        and units[1].depends_on == [1]
        and re.fullmatch(r"画一画[，、 ]*(想一想)?[。！]?", units[0].prompt)
        and re.fullmatch(r"列式(计算|解答)[。！]?", units[1].prompt)
        and ("？" in stem or "?" in stem)
    ):
        first, last = units
        combined = ReadingUnit(
            prompt=first.prompt + last.prompt,
            draw=True,
            depends_on=[],
            needs_picture=first.needs_picture or last.needs_picture,
            answer=last.answer,
            basis=first.basis + last.basis,
            solutions=[" ".join(first.solutions + last.solutions)],
            from_book=first.from_book and last.from_book,
        )
        units = [combined]
        reading = reading.model_copy(
            update={
                "pictures": [
                    pic.model_copy(update={"unit": 1}) if pic.unit == 2 else pic
                    for pic in reading.pictures
                ]
            }
        )
    return reading.model_copy(update={"units": units, "stem": stem})


def assemble(old: BankItemContent, reading: QuestionReading, images: list[str]) -> BankItemContent:
    """下标在这一版内有效，前问和参考解的关联按教材顺序固定。"""
    reading = normalized(reading)
    source = old.source
    assert isinstance(source, TextbookOrigin)
    pictures: list[ItemPicture] = []
    gaps = list(reading.issues)
    auxiliary: set[int] = set()
    for pic, jpeg in zip(reading.pictures, images, strict=True):
        if (
            not jpeg
            or not 1 <= pic.page <= len(source.page_ids)
            or not 0 <= pic.unit <= len(reading.units)
        ):
            gaps.append(f"请检查第 {pic.unit} 问配图位置。" if pic.unit else "请检查公共配图位置。")
            continue
        # 单纯重复文字尺寸的标注示意图可降为辅助，涉及几何或读图的题不作推断。
        if pic.usage == "required" and "示意图" in pic.description and "标" in pic.description:
            numbers = set(
                re.findall(r"[0-9.]+(?=\s*(?:cm|厘米|毫米|米|kg|千克|克))", pic.description)
            )
            text = reading.stem + "".join(u.prompt for u in reading.units)
            if (
                numbers
                and not any(u.draw for u in reading.units)
                and not re.search("图|观察|读出|量一量|形|角|面积|周长", text)
                and all(
                    value in reading.stem and value in old.statement.split("图中标注")[0]
                    for value in numbers
                )
            ):
                pic = pic.model_copy(update={"usage": "optional"})
                auxiliary.add(pic.unit)
        pictures.append(
            ItemPicture(
                page_id=source.page_ids[pic.page - 1],
                box=pic.box,
                unit_key=str(pic.unit) if pic.unit else None,
                usage=pic.usage,
                description=pic.description,
                jpeg=jpeg,
            )
        )
    units: list[BankUnit] = []
    solutions: list[WorkedSolution] = []
    for n, unit in enumerate(reading.units, 1):
        key = str(n)
        needed = (unit.needs_picture and not auxiliary.intersection({0, n})) or any(
            pic.usage != "optional" and pic.unit_key in (None, key) for pic in pictures
        )
        if needed and not any(
            pic.usage != "optional" and pic.unit_key in (None, key) for pic in pictures
        ):
            gaps.append(f"第 {n} 问缺少必要配图，请对照原页补齐。")
        origin = "textbook" if unit.from_book else "system"
        units.append(
            BankUnit(
                key=key,
                prompt=unit.prompt,
                answer=unit.answer,
                answer_origin=origin,
                answer_basis=unit.basis,
                draw=unit.draw,
                requires_source_image=needed,
                depends_on=[str(i) for i in unit.depends_on],
            )
        )
        solutions.extend(
            WorkedSolution(content=line, origin=origin, unit_keys=[key]) for line in unit.solutions
        )
    return BankItemContent(
        title=old.title,
        statement=reading.stem,
        units=units,
        solutions=solutions,
        pictures=pictures,
        source=source,
        structured=True,
        missing_materials=gaps,
    )
