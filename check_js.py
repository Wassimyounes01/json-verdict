"""Check approved, synchronous JavaScript expressions against plain JSON.

CLI only. Send {"data": [1, 2], "expression": "data.every(x => x > 0)"} on stdin.
A zero exit means the expression ran. Check result explicitly to assess a claim.
No host API is exposed to JS. This is a capability limit, not an OS sandbox.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

INPUT_BYTES = 65536
EXPR_BYTES = 4096
REPLY_BYTES = 8192
WALL_SECONDS = 3


def reject(_):
    raise ValueError


def decode(raw):
    return json.loads(raw.decode('utf-8-sig'), parse_constant=reject)


def encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode('ascii')


def check(raw):
    if len(raw) > INPUT_BYTES:
        return {'ok': False, 'error': 'input_too_large'}
    try:
        item = decode(raw)
        if not isinstance(item, dict) or set(item) != {'data', 'expression'}:
            raise ValueError
        expr = item['expression']
        if not isinstance(expr, str) or not 0 < len(expr.strip()) or len(expr.encode()) > EXPR_BYTES:
            raise ValueError
        data = encode(encode(item['data']).decode('ascii')).decode('ascii')
        body = encode('"use strict";return (\n' + expr + '\n);').decode('ascii')
    except (ValueError, RecursionError):
        return {'ok': False, 'error': 'invalid_request'}
    try:
        import quickjs
    except ImportError:
        return {'ok': False, 'error': 'quickjs_unavailable'}
    try:
        context = quickjs.Context()
        context.set_memory_limit(8 * 1024 * 1024)
        context.set_max_stack_size(256 * 1024)
        context.set_time_limit(0.20)
        # Compile the expression separately. Input always enters through JSON.parse.
        script = r'''
        (() => {
            const finite = Number.isFinite;
            const stringify = JSON.stringify;
            const promise = Promise;
            const checkValue = (_, v) => {
                if (typeof v === 'undefined' || typeof v === 'function' ||
                    typeof v === 'symbol' || v instanceof promise ||
                    (typeof v === 'number' && !finite(v))) throw 'bad value';
                return v;
            };
            const result = Function('data', BODY)(JSON.parse(DATA));
            return stringify(result, checkValue);
        })()
        '''
        # Fill the source once so marker-like input stays literal.
        start, rest = script.split('BODY')
        middle, end = rest.split('DATA')
        result = context.eval(start + body + middle + data + end)
        if not isinstance(result, str) or len(result) > REPLY_BYTES:
            return {'ok': False, 'error': 'invalid_or_large_output'}
        answer = {'ok': True, 'result': decode(result.encode('utf-8'))}
        if len(encode(answer)) + 1 > REPLY_BYTES:
            return {'ok': False, 'error': 'invalid_or_large_output'}
        return answer
    except Exception:
        return {'ok': False, 'error': 'evaluation_failed_or_limit'}


def run(raw):
    if len(raw) > INPUT_BYTES:
        return {'ok': False, 'error': 'input_too_large'}
    try:
        child = subprocess.run(
            [sys.executable, '-IB', str(Path(__file__).resolve()), '--worker'],
            input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=WALL_SECONDS, env={k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ})
        if len(child.stdout) <= REPLY_BYTES and child.returncode in (0, 1):
            return decode(child.stdout)
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': 'wall_timeout'}
    except (ValueError, OSError, RecursionError):
        pass
    return {'ok': False, 'error': 'worker_failed'}


if __name__ == '__main__':
    request = sys.stdin.buffer.read(INPUT_BYTES + 1)
    reply = check(request) if sys.argv[1:] == ['--worker'] else run(request)
    sys.stdout.buffer.write(encode(reply) + b'\n')
    sys.exit(0 if reply['ok'] else 1)
