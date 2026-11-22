"""Current deck and formal report stay byte-identifiable."""

import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PPTX_SHA = "f2a9bad7ad8e56a4eedc6cc3ad571aa5479439a11286fa86fc141d98208df406"
PDF_SHA = "1aaa362c2498f81b68be7acb9679db31256e2290cbabee7c2e8e56c751a4ec88"
REPORT_PDF_SHA = "8b41374fd4965a64b0c50960d6a4fc64e01ebf4c16b09e25b8ae4ab6dd2dbd1c"
VIDEO_SHA = "11432726bc5380c935624f8af439affd537a4676106b28cf893b5647a89f5cc6"
POSTER_SHA = "e53fe62531ed410a734f79ed2c74eb17547f0ae1a0da5d5b1dfe5fd20b69a525"
EMBEDDED_MP4_PART = "ppt/media/media1.mp4"
EMBEDDED_POSTER_PART = "ppt/media/image3.png"
VIDEO_DURATION_SECONDS = 60.0


def mp4_duration_seconds(data: bytes) -> float:
    """Read movie-header duration from an ISO BMFF / MP4 buffer."""

    def boxes(buf: bytes, start: int, end: int):
        i = start
        while i + 8 <= end:
            size = int.from_bytes(buf[i : i + 4], "big")
            typ = buf[i + 4 : i + 8]
            if size == 1:
                if i + 16 > end:
                    break
                size = int.from_bytes(buf[i + 8 : i + 16], "big")
                hdr = 16
            elif size == 0:
                size = end - i
                hdr = 8
            else:
                hdr = 8
            if size < hdr or i + size > end:
                break
            yield typ, i + hdr, i + size
            i += size

    def walk(buf: bytes, start: int, end: int):
        for typ, payload, box_end in boxes(buf, start, end):
            if typ in {b"moov", b"trak", b"mdia"}:
                yield from walk(buf, payload, box_end)
            elif typ == b"mvhd":
                yield buf[payload:box_end]

    mvhds = list(walk(data, 0, len(data)))
    assert mvhds, "mp4 has no mvhd box"
    body = mvhds[0]
    version = body[0]
    if version == 1:
        timescale = int.from_bytes(body[20:24], "big")
        duration = int.from_bytes(body[24:32], "big")
    else:
        timescale = int.from_bytes(body[12:16], "big")
        duration = int.from_bytes(body[16:20], "big")
    assert timescale > 0
    return duration / timescale


def test_final_deck_has_nine_slides_and_is_not_the_old_template():
    deck = ROOT / "docs/presentation/final/slides.pptx"
    slides_pdf = ROOT / "docs/presentation/final/slides.pdf"
    template = ROOT / "docs/presentation/slides/G14-LongLLMLingua-template.pptx"
    assert hashlib.sha256(deck.read_bytes()).hexdigest() == PPTX_SHA
    assert hashlib.sha256(slides_pdf.read_bytes()).hexdigest() == PDF_SHA
    assert deck.read_bytes() != template.read_bytes()
    with ZipFile(deck) as archive:
        slides = [name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
        blob = b"\n".join(archive.read(name) for name in archive.namelist() if name.endswith(".xml"))
    assert len(slides) == 9
    # Visible slides are the final complete deck: P8 is the Mistral 7B CPU case,
    # not a QA-EM table and not a "CPU extension" title page.
    assert "本地压缩实测".encode("utf-8") in blob
    assert "Wilhelm Conrad Röntgen".encode("utf-8") in blob
    assert b"1629" in blob
    assert b"806" in blob
    assert "本例4×满足预算，但未保留完整姓名。".encode("utf-8") in blob
    assert b"stage3-main" in blob
    assert b"stage3-pilot-as-run" not in blob


def test_saved_pilot_snapshot_is_readable_and_split_is_pilot():
    assert not (ROOT / "configs/stage3-pilot-as-run.json").exists()
    text = (ROOT / "reports/stage3-main/run.json").read_text()
    assert '"split": "pilot"' in text
    order = (ROOT / "docs/presentation/04-speaker-map.md").read_text()
    assert "1、2、3、4、5、8、6、9、7" in order


def test_formal_report_is_present_with_fifteen_pages():
    report = ROOT / "docs/presentation/report/report.pdf"
    assert report.is_file()
    assert (ROOT / "docs/presentation/report/report.docx").is_file()
    assert (ROOT / "docs/presentation/report/report.md").is_file()
    assert (ROOT / "docs/presentation/report/SOURCES.md").is_file()
    assert hashlib.sha256(report.read_bytes()).hexdigest() == REPORT_PDF_SHA
    info = (ROOT / "docs/presentation/report/pdfinfo.txt").read_text()
    assert "Pages:           15" in info


def test_pptx_embeds_unique_core_video_without_external_media():
    deck = ROOT / "docs/presentation/final/slides.pptx"
    evidence = ROOT / "evidence/core-evidence-60s.mp4"
    assert hashlib.sha256(evidence.read_bytes()).hexdigest() == VIDEO_SHA
    with ZipFile(deck) as archive:
        names = archive.namelist()
        mp4_parts = [name for name in names if name.lower().endswith(".mp4")]
        assert mp4_parts == [EMBEDDED_MP4_PART]
        embedded = archive.read(EMBEDDED_MP4_PART)
        assert hashlib.sha256(embedded).hexdigest() == VIDEO_SHA
        assert hashlib.sha256(archive.read(EMBEDDED_POSTER_PART)).hexdigest() == POSTER_SHA
        xml_parts = [name for name in names if name.endswith(".xml") or name.endswith(".rels")]
        video_targets = []
        for name in xml_parts:
            data = archive.read(name)
            assert b"file:///workspace" not in data
            for rel in re.finditer(rb"<Relationship\b[^>]*>", data):
                tag = rel.group(0)
                if b'TargetMode="External"' in tag and (
                    b"/video" in tag or b"/media" in tag or b".mp4" in tag
                ):
                    raise AssertionError(f"external media relationship in {name}: {tag!r}")
                if b"/relationships/video" in tag or b"/relationships/media" in tag:
                    assert b'TargetMode="External"' not in tag
                    match = re.search(rb'Target="([^"]+)"', tag)
                    assert match is not None
                    video_targets.append(match.group(1).decode("utf-8"))
        assert video_targets, "expected internal video or media relationships"
        # Targets are written as ../media/media1.mp4 from slide rels (embedded part name).
        assert all(target.endswith("media/media1.mp4") for target in video_targets)
        assert len(set(video_targets)) == 1


def test_core_evidence_video_duration_is_sixty_seconds():
    evidence = (ROOT / "evidence/core-evidence-60s.mp4").read_bytes()
    assert hashlib.sha256(evidence).hexdigest() == VIDEO_SHA
    duration = mp4_duration_seconds(evidence)
    assert abs(duration - VIDEO_DURATION_SECONDS) < 1e-6
    with ZipFile(ROOT / "docs/presentation/final/slides.pptx") as archive:
        embedded = archive.read(EMBEDDED_MP4_PART)
    assert abs(mp4_duration_seconds(embedded) - VIDEO_DURATION_SECONDS) < 1e-6
    verify = (ROOT / "evidence/core-evidence-verify.json").read_text()
    assert '"duration_seconds": 60.0' in verify or '"duration_seconds": 60' in verify


def test_slides_pdf_is_static_and_has_no_workspace_video_links():
    data = (ROOT / "docs/presentation/final/slides.pdf").read_bytes()
    assert hashlib.sha256(data).hexdigest() == PDF_SHA
    assert b"file:///workspace" not in data
    assert b"file://" not in data
    assert b"/Movie" not in data
    assert b"/RichMedia" not in data
    assert b".mp4" not in data
