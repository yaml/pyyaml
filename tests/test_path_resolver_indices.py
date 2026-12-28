import pytest

import yaml


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("selector, index", [(False, 0), (True, 1)])
def test_boolean_path_selectors_do_not_collide_with_sequence_indices(
    selector, index, reverse
):
    class Loader(yaml.SafeLoader):
        pass

    rules = [("!flag", selector), ("!index", index)]
    if reverse:
        rules.reverse()
    for tag, check in rules:
        Loader.add_path_resolver(tag, [check], str)

    mapping = yaml.compose("fruit: apple", Loader=Loader)
    key, value = mapping.value[0]
    assert (key if selector else value).tag == "!flag"

    sequence = yaml.compose("[apple, pear]", Loader=Loader)
    # False matches every sequence value, so the last matching rule wins.
    expected = ["tag:yaml.org,2002:str" if selector else "!flag"] * 2
    if selector or not reverse:
        expected[index] = "!index"
    assert [item.tag for item in sequence.value] == expected
