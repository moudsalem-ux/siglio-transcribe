from app.evaluate import edit_distance, evaluate, normalize


def test_edit_distance():
    assert edit_distance("kitten", "sitting") == 3


def test_corpus_wer():
    result = evaluate([{"reference":"one two three", "hypothesis":"one four three"},
                       {"reference":"hello", "hypothesis":"hello world"}])
    assert result["wer"] == .5


def test_arabic_normalization():
    assert normalize("أَهْلاً، يا دنيا!", True) == "اهلا يا دنيا"


def test_empty_reference():
    assert evaluate([{"reference":"", "hypothesis":"extra"}])["wer"] is None
