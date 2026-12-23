import unittest

import yaml
from yaml.composer import ComposerError
from yaml.constructor import BaseConstructor, ConstructorError, SafeConstructor


class TestComposerDepth(unittest.TestCase):

    def test_loaders(self):
        source = '[' * 500 + ']' * 500
        for loader in (yaml.BaseLoader, yaml.SafeLoader, yaml.FullLoader,
                       yaml.UnsafeLoader, yaml.Loader):
            with self.subTest(loader=loader):
                with self.assertRaises(ComposerError) as error:
                    yaml.load(source, Loader=loader)
                self.assertEqual(error.exception.problem, "maximum nesting depth exceeded")
                self.assertEqual(error.exception.problem_mark.index, loader.max_depth)

    def test_safe_load(self):
        for source in ('{a:' * 500 + '1' + '}' * 500,
                       '- ' * 500 + '1',
                       ''.join(' ' * i + 'a:\n' for i in range(500)) + ' ' * 500 + '1'):
            with self.subTest(prefix=source[:10]):
                with self.assertRaises(ComposerError):
                    yaml.safe_load(source)

    def test_compose_and_streams(self):
        source = '[{a: ' * 250 + '1' + '}]' * 250
        with self.assertRaises(ComposerError):
            yaml.compose(source)
        for load_all in (yaml.compose_all, yaml.safe_load_all):
            with self.subTest(load_all=load_all):
                documents = load_all('ok\n---\n' + source)
                next(documents)
                with self.assertRaises(ComposerError) as error:
                    next(documents)
                self.assertEqual(error.exception.problem_mark.line, 2)

    def test_depth_counts_open_collections(self):
        class Loader(yaml.SafeLoader):
            max_depth = 2

        first, second = yaml.load_all('&a [{key: *a}, [1]]\n---\n[[2]]', Loader=Loader)
        self.assertIs(first[0]['key'], first)
        self.assertEqual(second, [[2]])

        loader = Loader('&a [[{}]]')
        try:
            with self.assertRaises(ComposerError) as error:
                loader.get_single_node()
            self.assertEqual(error.exception.problem_mark.index, 5)
            self.assertEqual(loader._compose_depth, 0)
            self.assertFalse(loader.anchors)
        finally:
            loader.dispose()


class TestConstructorDepth(unittest.TestCase):

    def test_manual_nodes(self):
        for kind in (yaml.SequenceNode, yaml.MappingNode):
            node = yaml.ScalarNode('tag:yaml.org,2002:str', 'x')
            for _ in range(600):
                if kind is yaml.SequenceNode:
                    node = kind('tag:yaml.org,2002:seq', [node])
                else:
                    key = yaml.ScalarNode('tag:yaml.org,2002:str', 'key')
                    node = kind('tag:yaml.org,2002:map', [(key, node)])
            for constructor in (BaseConstructor(), SafeConstructor()):
                with self.subTest(kind=kind, constructor=constructor):
                    with self.assertRaisesRegex(ConstructorError, "maximum nesting depth exceeded"):
                        constructor.construct_object(node, deep=True)
                    self.assertFalse(constructor.deep_construct)
                    self.assertFalse(constructor.recursive_objects)
                    self.assertEqual(constructor._construct_depth, 0)

    def test_eager_construction_at_limit(self):
        depth = yaml.BaseLoader.max_depth
        source = '{a: ' * depth + 'x' + '}' * depth
        node = yaml.compose(source)
        for constructor in (BaseConstructor(), SafeConstructor()):
            data = constructor.construct_object(node, deep=True)
            for _ in range(depth):
                data = data['a']
            self.assertEqual(data, 'x')

    def test_alias_chain(self):
        source = ['&a0 []']
        source.extend('&a%d [*a%d]' % (i, i-1) for i in range(1, 600))
        data = yaml.safe_load('[' + ', '.join(source) + ']')
        self.assertIs(data[-1][0], data[-2])

    def test_merge_chain(self):
        # The outer merge runs before construction of the inner mappings.
        source = ['&a0 {}']
        source.extend('&a%d {<<: *a%d}' % (i, i-1) for i in range(1, 600))
        with self.assertRaises(ConstructorError) as error:
            yaml.safe_load('[[' + ', '.join(source) + '], {<<: *a599}]')
        self.assertIsNotNone(error.exception.problem_mark)

    def test_recursive_value(self):
        with self.assertRaises(ConstructorError):
            yaml.safe_load('!!str &a {=: *a}')
