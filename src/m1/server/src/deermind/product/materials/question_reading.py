"""将模型看到的原题与学生实际收到的材料分离，复核结果仍须人工核验。"""

import re
from typing import Annotated, Literal

from deermind.abstractions.events import FactModel
from deermind.abstractions.question import AnswerValue, ResponseItem
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    ItemPicture,
    TextbookOrigin,
    WorkedSolution,
)
from deermind.spaces.domain.public import NonBlank
from pydantic import Field, field_validator


class ReadingUnit(FactModel):
    prompt: NonBlank
    responses: list[ResponseItem]
    answer_key: dict[str, AnswerValue]
    draw: bool
    needs_picture: bool
    answer: NonBlank
    basis: NonBlank
    solutions: list[NonBlank] = Field(min_length=1)
    from_book: bool


def _duplicates_answer(unit: ReadingUnit) -> bool:
    """仅接受本问全部空位与私有答案逐一相符的符号序列或完整等式。"""
    if any(r.kind not in {"blank", "free"} for r in unit.responses):
        return False
    keys = [r.key for r in unit.responses if r.kind == "blank"]
    if set(keys) != unit.answer_key.keys() or re.findall(r"\{\{(.*?)\}\}", unit.prompt) != keys:
        return False
    values: list[str] = []
    for key in keys:
        value = unit.answer_key[key]
        if not isinstance(value, str) or not value.strip():
            return False
        values.append(value)
    answer = unit.answer.removesuffix("。")
    if all(v in {"<", ">", "="} for v in values):
        numbered = "；".join(chr(ord("①") + i) + v for i, v in enumerate(values))
        return answer == "依次填：" + "、".join(values) or (len(keys) <= 20 and answer == numbered)
    terms = answer.split("，")
    if len(terms) != len(keys):
        return False
    template: list[str] = []
    for key, value, term in zip(keys, values, terms, strict=True):
        left, _, right = term.partition("=")
        if not left or right != value or not re.fullmatch(r"[0-9]+", value):
            return False
        template.append(left + "={{" + key + "}}")
    return any(line.removesuffix("。") == "，".join(template) for line in unit.prompt.splitlines())


def _normalize_blank(unit: ReadingUnit) -> ReadingUnit:
    if unit.answer_key:
        return unit.model_copy(update={"answer_key": {}}) if _duplicates_answer(unit) else unit
    if (
        len(unit.responses) == 1
        and unit.responses[0].kind == "blank"
        and not unit.draw
        and not unit.needs_picture
        and not re.search(r"[{}□○＿_]|[（(]\s*[）)]", unit.prompt)
    ):
        prompt = unit.prompt + " {{" + unit.responses[0].key + "}}"
        return unit.model_copy(update={"prompt": prompt})
    return unit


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

    @field_validator("units")
    @classmethod
    def normalize_blanks(cls, units: list[ReadingUnit]) -> list[ReadingUnit]:
        """读题、复读统一消除可确证的格式偏差，保留其余输入供原有校验处理。"""
        return [_normalize_blank(unit) for unit in units]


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
        and all(
            len(u.responses) == 1 and u.responses[0].kind == "free" and not u.answer_key
            for u in units
        )
        and re.fullmatch(r"画一画[，、 ]*(想一想)?[。！]?", units[0].prompt)
        and re.fullmatch(r"列式(计算|解答)[。！]?", units[1].prompt)
        and ("？" in stem or "?" in stem)
    ):
        first, last = units
        combined = ReadingUnit(
            prompt=first.prompt + last.prompt,
            draw=True,
            responses=first.responses,
            answer_key={},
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
    """按原书问序归属配图和参考解。材料不完整时保留草稿，不裁掉问题小问。"""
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
                responses=unit.responses,
                answer_key=unit.answer_key,
                solutions=[WorkedSolution(content=line, origin=origin) for line in unit.solutions],
            )
        )
    return BankItemContent(
        title=old.title,
        statement=reading.stem,
        units=units,
        pictures=[*pictures],
        source=source,
        structured=True,
        missing_materials=gaps,
    )
