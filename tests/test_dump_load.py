import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)


def test_folded_scalar_with_more_indented_line():
    node = yaml.compose(
        ">\n"
        "  Recipe\n"
        "    add flour and water\n"
        "  Stir until smooth and serve\n"
    )
    output = yaml.serialize(node, width=12)

    assert yaml.safe_load(output) == node.value
    assert "Stir until smooth and serve" not in output
