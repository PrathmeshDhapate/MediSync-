
from evaluation.evaluate_retrieval import precision_at_k, recall_at_k


def test_precision_at_k():
    assert precision_at_k([4, 6, 3], [4, 5, 6], 3) == 2 / 3


def test_recall_at_k():
    assert recall_at_k([4, 6, 3], [4, 5, 6], 3) == 2 / 3


def test_precision_when_fewer_results():
    assert precision_at_k([4, 6], [4, 5, 6], 3) == 2 / 3
