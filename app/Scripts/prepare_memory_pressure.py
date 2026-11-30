"""Hook the engine's available-memory query into the native host budget."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
gen_dir = root / 'Generated'
(gen_dir / 'game-memory-budget-impl.h').write_text(
    '#include "game-impl.h"\nextern uint64_t pg_streaming_available_memory(uint64_t engine_available);\n'
)

MEM_CONSTS = ('128051400', '134217728', '268435456', '536870912', '67108864', '1073741824', '1048576')
FN_RE = re.compile(r'((?:u32|u64)\s+(w2c_game_f(\d+))\(w2c_game\*\s+instance\)\s*\{.*?\n\})', re.DOTALL)

candidates = []
for c_file in sorted(gen_dir.glob('game_*.c')):
    txt = c_file.read_text()
    for m in FN_RE.finditer(txt):
        body, fn_name, fn_num = m.group(1), m.group(2), int(m.group(3))
        if not re.search(r'  FUNC_EPILOGUE;\n  return (var_[a-z0-9_]+);', body):
            continue
        score = 0
        if fn_name in ('w2c_game_f2941', 'w2c_game_f2940', 'w2c_game_f2942', 'w2c_game_f2939', 'w2c_game_f2943'):
            score += 100
        if 2750 <= fn_num <= 3150 and ' - ' in body and ('i32_load' in body or 'i64_load' in body):
            score += 50
        elif 2500 <= fn_num <= 3400 and ('i32_load' in body or 'i64_load' in body):
            score += 30
        if any(k in body for k in MEM_CONSTS):
            score += 20
        if score > 0:
            candidates.append((score, -abs(fn_num - 2941), c_file, m))

if not candidates:
    print('Warning: available-memory function not matched; continuing without memory hook.')
else:
    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    _, _, target_file, match = candidates[0]
    fn_body = match.group(1)
    fn_name = match.group(2)

    ret_var = re.search(r'  FUNC_EPILOGUE;\n  return (var_[a-z0-9_]+);', fn_body).group(1)
    old = f'  FUNC_EPILOGUE;\n  return {ret_var};'
    new = f'  {ret_var} = pg_streaming_available_memory((uint64_t){ret_var});\n' + old

    txt = target_file.read_text()
    patched_fn = fn_body.replace(old, new, 1)
    txt = txt[:match.start(1)] + patched_fn + txt[match.end(1):]
    if '#include "game-memory-budget-impl.h"' not in txt:
        txt = re.sub(r'^(#include [^\n]+\n)', r'\1#include "game-memory-budget-impl.h"\n', txt, count=1, flags=re.MULTILINE)

    target_file.write_text(txt)
    print(f'Patched memory pressure hook in {fn_name} ({target_file.name})')
