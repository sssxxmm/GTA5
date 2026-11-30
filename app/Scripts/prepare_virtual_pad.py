"""Feed a host-provided virtual controller into the engine's pad update."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
gen_dir = root / 'Generated'
(gen_dir / 'game-virtual-pad-impl.h').write_text(
    '#include "game-impl.h"\nextern void pg_virtual_pad_apply(w2c_game *instance, uint64_t pad);\n'
)

FN_RE = re.compile(r'(void\s+(w2c_game_f(\d+))\(w2c_game\*\s+instance,\s*(?:u32|u64)\s+var_p0\)\s*\{.*?\n\})', re.DOTALL)

candidates = []
for c_file in sorted(gen_dir.glob('game_*.c')):
    txt = c_file.read_text()
    for m in FN_RE.finditer(txt):
        body, fn_name, fn_num = m.group(1), m.group(2), int(m.group(3))
        if '  FUNC_EPILOGUE;\n}' not in body:
            continue
        score = 0
        if fn_name in ('w2c_game_f10460', 'w2c_game_f10454'):
            score += 100
        if 10200 <= fn_num <= 10700 and '^' in body and '&' in body:
            score += 40
        elif 10000 <= fn_num <= 10900 and ('^' in body or '&' in body):
            score += 30
        if any(c in body for c in ('128u', '255u', '65535u')):
            score += 25
        if 'i32_store' in body or 'i32_store8' in body:
            score += 20
        if score >= 45:
            candidates.append((score, -abs(fn_num - 10457), c_file, m))

if not candidates:
    print('Warning: ioPad::Update function not matched; continuing without virtual pad hook.')
else:
    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    _, _, target_file, match = candidates[0]
    fn_body = match.group(1)
    fn_name = match.group(2)

    epilogue = '  FUNC_EPILOGUE;\n}'
    hook = '  pg_virtual_pad_apply(instance, (uint64_t)var_p0);\n'
    patched_fn = fn_body.replace(epilogue, hook + epilogue, 1)

    txt = target_file.read_text()
    txt = txt[:match.start(1)] + patched_fn + txt[match.end(1):]
    if '#include "game-virtual-pad-impl.h"' not in txt:
        txt = re.sub(r'^(#include [^\n]+\n)', r'\1#include "game-virtual-pad-impl.h"\n', txt, count=1, flags=re.MULTILINE)

    target_file.write_text(txt)
    print(f'Patched virtual pad hook in {fn_name} ({target_file.name})')
