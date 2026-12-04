"""ParseDocument 추출 직렬화 — doc2chunk 없이도 돈다(가짜 처리기)."""

from __future__ import annotations


# ── 추출은 프로세스에서 한 번에 하나 (4.81.1) ────────────────────────────────
#
# dev 10-02: 모델이 ToolBatch 로 PDF 두 개를 동시에 읽자 글자가 깨졌고, 그 뒤엔 하나씩 읽어도
# "broken document". pypdfium2(PDFium)는 스레드 안전하지 않다 — 같은 PDF 둘을 스레드 넷으로
# 동시에 추출하면 프로세스가 Segmentation fault 로 죽었다(워크플로 서버 전체).


def test_concurrent_extractions_never_overlap(monkeypatch):
    import threading
    import time

    from xgen_agent_runtime.tools.built_in import parse_document_tool as m

    state = {"inside": 0, "peak": 0}
    guard = threading.Lock()

    class _Processor:
        def is_supported(self, extension):
            return True

        def extract_text(self, path, **kwargs):
            with guard:
                state["inside"] += 1
                state["peak"] = max(state["peak"], state["inside"])
            time.sleep(0.02)
            with guard:
                state["inside"] -= 1
            return f"text of {path}"

    monkeypatch.setattr(m, "_load_processor", lambda image_directory: _Processor())
    out: list = []
    threads = [
        threading.Thread(target=lambda i=i: out.append(m._extract(f"/tmp/{i}.pdf", "pdf")))
        for i in range(6)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(out) == sorted(f"text of /tmp/{i}.pdf" for i in range(6))
    assert state["peak"] == 1


# ── 그림 읽기 함수(4.104.0) ──────────────────────────────────────────────────
#
# 호스트가 ``extras["image_reader"]`` 를 주면 그림 자리에 그림에서 읽은 글이 들어간다. XGEN 은 파일
# 저장소 그림 처리와 같은 VLM · 같은 결과를 준다. 없으면 예전처럼 ``[Image]``.


def _fake_document(monkeypatch, tmp_path, images):
    from xgen_agent_runtime.tools.built_in import parse_document_tool as m

    class _Processor:
        def __init__(self, image_directory):
            self.dir = image_directory

        def is_supported(self, extension):
            return True

        def extract_text(self, path, **kwargs):
            parts = ["[Page Number: 1]", "본문"]
            for n, data in enumerate(images):
                where = f"{self.dir}/img{n}.png"
                with open(where, "wb") as handle:
                    handle.write(data)
                parts.append(f"[Image:{where}]")
            return "\n".join(parts)

    monkeypatch.setattr(m, "_load_processor", lambda image_directory: _Processor(image_directory))
    (tmp_path / "doc.pdf").write_bytes(b"%PDF")
    return m


def _run(tmp_path, extras):
    import asyncio

    from xgen_agent_runtime.tools.base import ToolContext
    from xgen_agent_runtime.tools.built_in.parse_document_tool import ParseDocumentTool
    from xgen_agent_runtime.tools.fs import LocalFS

    ctx = ToolContext(session_id="s", working_dir=str(tmp_path), fs=LocalFS(str(tmp_path), [str(tmp_path)]),
                      extras=extras)
    return asyncio.run(ParseDocumentTool().execute({"file_path": "doc.pdf"}, ctx))


def test_with_an_image_reader_each_image_is_read_once_and_numbered(monkeypatch, tmp_path):
    _fake_document(monkeypatch, tmp_path, [b"chart", b"logo", b"chart"])
    calls = []

    def reader(data, name):
        calls.append(data)
        if data == b"logo":
            return None  # 읽지 못한 그림은 [Image] 로 남는다
        return "[그림 1 · 차트]\n받아 적은 글: Q3 12.5"

    out = _run(tmp_path, {"image_reader": reader})
    assert not out.is_error, out.content
    assert sorted(calls) == [b"chart", b"logo"]  # 같은 그림은 한 번만
    assert out.content.count("받아 적은 글: Q3 12.5") == 2 and "[Image]" in out.content
    assert "/img" not in out.content  # 임시 경로는 남기지 않는다


def test_without_an_image_reader_images_stay_placeholders(monkeypatch, tmp_path):
    _fake_document(monkeypatch, tmp_path, [b"chart"])
    out = _run(tmp_path, {})
    assert "[Image]" in out.content and "받아 적은" not in out.content


# ── 그림을 보는 모델은 문서 속 그림도 직접 본다 (4.112.0) ────────────────────
#
# 2026-12-04 dev: 그림을 보는 Claude Code 모델(XGEN Gateway)로 PPT 를 읽어도 그 속 그림은 그림 읽기
# 모델(VLM)로 글로 바뀌어 왔다 — VLM 이 잘못 설정돼 있으면 모델은 그림을 전혀 몰랐다. 모델이 그림을
# 보면 Read 처럼 그림을 그대로 붙이고, VLM 은 부르지 않는다.


def _png(color):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(buf, "PNG")
    return buf.getvalue()


def _run_vision(tmp_path, extras, limit=None):
    import asyncio

    from xgen_agent_runtime.tools.base import ToolContext
    from xgen_agent_runtime.tools.built_in.parse_document_tool import ParseDocumentTool
    from xgen_agent_runtime.tools.built_in.read_tool import MODEL_VISION_KEY
    from xgen_agent_runtime.tools.fs import LocalFS

    ctx = ToolContext(session_id="s", working_dir=str(tmp_path), fs=LocalFS(str(tmp_path), [str(tmp_path)]),
                      extras=extras)
    ctx.metadata[MODEL_VISION_KEY] = True
    tool_input = {"file_path": "doc.pdf", **({"limit": limit} if limit else {})}
    return asyncio.run(ParseDocumentTool().execute(tool_input, ctx))


def test_a_vision_model_gets_the_document_images_and_the_reader_is_not_called(monkeypatch, tmp_path):
    red, blue = _png("red"), _png("blue")
    _fake_document(monkeypatch, tmp_path, [red, blue, red])
    calls = []

    out = _run_vision(tmp_path, {"image_reader": lambda data, name: calls.append(data) or "읽은 글"})
    assert not out.is_error, out.content
    assert calls == []  # 그림 읽기 모델을 부르지 않는다
    text, *rest = out.content
    assert text["type"] == "text"
    assert text["text"].count("[Image #1]") == 2 and "[Image #2]" in text["text"]  # 같은 그림은 같은 번호
    assert "/img" not in text["text"] and "읽은 글" not in text["text"]
    assert [b["type"] for b in rest] == ["text", "image", "text", "image"]  # 같은 그림은 한 번만 붙는다
    assert [rest[0]["text"], rest[2]["text"]] == ["[Image #1]", "[Image #2]"]
    assert rest[1]["source"]["type"] == "base64" and rest[1]["source"]["media_type"] == "image/png"


def test_a_vision_model_gets_at_most_the_shown_limit_per_call(monkeypatch, tmp_path):
    from xgen_agent_runtime.tools.built_in import parse_document_tool as m

    monkeypatch.setattr(m, "MAX_SHOWN_IMAGES", 2)
    _fake_document(monkeypatch, tmp_path, [_png("red"), _png("blue"), _png("green")])
    out = _run_vision(tmp_path, {})
    text, *rest = out.content
    assert [b["text"] for b in rest if b["type"] == "text"] == ["[Image #1]", "[Image #2]"]
    assert "Images #3 are in this part but not attached" in text["text"]


def test_a_vision_model_is_told_about_an_image_that_cannot_be_decoded(monkeypatch, tmp_path):
    _fake_document(monkeypatch, tmp_path, [b"not an image"])
    out = _run_vision(tmp_path, {})
    assert isinstance(out.content, str)
    assert "[Image #1]" in out.content and "Images #1 could not be decoded" in out.content
