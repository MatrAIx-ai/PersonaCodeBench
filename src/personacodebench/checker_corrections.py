"""Checksum-bound corrections for TB3 persona checkers that reject or cannot grade valid work."""
import hashlib
import json

# Each edit must match exactly once. CHECKER_SHA256 binds them to the dataset files.
CORRECTIONS = {
    'freecad-spring-clip': {
        'reason': 'Importing FreeCAD rebinds the probe\'s global name "inspect" to a module, so the probe could not call its own function.',
        'edits': [
            ('def inspect(copy_path, public_path, targets):', 'def inspect_model(copy_path, public_path, targets):'),
            ('            inspect(sys.argv[index+1], public_path, target)', '            inspect_model(sys.argv[index+1], public_path, target)'),
        ],
    },
    'glycan-ms2-elucidation': {
        'reason': 'The native test requires "; " between name fields; the checker compared fields without removing that space.',
        'edits': [
            ("fields = name.split(';') if isinstance(name, str) else []",
             "fields = [v.strip() for v in name.split(';')] if isinstance(name, str) else []"),
        ],
    },
    'layout-config-recreation': {
        'reason': 'The supplied renderer takes config and output as positional arguments, not as --config and --output.',
        'edits': [
            ("if not {'--config', '--output'} <= options:",
             "if not re.search(r'\\bconfig\\s+output\\b', help_text):"),
            ("argv = [python, str(renderer), '--config', str(config), '--output', str(fresh)]",
             "argv = [python, str(renderer), str(config), str(fresh)]"),
        ],
    },
    'layout-config-recreation2': {
        'reason': 'The supplied renderer saves RGB images, but the checker compared the canvas before its alpha channel was dropped.',
        'edits': [
            ("actual = render(config, Path('/app/data'), fonts).convert('RGBA')",
             "actual = render(config, Path('/app/data'), fonts).convert('RGB').convert('RGBA')"),
        ],
    },
    'music-harmony': {
        'reason': 'The task image has no Tk libraries, so resolving the unused _tkinter extension made every submission ungradable.',
        'edits': [
            ("for p in destination(stdlib).rglob('*.so')]",
             "for p in destination(stdlib).rglob('*.so')\n                          if not p.name.startswith('_tkinter.')]"),
        ],
    },
    'react-lead-form': {
        'reason': 'happy-dom 12.10.3 matches :disabled on every element, and writing the module script tag made it request localhost:3000.',
        'edits': [
            ('function editable(el) {\n',
             "function isDisabled(el) {\n  return el.disabled === true || el.closest('fieldset[disabled]') !== null;\n}\nfunction editable(el) {\n"),
            ("expect(el.matches(':disabled')).toBe(false);", 'expect(isDisabled(el)).toBe(false);'),
            ("!el.matches(':disabled')", '!isDisabled(el)'),
            ("independent.replace('__HTML__', json.dumps(html))",
             "independent.replace('__HTML__', json.dumps(re.sub(r'(?is)<script\\b.*?</script>', '', html)))"),
            ('import os\n', 'import os\nimport re\n'),
        ],
    },
    'takens-embedding-lean': {
        'reason': 'The Mathlib cache does not include Cli, which GSLean does not import; the injected elaborator also did not type-check on Lean 4.28.',
        'edits': [
            ("                    (package_dir / '.lake/build/lib/lean').is_dir()):",
             "                    (package['name'] == 'Cli' or\n                     (package_dir / '.lake/build/lib/lean').is_dir())):"),
            ('let resolved ← realizeGlobalConstNoOverloadWithInfo n',
             'let resolved ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo n'),
        ],
    },
}
CHECKER_SHA256 = {
    'freecad-spring-clip': 'bb2a8c7186ae539a11bed4a25698a3528aae55a7c9e0819de7545fafc4c91bba',
    'glycan-ms2-elucidation': 'dd9f702daa8f7df5acb95317acedf50b441a255c96da16400f1057f6f7576588',
    'layout-config-recreation': '6bb55a437e6a42c7f6c79962d33308ca03d47b0849e06f196a85d86745f9dc96',
    'layout-config-recreation2': '4f975313ba8a13e7e112d619f3bcef1da022019345316357285b414829bdb9fb',
    'music-harmony': '74541092a976dfb7d5dd5b631eb1fb94c63660c6a88d733c660abe7b885f44fe',
    'react-lead-form': '536c57df08bb10340b9106c091312bf72fa9946ab3cfd06e881fa66b1ae50e9f',
    'takens-embedding-lean': 'd8e9f0732de3590e49fc53a2cdda170ed0743478ecbac22d5ebb659757687101',
}


def correct_tb3_checker(task, task_id):
    if task_id not in CORRECTIONS:
        return
    path = task / 'tests/persona/checker.py'
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    if digest != CHECKER_SHA256[task_id]:
        raise ValueError('Unexpected persona checker for ' + task_id)
    text = original.decode()
    for old, new in CORRECTIONS[task_id]['edits']:
        if text.count(old) != 1:
            raise ValueError('Ambiguous persona checker correction for ' + task_id)
        text = text.replace(old, new)
    path.write_text(text)
    # Extend the existing record, which the CLI copies to the run output.
    record = task / 'asset-restoration.json'
    value = json.loads(record.read_text()) if record.exists() else {}
    value['checker_correction'] = {
        'variant': 'tb3-persona-checker-corrections-v1', 'task_id': task_id,
        'file': 'tests/persona/checker.py', 'original_sha256': digest,
        'materialized_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'reason': CORRECTIONS[task_id]['reason']}
    record.write_text(json.dumps(value, indent=2) + '\n')
