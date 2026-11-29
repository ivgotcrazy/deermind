"""Check local sample responses against the current student GET contracts."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012


def main():
    folder = Path(__file__).resolve().parent
    root = next(p for p in folder.parents if (p / "src/m1/contracts").is_dir())
    api = json.loads((root / "src/m1/contracts/generated/http/openapi.json").read_text("utf-8"))
    samples = (folder / "mock-responses.js").read_text("utf-8").strip()
    responses = json.loads(samples.removeprefix("const mockResponses = ").removesuffix(";"))
    uri = "urn:deermind:openapi"
    registry = Registry().with_resource(uri, Resource(contents=api, specification=DRAFT202012))
    sys.path.insert(0, str(root / "src/m1/server/src"))
    from deermind.spaces.interaction.task_facts import SubmissionFact

    raw = (folder / "mock-submissions.js").read_text("utf-8").strip()
    records = json.loads(raw.removeprefix("const mockSubmissions = ").removesuffix(";"))
    submissions = {r["submission_id"]: SubmissionFact.model_validate_json(json.dumps(r)) for r in records}
    for url, body in responses.items():
        route = urlsplit(url)
        scope_route = "/evaluation/" in route.path or route.path.endswith("/conversation")
        pattern = re.sub(r"/[0-9a-f-]{36}(?=/|$)", "/{scope_id}" if scope_route else "/{space_id}", route.path)
        op = api["paths"][pattern]["get"]
        ref = f"{uri}#/paths/{pattern.replace('/', '~1')}/get/responses/200/content/application~1json/schema"
        Draft202012Validator({"$ref": ref}, registry=registry, format_checker=FormatChecker()).validate(body)
        query = parse_qs(route.query)
        assert set(query) <= {p["name"] for p in op["parameters"]}
        if pattern.endswith("/basis"):
            assert body["view"] == query["view"][0]
            if body["view"] == "target":
                assert body["basis_ref"]["id"] == query["result_id"][0]
            else:
                assert body["evidence"]["evidence_id"] == query["evidence_id"][0]
                for quote in body["evidence"]["source_spans"]:
                    record = submissions[quote["ref"]["record_id"]]
                    assert str(record.event_ref) == quote["ref"]["event_id"]
                    assert str(record.scope_id) in route.path and quote["quote"] in record.answer["text"]
        if query.get("view") == ["messages"]:
            assert body["items"][0]["message_id"] == query["anchor_message_id"][0]
            assert all(m["activity_ref"]["activity_id"] == query["activity_ref"][0] for m in body["items"])
        if pattern.endswith("/book"):
            for page in body["tree"]["pages"]:
                image = folder / "sample-pages" / (page["page_id"] + ".jpg")
                assert image.read_bytes().startswith(bytes.fromhex("FFD8FF")), image
    print(f"{len(responses)} responses match the student GET contracts and all original page images exist.")


if __name__ == "__main__":
    main()
