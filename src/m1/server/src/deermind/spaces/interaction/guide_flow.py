"""学习目标固定教学方法。程序提供四种活动通用的开始、交流、退出边界。"""

from deermind.abstractions.events import Ref
from deermind.product.public.catalog import ActivityGuide
from deermind.spaces.interaction.public import (
    Action,
    ActivityType,
    BindingDefinition,
    BlueprintDefinition,
    BlueprintNode,
    ConfigView,
    Fallback,
    LocalBinding,
    ResolvedActivityConfig,
    Transition,
)


def guide_config(kind: ActivityType, guide: ActivityGuide, reference: Ref) -> ConfigView | None:
    """将目标固定的已发布指引绑定到对应活动，身份、类型或版本不符时返回空。"""
    names = {
        "explanation": "explanation",
        "question_answer": "question",
        "detection": "detection",
        "free_chat": "chat",
    }
    if (
        reference.owner != "product"
        or reference.type != "activity_guide"
        or reference.id != str(guide.id)
        or guide.activity != names[kind]
        or guide.status != "published"
        or reference.revision != guide.version
    ):
        return None
    actions: list[Action] = ["reply", "clarify", "wait_input", "pause", "finish"]
    if kind in {"question_answer", "explanation"}:
        actions.extend(["start_child", "prepare_detection", "switch"])
    if kind == "detection":
        actions.extend(["start_detection", "continue_detection", "record_answer", "start_child"])
    nodes = [
        BlueprintNode(
            node_id=key,
            name=name,
            purpose=name,
            required_inputs=[],
            execution_guidance="按当前学习目标选定的活动说明回应。",
            outputs=[],
            allowed_actions=actions if key == "work" else [],
            fallback=Fallback(action="clarify", explanation="你想接着哪一部分学？"),
        )
        for key, name in (("start", "开始"), ("work", "交流"), ("end", "结束"))
    ]
    edges = [
        Transition(
            transition_id="enter",
            source_node_id="start",
            target_node_id="work",
            when="on_enter",
            order=1,
            required_facts=[],
            evidence_required=False,
        ),
        Transition(
            transition_id="leave",
            source_node_id="work",
            target_node_id="end",
            when="on_control",
            order=1,
            required_facts=[],
            evidence_required=False,
        ),
    ]
    definition = ResolvedActivityConfig(
        activity_type=kind,
        blueprint_ref=Ref(owner="interaction", type="activity_flow", id=kind, version=1),
        binding_ref=reference,
        blueprint=BlueprintDefinition(activity_type=kind, nodes=nodes, transitions=edges),
        binding=BindingDefinition(
            activity_type=kind, activity=LocalBinding(rule_ids=[], strategy_ids=[]), nodes={}
        ),
        rules=[],
        strategies=[],
    )
    return ConfigView(config_ref=reference, definition=definition, gaps=[], usage_refs=[])
