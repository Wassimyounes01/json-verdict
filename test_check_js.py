"""Run with Python 3.11+ and -B -m unittest test_check_js."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import check_js


def evaluate(expression, data=None):
    return check_js.run(check_js.encode({'data': data, 'expression': expression}))


class PureChecks(unittest.TestCase):

    def test_cli(self):
        request = {'data': [2, 4], 'expression': 'data.reduce((x,y) => x+y) === 6'}
        proc = subprocess.run([sys.executable, '-IB', str(Path(check_js.__file__))],
                              input=json.dumps(request).encode(), capture_output=True, timeout=6)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout), {'ok': True, 'result': True})

    def test_false_is_a_result(self):
        self.assertEqual(evaluate('data < 120', 120), {'ok': True, 'result': False})

    def test_literal(self):
        data = {'note': '"}) BODY DATA ☀', '__proto__': 42}
        self.assertEqual(evaluate('data', data), {'ok': True, 'result': data})

    def test_no_host_apis(self):
        result = evaluate('["require","process","fetch","os","std","XMLHttpRequest","Deno","console"].every(k => !(k in globalThis))')
        self.assertEqual(result, {'ok': True, 'result': True})

    def test_resource_limits(self):
        for expr in ('(() => {while(true){}})()', 'new ArrayBuffer(32000000)',
                     '(function f(){return f() + 1})()', '"x".repeat(8200)'):
            with self.subTest(expr=expr):
                self.assertFalse(evaluate(expr)['ok'])

    def test_wall_limit(self):
        with patch.object(check_js, 'WALL_SECONDS', 0.001):
            self.assertEqual(evaluate('(() => {while(true){}})()')['error'], 'wall_timeout')

    def test_invalid_json_and_outputs(self):
        self.assertFalse(check_js.run(b'bad input')['ok'])
        self.assertFalse(check_js.run(b'x' * 65537)['ok'])
        for expr in ('x' * 4097, '0/0', 'Promise.resolve(2)', 'undefined', ')'):
            self.assertFalse(evaluate(expr)['ok'])


if __name__ == '__main__':
    unittest.main()
