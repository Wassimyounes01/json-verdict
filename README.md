![JSON Verdict](assets/cover.svg)

# JSON Verdict

**Test a rule against JSON in a fresh, time-limited JavaScript process.** Feed it a trusted expression and a record. Get back a JSON result you can use in a data pipeline or an agent review.

**[Download ZIP](../../releases/download/v1.0.0/json-verdict-1.0.0.zip)** &nbsp; · &nbsp; [SHA-256](../../releases/download/v1.0.0/SHA256SUMS.txt) &nbsp; · &nbsp; [Release notes](../../releases/tag/v1.0.0)

## Would this order pass your rule?

An order contains quantities `[2, 0, 4]`. With that array as the data, the rule `data.every(q => Number.isInteger(q) && q > 0)` returns `false`. Changing the zero to 1 makes the same rule pass. This catches a bad row before import.

- **Expense limits** — Test a total at the exact spending limit. A strict ceiling and an inclusive ceiling give different answers there.
- **Form exports** — Check that every submitted row contains a quantity before sending the file into a report.

> [!TIP]
> Open [the sample rule](example.json) and compare `< 120` with `<= 120` using the setup below.

Read the returned value as well as the execution status. A rule can run successfully and return `false`. Use only reviewed expressions.

## Catch duplicate seat assignments before printing badges

A chat assistant checking a long seating list can overlook a repeated seat, especially when each individual row looks valid.

**Worked example** — Give the rule a JSON array of three seat codes, `A1`, `A2` and `A1`. For exact string codes, the reviewed expression `new Set(data).size === data.length` should return `false`. Replace the second `A1` with `A3` and rerun. Now it should return `true`. In both runs, check that `ok` is true before reading `result`.

**What you gain** — Reuse the same rule after each update. A duplicate produces a clear failure even when the expression itself runs successfully.

**When to keep it simple** — Use a spreadsheet uniqueness check if you already have one. This expression treats uppercase and lowercase codes as distinct.

[Compare related tools](../../../genesis-suite/blob/codex/initial-release/TOOLS.md) · [Test against your current workflow](../../../genesis-suite/blob/codex/initial-release/WORKFLOWS.md)

## A boundary case in one command

Two items cost 60 each. Is their combined price *under* 120?

Use Python 3.11 or newer with a compatible QuickJS NG wheel. Run the following inside a virtual environment.

```sh
python -m pip install -r requirements.txt
python check_js.py < example.json
```

For PowerShell, use `Get-Content -Raw example.json | python check_js.py`.

```json
{"ok":true,"result":false}
```

**The rule ran successfully and the order failed the test.** Change `<` to `<=` in [the example](example.json) and the result becomes true. A successful process exit alone cannot establish that a rule passed.

## Write a rule

```json
{
  "data": [{"quantity": 4}, {"quantity": 8}],
  "expression": "data.every(row => Number.isInteger(row.quantity) && row.quantity > 0)"
}
```

Use `data` inside a synchronous expression. Input values enter through JSON parsing. A calculation may return a JSON value. For a pass/fail decision, require both `ok` and `result` to equal true.

| Limit | Value |
| --- | --- |
| Input / expression / reply | 64 KiB / 4 KiB / 8 KiB |
| Engine heap / stack | 8 MiB / 256 KiB |
| Engine time / process timeout | 200 ms / 3 seconds |

## Operating limits

The child process has no JavaScript bindings for networking, file access or the parent application. Use **reviewed expressions** and ordinary JSON values. QuickJS uses JavaScript numbers. Use integer minor units for prices and keep large identifiers as strings. No operating-system sandbox is provided. Never pass untrusted program text to this utility.

**Test it** with `python -B -m unittest -v`. The suite exercises invalid JSON, time limits, memory limits, missing host globals and a valid false result.
