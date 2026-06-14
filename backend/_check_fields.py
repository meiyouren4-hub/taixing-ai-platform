import sys, os
os.chdir(r'C:\鸿镇\taixing-ai-platform\backend')
sys.path.insert(0, '.')

from app.core.world_state import CharacterData, EventData, FactionData
from app.core.graphrag_v2 import ScoredResult

# 看当前 CharacterData 有没有 source_chapter / aliases 字段
import inspect
src = inspect.getsource(CharacterData)
print('=== CharacterData ===')
print(src)

src2 = inspect.getsource(ScoredResult)
print('=== ScoredResult ===')
print(src2)
