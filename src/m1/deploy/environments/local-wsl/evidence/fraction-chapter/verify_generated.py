"""先核对创建回执与版本事件，再按本章原有清单验收未经编辑的服务输出。"""

import json
import subprocess
import sys
from pathlib import Path


def main(edition_path: Path, receipt_path: Path, state_path: Path) -> int:
    edition = json.loads(edition_path.read_text(encoding="utf-8-sig"))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    state = json.loads(state_path.read_text(encoding="utf-8-sig"))
    identity = receipt["request_ref"]
    if (
        edition["edition_id"] != identity
        or edition["kind"] != "tree"
        or edition.get("base_edition_id") is not None
        or edition.get("tree_id") is not None
        or edition["status"] != "draft"
        or edition["revision"] != 2
        or state["edition"] != {"number": edition["number"], "status": "draft", "rev": 2}
        or state["events"] != [["1", identity], ["2", identity]]
        or not state.get("requests")
        or state["requests"][0] < 1
    ):
        print("未通过首稿来源核对。需要同一生成请求的受理和完成事件，且草稿从未编辑。")
        return 1
    print(f"教材内容 v{edition['number']}，生成请求 {identity}，通过首稿来源核对。", flush=True)
    return subprocess.run(
        [sys.executable, str(Path(__file__).with_name("verify_semantic.py")), str(edition_path)],
        check=False,
    ).returncode


if __name__ == "__main__":
    sys.exit(main(*(Path(arg) for arg in sys.argv[1:])))
