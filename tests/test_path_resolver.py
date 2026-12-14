import pytest
from yaml.resolver import Resolver, ResolverError


@pytest.mark.parametrize("path, kind, message", [
    ([(None, 'a', 'b')], None, "Invalid path element: (None, 'a', 'b')"),
    ([((1, 2), 'a')], None, "Invalid node checker: (1, 2)"),
    ([(None, (1, 2))], None, "Invalid index checker: (1, 2)"),
    ([], (1, 2), "Invalid node kind: (1, 2)"),
])
def test_add_path_resolver_rejects_tuple_values(path, kind, message):
    class TestResolver(Resolver):
        pass

    with pytest.raises(ResolverError) as excinfo:
        TestResolver.add_path_resolver('!t', path, kind)
    assert str(excinfo.value) == message
