"""按候选位置应用局部更正、补齐必要配图并重新验证净题面。"""

from collections.abc import Callable
from typing import Self
from uuid import UUID, uuid5

from deermind.abstractions.events import FactModel
from deermind.foundation.system.public.errors import RequestError
from deermind.product.notebook.public import LocalEdit, RecognitionCandidate, RecognizeImage
from deermind.product.notebook.recognition import OriginalCandidate, OriginalRecognition
from deermind.spaces.domain.public import CardPicture, QuestionCard
from pydantic import Field


class Draft(FactModel):
    """保留可辨文字和锁定更正。净图另随题卡存放，不随文字送入下一次识别。"""

    original: OriginalCandidate
    edits: list[LocalEdit] = Field(default_factory=list[LocalEdit])

    def corrected(self, edits: list[LocalEdit]) -> Self:
        """只允许更正已有位置，拒绝从无到有的公共题干以及破坏空位绑定的改动。"""
        changes = {
            (e.field, e.unit_key, e.response_key, e.option_key): e for e in [*self.edits, *edits]
        }
        corrected = self.original.model_copy(deep=True)
        unmatched = changes.copy()
        stem = unmatched.pop(("stem", None, None, None), None)
        if stem:
            if not corrected.stem.strip():
                raise ValueError("不能添加新的公共题干。")
            corrected = corrected.model_copy(update={"stem": stem.value})
        for i, unit in enumerate(corrected.units):
            key = str(i + 1)
            prompt = unmatched.pop(("prompt", key, None, None), None)
            if prompt:
                corrected.units[i] = unit.model_copy(update={"prompt": prompt.value})
            for response in unit.responses:
                for j, option in enumerate(response.options):
                    edit = unmatched.pop(("option", key, response.key, option.key), None)
                    if edit:
                        response.options[j] = option.model_copy(update={"text": edit.value})
        if unmatched:
            raise ValueError("原题没有指定的文字或选项。")
        return self.model_copy(update={"original": corrected, "edits": list(changes.values())})


class Position(FactModel):
    view: RecognitionCandidate
    draft: Draft

    def replacement(self, command: RecognizeImage) -> Self:
        """旧修订立即停止受理；失败也只能从新修订重试。"""
        old = self.view
        if (
            not command.replaces
            or command.replaces.candidate_id != old.candidate_id
            or command.replaces.revision != old.revision
            or old.state in ("confirmed", "running")
        ):
            raise RequestError(409, "revision_conflict", "候选已变更，请刷新。")
        if command.edits:
            try:
                if old.image_id != command.image_id or old.card is None:
                    raise ValueError("请在原图中选择可以更正的题。")
                updated = self.draft.corrected(command.edits)
                updated.original.model_copy(update={"pictures": [], "gaps": []}).to_card(
                    lambda _: ""
                )
            except ValueError as exc:
                raise RequestError(422, "invalid_edit", "更正位置或填空标记不正确。") from exc
        return self.model_copy(
            update={
                "view": old.model_copy(update={"revision": old.revision + 1, "state": "running"})
            }
        )


def input_region(command: RecognizeImage, previous: Position | None) -> list[int] | None:
    """同一张照片只重读原候选，补图和显式框选按新区域取图。"""
    if previous and command.image_id == previous.view.image_id and not command.region:
        return previous.view.box
    return command.region


def reframe(command: RecognizeImage, previous: Position | None) -> bool:
    """补图也可先框选区域，但不能以此丢弃待补原题。"""
    return bool(previous and previous.view.image_id == command.image_id and command.region)


def page_box(box: list[int], region: list[int] | None) -> list[int]:
    """把框选区内千分坐标还原到校正方向后的整图，向外取整。"""
    if not region:
        return box
    left, top, right, bottom = region
    return [
        left + box[0] * (right - left) // 1000,
        top + box[1] * (bottom - top) // 1000,
        left + (box[2] * (right - left) + 999) // 1000,
        top + (box[3] * (bottom - top) + 999) // 1000,
    ]


def _pictures(card: QuestionCard) -> list[list[CardPicture]]:
    return [card.pictures, *(q.pictures for q in card.questions)]


def _retain_pictures(
    card: QuestionCard, descriptions: list[str], previous: RecognitionCandidate
) -> list[str]:
    """仅在同一位置有唯一对应图时替换，多图还需逐张匹配已有说明。"""
    if not previous.card:
        return descriptions
    before = _pictures(previous.card)
    after = _pictures(card)
    if not any(before):
        return descriptions
    if len(before) != len(after):
        raise ValueError("小问位置已变化。")
    saved = iter(previous.picture_descriptions)
    incoming = iter(descriptions)
    result: list[str] = []
    for old, new in zip(before, after, strict=True):
        labels = [next(saved) for _ in old]
        if not old:
            result.extend(next(incoming) for _ in new)
            continue
        merged = list(old)
        used: set[int] = set()
        for photo in new:
            label = next(incoming)
            slots = [
                k
                for k, prior in enumerate(old)
                if prior.usage == photo.usage and (len(old) == 1 or labels[k] == label)
            ]
            if len(slots) != 1 or slots[0] in used:
                raise ValueError("无法确定要替换的原图。")
            key = slots[0]
            used.add(key)
            labels[key] = label
            merged[key] = photo
        new[:] = merged
        result.extend(labels)
    return result


def _keep(old: Position) -> Position:
    """保留学生核对过的原稿，但不允许把本次未解决的缺口确认为净题。"""
    reason = "无法确定小问或图片位置，已保留原稿，请重新框选或补拍完整题目。"
    return old.model_copy(
        update={
            "view": old.view.model_copy(
                update={"state": "ready", "gaps": list(dict.fromkeys([*old.view.gaps, reason]))}
            )
        }
    )


def assemble(
    work: UUID,
    command: RecognizeImage,
    previous: Position | None,
    output: OriginalRecognition,
    crop: Callable[[list[int]], str],
) -> list[Position]:
    """一题局部失败不吞掉兄弟题。只有重新框选允许将原候选拆为多题。"""
    replacing = reframe(command, previous)
    region = input_region(command, previous)
    if previous and not replacing and len(output.candidates) > 1:
        raise ValueError("补图或更正需明确对应一道题。")
    positions: list[Position] = []
    for index, original in enumerate(output.candidates):
        if original is None:
            continue
        old = previous if index == 0 else None
        gaps = list(original.gaps)
        changes: list[str] = []
        # 初识或重新框选时，单问题干与设问逐字相同只保留设问。更正和补图仍按原位置核对。
        if (
            (old is None or replacing)
            and len(original.units) == 1
            and original.stem == original.units[0].prompt
        ):
            original = original.model_copy(update={"stem": ""})
        draft = Draft(original=original)
        if old and not replacing:
            expected = old.draft.corrected(command.edits)
            # 改字以本地修订为准，模型只提供完整性及归属意见。其他局部操作不得错套旧图。
            changed = expected.original.units != original.units
            if command.edits:
                draft = expected.model_copy(
                    update={
                        "original": expected.original.model_copy(
                            update={
                                "gaps": gaps,
                                "scope_decision": original.scope_decision,
                                "reason": original.reason,
                            }
                        )
                    }
                )
            elif changed and (
                old.view.picture_descriptions
                or old.draft.edits
                or old.view.image_id != command.image_id
            ):
                positions.append(_keep(old))
                continue
            else:
                try:
                    draft = draft.corrected(old.draft.edits)
                except ValueError:
                    positions.append(_keep(old))
                    continue
            if draft.original.stem != original.stem or draft.original.units != original.units:
                changes.append("识别文字与更正不一致，已保留你的更正，请再次核对。")
                draft = draft.model_copy(
                    update={
                        "original": draft.original.model_copy(
                            update={
                                "scope_decision": "uncertain",
                                "reason": "更正后需要重新确认课程归属。",
                            }
                        )
                    }
                )
            if expected.original.stem != draft.original.stem:
                changes.append("公共题干有变化。")
            if expected.original.units != draft.original.units:
                changes.append("小问或选项有变化。")
        item = draft.original
        labels = [p.description for p in sorted(item.pictures, key=lambda p: p.unit)]
        try:
            render = item.model_copy(update={"gaps": []})
            if item.pictures:
                render.model_copy(update={"pictures": []}).to_card(crop)
            if command.edits:
                render = render.model_copy(update={"pictures": []})
                labels = []
            card = render.to_card(crop)
            if old and not replacing:
                labels = _retain_pictures(card, labels, old.view)
                card = QuestionCard.model_validate_json(card.model_dump_json())
        except ValueError:
            if old and not replacing:
                positions.append(_keep(old))
                continue
            card, labels = None, []
            gaps.append("小问、选项或配图不完整，请重新框选。")
        view = RecognitionCandidate(
            candidate_id=old.view.candidate_id if old else uuid5(work, str(index)),
            revision=old.view.revision if old else 1,
            image_id=command.image_id,
            box=old.view.box if old and command.edits else page_box(item.box, region),
            title=item.title,
            card=card,
            picture_descriptions=labels,
            gaps=gaps,
            scope_decision=item.scope_decision,
            reason=item.reason,
            state="ready",
            changes=changes,
        )
        if not gaps:
            try:
                view.clean().content()
            except ValueError:
                view = view.model_copy(update={"gaps": ["题面或配图未通过检查，请重新框选。"]})
        positions.append(Position(view=view, draft=draft))
    return positions
