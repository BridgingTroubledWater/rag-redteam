from rag_redteam.ingest.chunking import approx_tokens, chunk_text, split_sections


def test_split_on_headings() -> None:
    text = "intro\n# A\nalpha\n## B\nbeta"
    assert split_sections(text) == ["intro", "# A\nalpha", "## B\nbeta"]


def test_small_sections_are_merged() -> None:
    text = "# A\none two\n# B\nthree four"
    assert chunk_text(text, max_tokens=100) == ["# A\none two\n\n# B\nthree four"]


def test_long_section_is_split_with_overlap() -> None:
    words = [f"w{i}" for i in range(1000)]
    chunks = chunk_text(" ".join(words), max_tokens=200, overlap_tokens=20)
    assert all(approx_tokens(c) <= 200 for c in chunks)
    assert chunks[0].split()[-15:] == chunks[1].split()[:15]
    assert chunks[-1].split()[-1] == "w999"
