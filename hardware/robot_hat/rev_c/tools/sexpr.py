"""Small S-expression reader/writer for the KiCad source-generation tools.

No runtime dependency beyond Python's standard library. Quoted strings are
preserved separately from identifiers so a read/write cycle retains semantics.
"""
import json
import re


class Quoted(str):
    pass


def parse(text):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    stack = []
    root = None
    for tok in tokens:
        if tok == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                root = node
            stack.append(node)
        elif tok == ')':
            stack.pop()
        elif tok.startswith('"'):
            try:
                val = Quoted(json.loads(tok))
            except json.JSONDecodeError:
                val = Quoted(tok[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
            stack[-1].append(val)
        else:
            stack[-1].append(tok)
    if stack:
        raise ValueError('Unbalanced S-expression')
    return root


def dump(node, depth=0):
    if isinstance(node, Quoted):
        return json.dumps(str(node), ensure_ascii=False)
    if not isinstance(node, list):
        return str(node)
    if not any(isinstance(x, list) for x in node):
        return '(' + ' '.join(dump(x) for x in node) + ')'
    return '(' + ' '.join(dump(x) for x in node if not isinstance(x, list)) + ''.join(
        '\n' + '  ' * (depth + 1) + dump(x, depth + 1)
        for x in node if isinstance(x, list)) + ')'


def children(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def child(node, name, default=None):
    matches = children(node, name)
    return matches[0] if matches else default


def value(node, name, default=None):
    item = child(node, name)
    return item[1] if item and len(item) > 1 else default
