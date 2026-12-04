"""ParseDocument — 문서 파일에서 **글 위주의 요소**를 뽑는다(doc2chunk 추출 단계).

문서 도구는 이것 하나다. 예전의 편집 도구 묶음(DocGuide·DocEdit·DocBuild … edit2docs 기반)은
2026-09-30 에 걷어 냈다 — 에이전트는 문서를 **읽기만** 한다.

무엇을 주고 무엇을 주지 않는가
------------------------------
xgen-doc2chunk 의 ``DocumentProcessor.extract_text`` 를 부른다(청크로 자르는 단계는 쓰지 않는다).
결과는 **글이 중심인 표현**이다:

- 본문 글, 페이지·슬라이드·시트 구분 표식(``[Page Number: N]`` · ``[Slide Number: N]`` · ``[Sheet: …]``)
- 표는 글로 옮긴 모양(HTML ``<table>`` 이나 마크다운), 차트는 ``[chart]…[/chart]`` 글
- 이미지: 이 턴의 모델이 그림을 보면(``MODEL_VISION_KEY``, Read 와 같은 판단) 그림 자리는 ``[Image #n]`` 이고
  그림은 결과에 **그림 그대로** 붙는다 — 모델이 직접 본다(4.112.0). 못 보는 모델이면 호스트의 그림 읽기
  함수(``ToolContext.extras["image_reader"]``)가 그 자리에 그림에서 읽은 글과 설명을 넣는다(4.104.0, XGEN 은
  파일 저장소 그림 처리와 같은 VLM · 같은 결과). 둘 다 아니면 ``[Image]`` 자리표시
- 문서 메타데이터(제목·작성자·날짜 등, 있으면)

**원본의 전체 구조가 아니다** — 글꼴·서식·위치·레이아웃·병합 규칙·도형·주석 등은 담지 않는다.
그래서 이 결과로 원본을 다시 만들거나 고칠 수 없다. 모델에게도 그렇게 말한다(설명).

파일은 런타임의 파일 경로 하나(:func:`xgen_agent_runtime.tools.fs.tool_fs`)로 읽는다 — 샌드박스가
붙어 있으면 러너 세션에서, 아니면 이 파드의 작업 폴더에서. 추출은 CPU 를 오래 쓸 수 있어(PDF·HWP)
스레드에서 돈다.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import re
import tempfile
import threading
from pathlib import PurePosixPath
from typing import Any, Callable, Dict, List, Optional, Tuple

from xgen_agent_runtime.core.images import bound_image
from xgen_agent_runtime.tools.base import Tool, ToolCapabilities, ToolContext, ToolResult
from xgen_agent_runtime.tools.built_in.read_tool import MODEL_VISION_KEY

#: 한 번에 돌려주는 글자 수. 넘으면 offset 으로 다음 부분을 읽게 한다.
DEFAULT_LIMIT = 40_000
MAX_LIMIT = 200_000

#: doc2chunk 가 이미지 자리에 남기는 표식 — 경로는 이 호출의 임시 폴더라 호출이 끝나면 없다.
_IMAGE_TAG = re.compile(r"\[Image:[^\]]*\]")
#: 경로를 꺼내는 꼴(``_IMAGE_TAG`` 와 같은 표식).
_IMAGE_PATH = re.compile(r"\[Image:([^\]]*)\]")

#: 한 번에 읽는 그림 수(같은 그림은 하나로 센다). 넘은 그림은 ``[Image]`` 로 둔다.
MAX_IMAGES = 30
#: 그림 하나의 크기 상한. 넘으면 읽지 않는다.
MAX_IMAGE_BYTES = 20 * 1024 * 1024
#: 동시에 부르는 그림 읽기 수.
_READ_CONCURRENCY = 4
#: 그림을 보는 모델에게 한 번의 결과로 붙이는 그림 수. 넘은 그림은 더 작은 부분을 읽으면 붙는다.
MAX_SHOWN_IMAGES = 16
#: 붙이는 그림의 긴 변 상한(Read 와 같다).
_IMAGE_MAX_EDGE = 1568

#: 문서 형식이 아닌데 이 도구로 오면 Read 가 낫다고 알려 줄 확장자.
_PLAIN_TEXT = frozenset({"txt", "md", "markdown", "log"})


#: 추출은 프로세스 전체에서 한 번에 하나만 돈다. PDF 를 여는 pypdfium2(PDFium)는 스레드 안전하지
#: 않다 — dev 10-02: 모델이 ToolBatch 로 PDF 두 개를 동시에 읽자 글자가 깨졌고(``æîô WHÅçL…``),
#: 그 뒤 같은 프로세스에서는 하나씩 읽어도 "broken document" 가 났다. 같은 파일 둘을 스레드 넷으로
#: 동시에 추출하면 프로세스가 Segmentation fault 로 죽는다(워크플로 서버 전체가 내려간다).
#: 추출은 몇 초짜리라 줄 세워도 비용이 작고, 다른 형식의 파서도 같은 처지일 수 있어 형식과
#: 상관없이 잠근다. 다른 세션의 추출과도 겹치면 안 되므로 도구 인스턴스가 아니라 모듈에 둔다.
_EXTRACT_LOCK = threading.Lock()


def _load_processor(image_directory: str) -> Any:
    from xgen_doc2chunk import DocumentProcessor

    return DocumentProcessor(image_directory=image_directory)


def _extract(local_path: str, extension: str) -> str:
    """doc2chunk 추출 — 청크 없이 글만. 지원하지 않는 형식이면 ValueError."""
    return _extract_with_images(local_path, extension, keep_images=False)[0]


def _extract_with_images(
    local_path: str, extension: str, keep_images: bool = True
) -> Tuple[str, Dict[str, bytes]]:
    """``_extract`` 와 같고, ``keep_images`` 면 그림 표식의 그림 바이트를 임시 폴더가 지워지기 전에 읽어
    함께 돌려준다(``{표식 경로: 바이트}``, 서로 다른 그림 최대 ``MAX_IMAGES``)."""
    with _EXTRACT_LOCK, tempfile.TemporaryDirectory(prefix="xgen-parse-img-") as image_dir:
        processor = _load_processor(image_dir)
        if not processor.is_supported(extension):
            raise ValueError(f"unsupported file type: .{extension}")
        text = processor.extract_text(
            local_path,
            file_extension=extension,
            extract_metadata=True,
            ocr_processing=False,
        )
        images: Dict[str, bytes] = {}
        if keep_images and text:
            seen = set()
            for path in _IMAGE_PATH.findall(text):
                if path in images or len(seen) >= MAX_IMAGES:
                    continue
                try:
                    if os.path.getsize(path) > MAX_IMAGE_BYTES:
                        continue
                    with open(path, "rb") as handle:
                        data = handle.read()
                except OSError:
                    continue
                digest = hashlib.sha256(data).hexdigest()
                if digest in seen:
                    images[path] = data
                    continue
                seen.add(digest)
                images[path] = data
        return text, images


async def _read_images(
    text: str, images: Dict[str, bytes], reader: Callable[..., Optional[str]]
) -> str:
    """그림 표식 자리에 그림 읽기 결과를 넣는다. 읽지 못한 그림은 ``[Image]`` 로 둔다.

    같은 그림(같은 바이트)은 한 번만 읽는다. 그림 번호는 문서에 처음 나온 순서다.
    """
    order: List[str] = []
    by_digest: Dict[str, str] = {}
    path_digest: Dict[str, str] = {}
    for path, data in images.items():
        digest = hashlib.sha256(data).hexdigest()
        path_digest[path] = digest
        if digest not in by_digest:
            by_digest[digest] = path
            order.append(digest)
    gate = asyncio.Semaphore(_READ_CONCURRENCY)
    results: Dict[str, Optional[str]] = {}

    async def one(digest: str) -> None:
        path = by_digest[digest]
        async with gate:
            try:
                results[digest] = await asyncio.to_thread(
                    reader, images[path], PurePosixPath(path).name
                )
            except Exception:  # noqa: BLE001 - 그림 하나의 실패는 그 자리를 [Image] 로 둔다
                results[digest] = None

    await asyncio.gather(*(one(digest) for digest in order))
    numbers = {digest: n for n, digest in enumerate(order, 1)}

    def place(match: "re.Match[str]") -> str:
        digest = path_digest.get(match.group(1))
        found = results.get(digest) if digest else None
        if not found:
            return "[Image]"
        return str(found).replace("[그림 1", f"[그림 {numbers[digest]}", 1)

    return _IMAGE_PATH.sub(place, text)


def _number_images(text: str, images: Dict[str, bytes]) -> Tuple[str, List[Tuple[int, bytes]]]:
    """그림을 보는 모델용: 그림 표식을 ``[Image #n]`` 으로 바꾸고 ``[(n, 바이트)]`` 를 돌려준다.

    같은 그림(같은 바이트)은 같은 번호다. 번호는 문서에 처음 나온 순서다. 바이트가 없는 표식(상한을
    넘어 읽지 않은 그림)은 ``[Image]`` 로 둔다.
    """
    numbers: Dict[str, int] = {}
    shown: List[Tuple[int, bytes]] = []

    def place(match: "re.Match[str]") -> str:
        data = images.get(match.group(1))
        if data is None:
            return "[Image]"
        digest = hashlib.sha256(data).hexdigest()
        if digest not in numbers:
            numbers[digest] = len(numbers) + 1
            shown.append((numbers[digest], data))
        return f"[Image #{numbers[digest]}]"

    return _IMAGE_PATH.sub(place, text), shown


def _attach_images(page: str, shown: List[Tuple[int, bytes]]) -> Any:
    """이 부분(``page``)에 나온 그림을 결과에 그림 블록으로 붙인다. 붙일 그림이 없으면 글 그대로.

    한 번에 ``MAX_SHOWN_IMAGES`` 장까지. 넘은 그림과 풀지 못한 그림은 번호를 글로 알린다.
    """
    blocks: List[Dict[str, Any]] = []
    over: List[int] = []
    broken: List[int] = []
    for number, data in shown:
        marker = f"[Image #{number}]"
        if marker not in page:
            continue
        if len(blocks) // 2 >= MAX_SHOWN_IMAGES:
            over.append(number)
            continue
        try:
            sent, mime = bound_image(data, max_edge=_IMAGE_MAX_EDGE)
        except ValueError:
            broken.append(number)
            continue
        blocks.append({"type": "text", "text": marker})
        blocks.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": mime,
                    "data": base64.b64encode(sent).decode("ascii"),
                },
            }
        )
    notes: List[str] = []
    if blocks:
        notes.append(
            "[The document's images in this part are attached below, each labelled as in the text.]"
        )
    if over:
        listed = ", ".join(f"#{n}" for n in over)
        notes.append(
            f"[Images {listed} are in this part but not attached (at most {MAX_SHOWN_IMAGES} per call): "
            "call ParseDocument again with a smaller limit to see them.]"
        )
    if broken:
        listed = ", ".join(f"#{n}" for n in broken)
        notes.append(f"[Images {listed} could not be decoded.]")
    if not notes:
        return page
    text = page + "\n" + "\n".join(notes)
    return [{"type": "text", "text": text}, *blocks] if blocks else text


class ParseDocumentTool(Tool):
    """문서 파일의 글과 단순 요소를 뽑는다 — 편집·재구성용이 아니다."""

    @property
    def name(self) -> str:
        return "ParseDocument"

    @property
    def description(self) -> str:
        return (
            "Extract the TEXT of a document file — PDF, Word (docx/doc), PowerPoint (pptx/ppt), "
            "Excel (xlsx/xls), HWP/HWPX, RTF, CSV/TSV, HTML and similar. Returns text-centric "
            "content only: the body text with page/slide/sheet markers, tables rendered as text "
            "(HTML or markdown), chart data as text, the document's images (attached as images labelled "
            "[Image #n] when your model can see images; otherwise each image's text and description "
            "when the server can read images, or [Image] placeholders) and document metadata. "
            "It is NOT the full document structure: fonts, formatting, positions, layout and shapes "
            "are not returned, so the result cannot be used to rebuild or edit the file. "
            "Long results come in parts: pass offset to continue. For plain text or code files use Read."
        )

    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path of the document file."},
                "offset": {
                    "type": "integer",
                    "description": "Character offset to start from (0 = beginning). Use the value the "
                    "previous call reported to read the next part.",
                },
                "limit": {
                    "type": "integer",
                    "description": f"Maximum characters to return (default {DEFAULT_LIMIT}).",
                },
            },
            "required": ["file_path"],
        }

    @property
    def input_aliases(self) -> Dict[str, Tuple[str, ...]]:
        """모델이 ``path`` 로 불러도 받는다(다른 파일 도구의 옛 이름). 스키마에는 싣지 않는다."""
        return {"file_path": ("path",)}

    def capabilities(self, input: Dict[str, Any]) -> ToolCapabilities:  # noqa: A002
        # 결과를 이 도구가 나눠 준다(offset·limit) — 큰 결과 저장 한도는 한 번에 줄 수 있는 최대로.
        return ToolCapabilities(
            concurrency_safe=True, read_only=True, max_result_chars=MAX_LIMIT + 2_000
        )

    async def execute(self, input: Dict[str, Any], context: ToolContext) -> ToolResult:  # noqa: A002
        from xgen_agent_runtime.tools.fs import FsAccessError, tool_fs

        raw = str((input or {}).get("file_path") or "").strip()
        if not raw:
            return ToolResult(content="file_path is required.", is_error=True)
        offset = _int(input.get("offset"), 0, low=0)
        limit = _int(input.get("limit"), DEFAULT_LIMIT, low=1, high=MAX_LIMIT)
        fs = tool_fs(context)
        try:
            resolved = fs.resolve(raw)
        except (FsAccessError, PermissionError) as exc:
            return ToolResult(content=f"Access denied: {exc}", is_error=True)
        except ValueError as exc:
            return ToolResult(content=f"File not found: {exc}", is_error=True)
        name = PurePosixPath(resolved).name
        extension = PurePosixPath(name).suffix.lstrip(".").lower()
        if not extension:
            return ToolResult(
                content=f"{name} has no file extension, so its format is unknown.", is_error=True
            )
        # 그림을 보는 모델은 문서 속 그림도 직접 본다 — 그림 읽기 모델(VLM)로 글로 바꾸지 않는다.
        vision = (
            bool((context.metadata or {}).get(MODEL_VISION_KEY)) if context is not None else False
        )
        reader = (
            (context.extras or {}).get("image_reader")
            if context is not None and not vision
            else None
        )
        reader = reader if callable(reader) else None
        try:
            async with fs.materialize(raw) as local:
                text, images = await asyncio.to_thread(
                    _extract_with_images, str(local), extension, vision or reader is not None
                )
        except FileNotFoundError:
            return ToolResult(content=f"File not found: {resolved}", is_error=True)
        except IsADirectoryError:
            return ToolResult(content=f"{resolved} is a directory, not a file.", is_error=True)
        except ValueError as exc:
            return ToolResult(content=f"Cannot parse {name}: {exc}", is_error=True)
        except ImportError:
            return ToolResult(
                content="The document parser is not installed on this server.", is_error=True
            )
        except Exception as exc:  # noqa: BLE001 — 깨진 파일은 모델이 읽을 사유로 돌려준다
            return ToolResult(
                content=f"Could not parse {name}: {type(exc).__name__}: {exc}", is_error=True
            )
        shown: List[Tuple[int, bytes]] = []
        if vision and images:
            text, shown = _number_images(text or "", images)
        elif reader is not None and images:
            text = await _read_images(text or "", images, reader)
        text = _IMAGE_TAG.sub("[Image]", text or "")
        page = _page(name, text, offset, limit, extension)
        return ToolResult(
            content=_attach_images(page, shown) if shown else page,
            metadata={
                "file": resolved,
                "chars": len(text),
                "offset": offset,
            },
        )


def _int(value: Any, default: int, *, low: int, high: Optional[int] = None) -> int:
    try:
        number = int(value) if value is not None else default
    except (TypeError, ValueError):
        number = default
    number = max(low, number)
    return min(high, number) if high is not None else number


def _page(name: str, text: str, offset: int, limit: int, extension: str) -> str:
    """머리 한 줄(무엇이 담겼는지) + 요청한 부분 + 이어 읽기 안내."""
    total = len(text)
    head = (
        f"[ParseDocument: {name} — text-centric extraction (text, page/slide/sheet markers, tables as "
        f"text, image markers); not the full document structure or formatting]"
    )
    if not text.strip():
        return (
            head
            + "\n(No text was found. A scanned or image-only document has no extractable text.)"
        )
    part = text[offset : offset + limit]
    lines = [head]
    if offset or offset + limit < total:
        end = min(total, offset + limit)
        lines.append(f"[chars {offset}-{end} of {total}]")
    lines.append(part)
    if offset + limit < total:
        lines.append(
            f"[{total - (offset + limit)} more characters: call ParseDocument again with offset={offset + limit}]"
        )
    if extension in _PLAIN_TEXT:
        lines.append("[This is a plain text file — Read shows it with line numbers.]")
    return "\n".join(lines)


__all__ = ["ParseDocumentTool", "DEFAULT_LIMIT", "MAX_LIMIT"]
