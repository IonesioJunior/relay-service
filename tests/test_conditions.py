from relay.core.conditions import evaluate


def test_condition_is_true() -> None:
    assert evaluate("steps.classify.output == 'spam'", {"classify": "spam"})


def test_condition_is_false() -> None:
    assert not evaluate("steps.classify.output == 'spam'", {"classify": "ham"})


def test_expression_cannot_import_modules() -> None:
    assert not evaluate("__import__('os').system('echo pwned')", {})
