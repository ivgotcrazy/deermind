"""单图原题候选，不含学生作答、私有判据、题型裁决或入库授权。"""

from collections.abc import Callable
from typing import Annotated, Literal, Self

from deermind.abstractions.events import FactModel
from deermind.abstractions.question import ResponseItem, question_type
from deermind.spaces.domain.public import CardPicture, CardQuestion, NonBlank, QuestionCard
from pydantic import (
    Field,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

type Box = Annotated[list[Annotated[int, Field(ge=0, le=1000)]], Field(min_length=4, max_length=4)]


class OriginalPicture(FactModel):
    """原图千分坐标，unit 为 0 时是整题共用材料。"""

    box: Box
    unit: int = Field(ge=0)
    usage: Literal["required", "canvas"]
    description: NonBlank


class OriginalUnit(FactModel):
    """按原题交付顺序记录作答项。无答案键，题面不完整时允许暂缺。"""

    prompt: NonBlank
    draw: bool
    responses: list[ResponseItem]


class OriginalCandidate(FactModel):
    """一个可单独勾选的整题，归属不确定与缺少题面材料分别处理。"""

    box: Box
    title: NonBlank
    stem: str
    units: list[OriginalUnit] = Field(max_length=100)
    pictures: list[OriginalPicture] = Field(max_length=16)
    gaps: list[NonBlank]
    scope_decision: Literal["in_course", "uncertain", "outside"]
    reason: NonBlank

    @model_validator(mode="after")
    def check_regions(self) -> Self:
        """拒绝跨题截图与引用不存在的小问，防止相邻作答被带入。"""
        x, y, right, bottom = self.box
        if x >= right or y >= bottom:
            raise ValueError("整题选区无效。")
        for picture in self.pictures:
            a, b, c, d = picture.box
            if not (x <= a < c <= right and y <= b < d <= bottom):
                raise ValueError("配图必须完整落在本题内。")
            if picture.unit > len(self.units):
                raise ValueError("配图的小问不存在。")
            if picture.usage == "canvas" and (
                not picture.unit or not self.units[picture.unit - 1].draw
            ):
                raise ValueError("作图底图只能绑定要求作图的小问。")
        return self

    def to_card(self, crop: Callable[[list[int]], str]) -> QuestionCard:
        """只组装无缺口的净题面，复用现有整题作答与容量校验。"""
        if self.gaps:
            raise ValueError("原题材料待补齐。")
        images: dict[int, list[CardPicture]] = {}
        total = 0
        for picture in self.pictures:
            jpeg = crop(picture.box)
            total += len(jpeg)
            if total > 400000:
                raise ValueError("题内配图总量超限。")
            images.setdefault(picture.unit, []).append(CardPicture(jpeg=jpeg, usage=picture.usage))
        return QuestionCard(
            stem=self.stem,
            question_type=question_type({r.kind for u in self.units for r in u.responses}),
            pictures=images.get(0, []),
            questions=[
                CardQuestion(
                    key=str(i),
                    prompt=u.prompt,
                    draw=u.draw,
                    responses=u.responses,
                    pictures=images.get(i, []),
                )
                for i, u in enumerate(self.units, 1)
            ],
        )


def _one_candidate(
    value: object, validate: ValidatorFunctionWrapHandler
) -> OriginalCandidate | None:
    """先保留坏题的位置，避免相邻候选的原序号及修订目标发生偏移。"""
    try:
        return validate(value)
    except ValidationError:
        return None


class OriginalRecognition(FactModel):
    """单次识别的全部原题候选或无法识别的具体原因。"""

    candidates: list[
        Annotated[OriginalCandidate | SkipJsonSchema[None], WrapValidator(_one_candidate)]
    ]
    issues: list[NonBlank]

    @model_validator(mode="after")
    def check_empty(self) -> Self:
        for number, candidate in enumerate(self.candidates, 1):
            if candidate is None:
                message = f"第{number}题的题面或配图位置不完整，请重新框选。"
                if message not in self.issues:
                    self.issues.append(message)
        if not self.candidates and not self.issues:
            raise ValueError("没有候选时应说明如何补拍。")
        return self
